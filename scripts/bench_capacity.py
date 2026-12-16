import os, sys, time, math, json, secrets, subprocess, re, statistics
import concurrent.futures
import http.cookiejar
import urllib.request
import urllib.parse
import urllib.error
import psutil

from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
os.environ['DJANGO_SETTINGS_MODULE'] = 'portal.settings'
SECRET = os.environ['AADS_SECRET']

import django
django.setup()
from django.conf import settings
if (settings.LIVE or os.getenv('AADS_EPHEMERAL_BENCH')!='yes' or
        os.getenv('PGHOST')!='127.0.0.1' or not os.getenv('PGDATABASE','').startswith('aads_qa_')):
    raise RuntimeError('Solo PostgreSQL local descartable aads_qa_* con AADS_EPHEMERAL_BENCH=yes')
from django.core import signing
from django.db import connection, connections
from aula.models import Inscripcion, Intento, Limite

CSRF_RE = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')

def get_pg_conns():
    with connection.cursor() as cur:
        cur.execute("SELECT count(*), count(*) FILTER (WHERE state='active') FROM pg_stat_activity WHERE datname = current_database();")
        return cur.fetchone()

def run_user_flow(user_idx, base_url, run_tag):
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    # Disable auto-redirect so we can measure exact 302 responses
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect())

    ip = f"198.51.100.{(user_idx % 200) + 10}"
    correo = f"u_{run_tag}_{user_idx}_{secrets.token_hex(3)}@example.invalid"
    clave = f"ClaveCarga2026!{user_idx}"
    results = []

    def req(name, method, path, data=None, expected=(200,)):
        url = base_url + path
        headers = {'X-Forwarded-For': ip, 'User-Agent': 'AADS-Bench/1.0'}
        body = None
        if data is not None:
            body = urllib.parse.urlencode(data).encode('utf-8')
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
        r = urllib.request.Request(url, data=body, headers=headers, method=method)
        t0 = time.perf_counter()
        status = 0
        text = ''
        try:
            with opener.open(r, timeout=30) as resp:
                status = resp.status
                text = resp.read().decode('utf-8', errors='ignore')
        except urllib.error.HTTPError as e:
            status = e.code
            text = e.read().decode('utf-8', errors='ignore')
        except Exception as e:
            status = -1
            text = str(e)
        dt = (time.perf_counter() - t0) * 1000.0
        ok = status in expected
        results.append((name, dt, ok, status))
        return ok, status, text

    # 1. GET /?alta (get CSRF)
    ok, _, html = req('portal', 'GET', '/?alta', expected=(200,))
    if not ok: return results
    m = CSRF_RE.search(html)
    csrf = m.group(1) if m else ''

    # 2. POST /?alta (inscripción)
    ok, _, _ = req('alta', 'POST', '/?alta', {
        'csrfmiddlewaretoken': csrf,
        'nombre': f'Participante {user_idx} Ñ',
        'correo': correo,
        'pais': 'Nicaragua',
        'experiencia': 'Inicial',
        'franja': 'adulto',
        'edad': 'on',
        'acepto': 'on',
    }, expected=(302,))
    if not ok: return results

    # 3. GET /verificar/ + POST /verificar/ (confirmación de correo)
    ins = Inscripcion.objects.get(correo=correo)
    token = signing.dumps([ins.pk, str(ins.nonce)], salt='alta')
    ok, _, html = req('verificar_get', 'GET', '/verificar/', expected=(200,))
    m = CSRF_RE.search(html)
    csrf = m.group(1) if m else csrf
    ok, _, _ = req('verificar', 'POST', '/verificar/', {
        'csrfmiddlewaretoken': csrf,
        'token': token, 'new_password1': clave, 'new_password2': clave,
    }, expected=(302,))
    if not ok: return results

    # 4. GET / + POST / (login)
    ok, _, html = req('login_get', 'GET', '/?acceso', expected=(200,))
    m = CSRF_RE.search(html)
    csrf = m.group(1) if m else csrf
    ok, _, _ = req('login', 'POST', '/', {
        'csrfmiddlewaretoken': csrf,
        'username': correo,
        'password': clave,
    }, expected=(302,))
    if not ok: return results

    # 5. Navegación autenticada (GET / y GET /?lab=LAB-001)
    ok, _, html = req('nav_inicio', 'GET', '/', expected=(200,))
    ok, _, html = req('nav_lab', 'GET', '/?lab=LAB-001', expected=(200,))
    if not ok: return results
    m = CSRF_RE.search(html)
    csrf = m.group(1) if m else csrf

    # 6. Polling (GET /estado/)
    req('polling', 'GET', '/estado/', expected=(200,))

    # 7. Guardado de progreso (POST /?lab=LAB-001)
    req('guardar', 'POST', '/?lab=LAB-001', {
        'csrfmiddlewaretoken': csrf,
        'paso': '0',
        'opcion': '1',
        'fuente': '1',
        'razon': 'Justificación técnica verificada en prueba de carga',
    }, expected=(302,))

    # 8. Polling post-guardado
    req('polling', 'GET', '/estado/', expected=(200,))

    connections.close_all()
    return results

def pct(vals, q):
    if not vals: return 0.0
    s = sorted(vals)
    idx = max(0, min(len(s) - 1, math.ceil(len(s) * q) - 1))
    return round(s[idx], 1)

def run_benchmark(server_name, cmd, port, concurrency_levels):
    env = os.environ.copy()
    env['AADS_TRUSTED_PROXIES'] = '127.0.0.1/32'
    env['AADS_TRUSTED_PROXY_HOPS'] = '1'
    env['AADS_EMAIL_DISPATCH_MODE'] = 'sync'
    proc = subprocess.Popen(cmd, env=env, cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=None)
    base_url = f'http://127.0.0.1:{port}'
    # Wait for server ready
    ready = False
    for _ in range(40):
        try:
            with urllib.request.urlopen(base_url + '/', timeout=2) as r:
                if r.status == 200:
                    ready = True
                    break
        except Exception:
            time.sleep(0.25)
    if not ready:
        proc.terminate()
        err = proc.wait(timeout=5)
        raise RuntimeError(f"Server {server_name} failed to start: {err}")

    p_server = psutil.Process(proc.pid)
    summary = {'server': server_name, 'stages': []}

    try:
        for n in concurrency_levels:
            Limite.objects.all().delete()
            before_ins = Inscripcion.objects.count()
            before_int = Intento.objects.count()
            run_tag = f"{server_name}_{n}_{secrets.token_hex(2)}"

            # Sample CPU/mem
            cpu_before = sum(p.cpu_times().user + p.cpu_times().system for p in [p_server] + p_server.children(recursive=True))
            t_start = time.perf_counter()
            max_pg_total, max_pg_active = 0, 0

            with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
                futs = [pool.submit(run_user_flow, i, base_url, run_tag) for i in range(n)]
                # Sample PG conns while running
                while not all(f.done() for f in futs):
                    tot, act = get_pg_conns()
                    max_pg_total = max(max_pg_total, tot)
                    max_pg_active = max(max_pg_active, act)
                    time.sleep(0.1)
                all_rows = sum((f.result() for f in futs), [])

            wall = time.perf_counter() - t_start
            procs = [p_server] + p_server.children(recursive=True)
            rss_mb = round(sum(p.memory_info().rss for p in procs if p.is_running()) / 1e6, 1)
            cpu_after = sum(p.cpu_times().user + p.cpu_times().system for p in procs if p.is_running())
            cpu_sec = round(cpu_after - cpu_before, 2)
            cpu_pct = round((cpu_sec / wall) * 100.0, 1) if wall > 0 else 0.0

            after_ins = Inscripcion.objects.count()
            after_int = Intento.objects.count()
            total_reqs = len(all_rows)
            errors = [r for r in all_rows if not r[2]]
            err_429 = sum(1 for r in errors if r[3] == 429)
            err_5xx = sum(1 for r in errors if r[3] >= 500)

            ops = {}
            for op_name in ['alta', 'verificar', 'login', 'nav_inicio', 'nav_lab', 'guardar', 'polling']:
                grp = [r[1] for r in all_rows if r[0] == op_name]
                errs = sum(1 for r in all_rows if r[0] == op_name and not r[2])
                ops[op_name] = {
                    'n': len(grp), 'err': errs,
                    'p50': pct(grp, 0.50), 'p95': pct(grp, 0.95), 'p99': pct(grp, 0.99)
                }

            stage = {
                'users': n,
                'wall_s': round(wall, 2),
                'total_reqs': total_reqs,
                'rps': round(total_reqs / wall, 2) if wall > 0 else 0,
                'errors': len(errors),
                'err_429': err_429,
                'err_5xx': err_5xx, 'transport_errors': sum(r[3] < 0 for r in errors),
                'rss_mb': rss_mb,
                'cpu_s': cpu_sec,
                'cpu_pct': cpu_pct,
                'pg_conns_max': max_pg_total,
                'pg_active_max': max_pg_active,
                'new_inscripciones': after_ins - before_ins,
                'new_intentos': after_int - before_int,
                'ops': ops,
            }
            from aula.models import CorreoSaliente
            stage['pending_mail']=CorreoSaliente.objects.filter(estado__in=['Pendiente','Enviando']).count()
            summary['stages'].append(stage)
            print(f"[{server_name}] users={n} wall={stage['wall_s']}s rps={stage['rps']} err={stage['errors']}(429:{err_429},5xx:{err_5xx}) "
                  f"RSS={rss_mb}MB CPU={cpu_pct}% PG={max_pg_total}(act:{max_pg_active}) "
                  f"alta_p95={ops['alta']['p95']}ms login_p95={ops['login']['p95']}ms nav_p95={ops['nav_lab']['p95']}ms guardar_p95={ops['guardar']['p95']}ms poll_p95={ops['polling']['p95']}ms",
                  flush=True)
            if errors or after_int-before_int!=n or after_ins-before_ins!=n or stage['pending_mail']:
                print('Detención por errores o flujo incompleto',flush=True)
                break
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        connections.close_all()
    return summary

if __name__ == '__main__':
    mode = sys.argv[1]
    py = sys.executable
    guni = 'gunicorn'
    results = []
    if mode == 'compare':
        servers = [
            ('waitress_8t', [py, '-m', 'waitress', '--listen=127.0.0.1:8891', '--threads=8', 'portal.wsgi:application'], 8891),
            ('waitress_4t', [py, '-m', 'waitress', '--listen=127.0.0.1:8892', '--threads=4', 'portal.wsgi:application'], 8892),
            ('gunicorn_2w_2t', [guni, '--bind=127.0.0.1:8893', '--workers=2', '--threads=2', '--worker-class=gthread', 'portal.wsgi:application'], 8893),
            ('gunicorn_4w_sync', [guni, '--bind=127.0.0.1:8894', '--workers=4', '--worker-class=sync', 'portal.wsgi:application'], 8894),
        ]
        for name, cmd, port in servers:
            results.append(run_benchmark(name, cmd, port, [10, 25]))
        with open('bench_compare.json', 'w') as f:
            json.dump(results, f, indent=2)
    elif mode == 'progressive':
        # Run progressive 1, 5, 10, 25, 50 on chosen server
        srv = sys.argv[2]
        if srv == 'gunicorn_2w_2t':
            cmd = [guni, '--bind=127.0.0.1:8895', '--workers=2', '--threads=2', '--worker-class=gthread', 'portal.wsgi:application']
        elif srv == 'gunicorn_4w_sync':
            cmd = [guni, '--bind=127.0.0.1:8895', '--workers=4', '--worker-class=sync', 'portal.wsgi:application']
        else:
            cmd = [py, '-m', 'waitress', '--listen=127.0.0.1:8895', '--threads=4', 'portal.wsgi:application']
        res = run_benchmark(srv, cmd, 8895, [1, 5, 10, 25, 50, 100] if '--extended' in sys.argv else [1, 5, 10])
        with open('bench_progressive.json', 'w') as f:
            json.dump(res, f, indent=2)
