"""Prueba prolongada (soak test) representativa de una Masterclass AADS Events.

Simula 30 participantes sintéticos con actividad intermitente + 1 instructor en rectoría
durante el intervalo indicado (sin equivalencia temporal con el evento):
- Polling periódico (/estado/)
- Apertura de laboratorios (LAB-001, LAB-003, LAB-005)
- Guardado de progreso con reintentos y validaciones
- Pausas de inactividad y recuperación de conexión/sesión
- Control del instructor (aviso en vivo, pausa/reapertura de lab, /control/)
- Drenaje periódico del outbox de correos (procesar_outbox)
"""
import concurrent.futures
import http.cookiejar
import json
import math
import os
import re
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portal.settings')

import django
django.setup()
from django.conf import settings
if (settings.LIVE or os.getenv('AADS_EPHEMERAL_BENCH')!='yes' or
        os.getenv('PGHOST')!='127.0.0.1' or not os.getenv('PGDATABASE','').startswith('aads_qa_')):
    raise RuntimeError('Solo PostgreSQL local descartable aads_qa_* con AADS_EPHEMERAL_BENCH=yes')

import pyotp
from django.contrib.auth.models import User
from django.db import connection, connections
from aula.models import CorreoSaliente, Evento, Inscripcion, Laboratorio, Limite
from aula.seguridad import configurar, procesar_outbox

CSRF_RE = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def pct(vals, q):
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = max(0, min(len(s) - 1, math.ceil(len(s) * q) - 1))
    return round(s[idx], 1)


def pg_stats():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT count(*), count(*) FILTER (WHERE state='active') "
            "FROM pg_stat_activity WHERE datname = current_database();"
        )
        return cur.fetchone()


def run_soak(duration_s=45, n_users=30, out_json=None):
    Limite.objects.all().delete()
    Evento.objects.update(evaluacion=True)
    pw = secrets.token_urlsafe(24)
    users = []
    for i in range(n_users):
        em = f'soak_{i}_{secrets.token_hex(3)}@example.invalid'
        u = User.objects.create_user(em, em, pw)
        Inscripcion.objects.create(
            usuario=u, nombre=f'Participante Soak {i}', correo=em,
            pais='Nicaragua', experiencia='Inicial', estado='Confirmada', franja='adulto',
        )
        users.append((i, em, pw))

    admin_user = f'instructor_{secrets.token_hex(3)}'
    admin = User.objects.create_superuser(admin_user, 'inst@example.invalid', pw)
    seed, _ = configurar(admin)

    py = sys.executable
    env = os.environ.copy()
    env['AADS_TRUSTED_PROXIES'] = '127.0.0.1/32'
    env['AADS_TRUSTED_PROXY_HOPS'] = '1'
    env['AADS_EMAIL_DISPATCH_MODE'] = 'outbox'

    import socket
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0))
        port = probe.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    proc = subprocess.Popen(
        [py, '-m', 'waitress', f'--listen=127.0.0.1:{port}', '--threads=4', 'portal.wsgi:application'],
        env=env, cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=None,
    )
    ready = False
    for _ in range(40):
        try:
            if urllib.request.urlopen(base + '/', timeout=2).status == 200:
                ready = True
                break
        except Exception:
            time.sleep(0.2)
    if not ready:
        proc.terminate()
        err=proc.wait(timeout=5)
        raise RuntimeError(f'Waitress no inició: {err}')

    p_srv = psutil.Process(proc.pid)
    peak_rss_mb = 0.0
    max_pg_total = 0
    max_pg_active = 0
    stop_at = time.perf_counter() + duration_s

    def make_opener():
        cj = http.cookiejar.CookieJar()
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect())

    def http_call(op, ip, method, path, data=None):
        hdr = {'X-Forwarded-For': ip, 'User-Agent': 'AADS-Soak/1.0'}
        body = urllib.parse.urlencode(data).encode() if data else None
        if data:
            hdr['Content-Type'] = 'application/x-www-form-urlencoded'
        t0 = time.perf_counter()
        try:
            with op.open(urllib.request.Request(base + path, data=body, headers=hdr, method=method), timeout=20) as r:
                st, txt = r.status, r.read().decode(errors='ignore')
        except urllib.error.HTTPError as e:
            st, txt = e.code, e.read().decode(errors='ignore')
        except Exception as e:
            st, txt = -1, str(e)
        return st, txt, (time.perf_counter() - t0) * 1000.0

    from threading import Lock
    from django.db.models import Sum
    from aula.models import Avance, Resultado
    lock=Lock()
    observed=[]
    class Samples(list):
        def append(self, item):
            with lock:
                observed.append(item)
            super().append(item)

    def checkpoint():
        if not out_json:
            return
        with lock:
            rows=observed.copy()
        stats={}
        for name in sorted({r[0] for r in rows}):
            group=[r for r in rows if r[0]==name]
            lat=[r[1] for r in group]
            stats[name]=dict(n=len(group),errors=sum(not r[2] for r in group),
                             p50=pct(lat,.50),p95=pct(lat,.95),p99=pct(lat,.99))
        cpu=p_srv.cpu_times()
        ids=[u[1] for u in users]
        snap=dict(seconds=round(time.perf_counter()-t0,2),requests=len(rows),ops=stats,
                  errors=sum(not r[2] for r in rows),peak_rss_mb=peak_rss_mb,
                  cpu_s=round(cpu.user+cpu.system-cpu_start,2),pg_max=max_pg_total,
                  pg_active_max=max_pg_active,pending_peak=pending_peak,
                  evaluations=Resultado.objects.filter(alumno__username__in=ids).count(),
                  decisions=Avance.objects.filter(alumno__username__in=ids).aggregate(n=Sum('paso'))['n'] or 0)
        path=Path(out_json).resolve().with_suffix('.partial.jsonl')
        with path.open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(snap)+'\n')
            stream.flush()
            os.fsync(stream.fileno())

    def student_worker(item):
        idx, em, p = item
        ip = f'198.51.100.{(idx % 180) + 10}'
        op = make_opener()
        samples = Samples()

        # Login escalonado al inicio
        time.sleep((idx % 10) * 0.15)
        st, html, dt = http_call(op, ip, 'GET', '/?acceso')
        m = CSRF_RE.search(html)
        csrf = m.group(1) if m else ''
        st, _, dt = http_call(op, ip, 'POST', '/', {'csrfmiddlewaretoken': csrf, 'username': em, 'password': p})
        samples.append(('login', dt, st == 302, st))
        if st != 302:
            return samples

        labs = ['LAB-001', 'LAB-003', 'LAB-005']
        step_by_lab = {k: 0 for k in labs}
        cycle = 0

        while time.perf_counter() < stop_at:
            cycle += 1
            # Pausa de inactividad realista entre ciclos
            if cycle % 4 == 0:
                time.sleep(2.5)
                if time.perf_counter() >= stop_at:
                    break

            # Polling /estado/
            if cycle % 4 == 1:
                st, _, dt = http_call(op, ip, 'GET', '/estado/')
                samples.append(('polling', dt, st == 200, st))

            if duration_s>=1800:
                elapsed=duration_s-stop_at+time.perf_counter()
                block=int(3*elapsed/duration_s)
                if cycle%4!=1 or any(t<=elapsed<t+90 for t in [duration_s/3,2*duration_s/3]):
                    time.sleep(4)
                    continue
            # Abrir laboratorio
            lab = labs[min(block,2)] if duration_s>=1800 else labs[cycle % len(labs)]
            st, html, dt = http_call(op, ip, 'GET', f'/?lab={lab}')
            # Puede devolver 302 si el instructor pausó momentáneamente el lab
            samples.append(('nav_lab', dt, st in (200, 302), st))

            from aula.catalogo import CASOS
            case=CASOS[lab]
            step=step_by_lab[lab]
            shown=re.search(r'name="paso" value="(\d+)"',html)
            if (duration_s<1800 or elapsed-block*duration_s/3>=step*duration_s/22) and st == 200 and shown and step<len(case['preguntas']):
                step=int(shown[1])
                m = CSRF_RE.search(html)
                if m:
                    st2, _, dt2 = http_call(op, ip, 'POST', f'/?lab={lab}', {
                        'csrfmiddlewaretoken': m.group(1),
                        'paso': str(step), 'opcion': str(case['preguntas'][step][2]), 'fuente': str(case['fuentes'][step][0]),
                        'razon': f'Justificación soak ciclo {cycle} usuario {idx}',
                    })
                    samples.append(('guardar', dt2, st2 == 302, st2))
                    if st2 == 302:
                        step_by_lab[lab] = step + 1
                        if all(step_by_lab[k]==len(CASOS[k]['preguntas']) for k in labs):
                            status,_,elapsed=http_call(op,ip,'POST','/evaluar/',{
                                'csrfmiddlewaretoken':m.group(1),'a':'1','b':'0','c':'1'})
                            samples.append(('evaluacion',elapsed,status==302,status))

            # Simular recuperación de sesión (re-login de un subconjunto)
            if cycle == 5 and idx % 6 == 0:
                op = make_opener()
                _, html_r, _ = http_call(op, ip, 'GET', '/?acceso')
                mr = CSRF_RE.search(html_r)
                if mr:
                    st_r, _, dt_r = http_call(op, ip, 'POST', '/', {
                        'csrfmiddlewaretoken': mr.group(1), 'username': em, 'password': p,
                    })
                    samples.append(('recuperacion_sesion', dt_r, st_r == 302, st_r))

            time.sleep(4)
        return samples

    def instructor_worker():
        ip = '198.51.100.250'
        op = make_opener()
        samples = Samples()
        def authenticate():
            nonlocal op
            op=make_opener()
            # Login en /rectoria/login/ + MFA en /factor/
            _, html, _ = http_call(op, ip, 'GET', '/rectoria/login/')
            m = CSRF_RE.search(html)
            csrf = m.group(1) if m else ''
            st, _, dt = http_call(op, ip, 'POST', '/rectoria/login/', {
                'csrfmiddlewaretoken': csrf, 'username': admin_user, 'password': pw, 'next': '/control/',
            })
            samples.append(('admin_login', dt, st == 302, st))
            _, html, _ = http_call(op, ip, 'GET', '/factor/')
            m = CSRF_RE.search(html)
            csrf = m.group(1) if m else ''
            st, _, dt = http_call(op, ip, 'POST', '/factor/', {
                'csrfmiddlewaretoken': csrf, 'codigo': pyotp.TOTP(seed).now(),
            })
            samples.append(('admin_mfa', dt, st == 302, st))

        authenticate()
        refresh=time.perf_counter()+3300
        tick = 0
        while time.perf_counter() < stop_at:
            if time.perf_counter()>=refresh:
                authenticate()
                refresh=time.perf_counter()+3300
            tick += 1
            st, _, dt = http_call(op, ip, 'GET', '/control/')
            samples.append(('admin_control', dt, st == 200, st))
            if tick == 3:
                Evento.objects.filter(pk=1).update(aviso='Aviso de prueba en soak test')
            elif tick == 5:
                Laboratorio.objects.filter(codigo='LAB-005').update(publicado=False)
            elif tick == 7:
                Laboratorio.objects.filter(codigo='LAB-005').update(publicado=True)
            procesar_outbox(limite_lote=20)
            time.sleep(3.0)
        connections.close_all()
        return samples

    cpu_start = p_srv.cpu_times().user + p_srv.cpu_times().system
    pending_peak=0
    checkpoints=[]
    t0 = time.perf_counter()
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=n_users + 1) as pool:
            futs = [pool.submit(student_worker, u) for u in users]
            futs.append(pool.submit(instructor_worker))
            while not all(f.done() for f in futs):
                try:
                    rss = p_srv.memory_info().rss / 1e6
                    peak_rss_mb = max(peak_rss_mb, rss)
                    tot, act = pg_stats()
                    max_pg_total = max(max_pg_total, tot)
                    max_pg_active = max(max_pg_active, act)
                    elapsed=time.perf_counter()-t0
                    if elapsed>=len(checkpoints)*60:
                        pending=CorreoSaliente.objects.filter(estado__in=['Pendiente','Enviando']).count()
                        pending_peak=max(pending_peak,pending)
                        checkpoints.append(dict(seconds=round(elapsed),rss_mb=round(rss,1),pg=tot,pending=pending))
                        checkpoint()
                        print('sample',checkpoints[-1],flush=True)
                except Exception as exc:
                    print('monitor_error',type(exc).__name__,flush=True)
                time.sleep(0.25)
            checkpoint()
            all_samples = sum((f.result() for f in futs), [])
    finally:
        wall = time.perf_counter() - t0
        cpu_end = p_srv.cpu_times().user + p_srv.cpu_times().system if p_srv.is_running() else cpu_start
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

    cpu_s = round(cpu_end - cpu_start, 2)
    cpu_pct = round((cpu_s / wall) * 100.0, 1) if wall > 0 else 0.0
    ops = {}
    for k in sorted(set(s[0] for s in all_samples)):
        g = [s for s in all_samples if s[0] == k]
        lat = [s[1] for s in g]
        ops[k] = {
            'n': len(g),
            'err': sum(1 for s in g if not s[2]),
            'p50': pct(lat, 0.50),
            'p95': pct(lat, 0.95),
            'p99': pct(lat, 0.99),
        }

    report = {
        'duration_s': round(wall, 2),
        'users': n_users,
        'instructor': 1,
        'total_requests': len(all_samples),
        'rps': round(len(all_samples) / wall, 2) if wall > 0 else 0,
        'errors_total': sum(1 for s in all_samples if not s[2]),
        'transport_errors': sum(s[3]<0 for s in all_samples),
        'err_429': sum(1 for s in all_samples if s[3] == 429),
        'err_5xx': sum(1 for s in all_samples if s[3] >= 500),
        'peak_rss_mb': round(peak_rss_mb, 1),
        'cpu_s': cpu_s,
        'cpu_pct': cpu_pct,
        'pg_conns_max': max_pg_total,
        'pg_active_max': max_pg_active,
        'outbox_pending_end': CorreoSaliente.objects.filter(estado='Pendiente').count(),
        'ops': ops, 'samples':checkpoints,'pending_peak_sampled':pending_peak,
    }
    from aula.models import Resultado
    report['evaluaciones_guardadas']=Resultado.objects.filter(alumno__username__in=[u[1] for u in users]).count()
    if out_json:
        target=Path(out_json).resolve()
        tmp=target.with_suffix('.tmp')
        tmp.write_text(json.dumps(report,indent=2),encoding='utf-8')
        tmp.replace(target)
    print(json.dumps(report, indent=2))
    connections.close_all()


if __name__ == '__main__':
    dur = int(sys.argv[1]) if len(sys.argv) > 1 else 45
    usr = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    out = sys.argv[3] if len(sys.argv) > 3 else None
    run_soak(dur, usr, out)
