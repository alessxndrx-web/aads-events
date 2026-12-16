"""Regresión aislada de continuidad. Sin tráfico a Meet, SMTP, Neon o Vercel."""
import os
import secrets
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
if os.getenv('PGDATABASE') or os.getenv('AADS_ENV') or os.getenv('VERCEL'):
    raise SystemExit('Ejecutar solo con SQLite temporal')
os.environ.update(AADS_SECRET=secrets.token_hex(48), DJANGO_SETTINGS_MODULE='portal.settings')
import django
django.setup()
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.test import Client
from aula.catalogo import CASOS
from aula.models import Inscripcion
from aula.seguridad import configurar
from playwright.sync_api import sync_playwright
import pyotp

assert not settings.LIVE
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    settings.ALLOWED_HOSTS=['testserver']
    connection.settings_dict['NAME']=str(Path(tmp)/'local.sqlite3')
    call_command('migrate', verbosity=0)
    alumno=Client()
    rector=Client()
    u=User.objects.create_user('qa@example.invalid')
    Inscripcion.objects.create(usuario=u,correo=u.username)
    alumno.force_login(u)
    a=User.objects.create_superuser('qa_admin','admin@example.invalid',secrets.token_hex())
    seed,_=configurar(a)
    rector.force_login(a)
    assert rector.post('/factor/',dict(codigo=pyotp.TOTP(seed).now())).status_code==302
    # Cadenas de prueba generadas en memoria. El cliente Django nunca sigue enlaces externos.
    for n in range(1,4):
        code=secrets.choice('abcdefghijklmnopqrstuvwxyz')
        url='https://meet.google.com/'+code*3+'-'+code*4+'-'+code*3
        aviso=f'Bloque {n} de 3'
        path='/rectoria/aula/evento/1/change/'
        assert rector.post(path,dict(fase='activo',aviso=aviso,meet=url,abierto='on',_save='Guardar')).status_code==302
        assert not alumno.get('/estado/').json()['meet']
        assert rector.post('/control/operar/',dict(accion='abrir_sala')).status_code==302
        data=alumno.get('/estado/').json()
        assert data['meet']==url and data['aviso']==aviso
        assert url not in Client().get('/').content.decode()
        assert rector.post('/control/operar/',dict(accion='cerrar_sala')).status_code==302
        assert not alumno.get('/estado/').json()['meet']
    print('Tres cambios de sala verificados sin conexión a Meet')
    assert sum(len(c['preguntas']) for c in CASOS.values())==15
    for c in CASOS.values():
        assert len(c['preguntas'])==len(c['fuentes'])
        for (q,ops,correct,pista,feedback),refs in zip(c['preguntas'],c['fuentes']):
            assert q and pista and feedback and 0<=correct<len(ops)
            assert refs and all(0<=i<len(c['datos']) for i in refs)
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome')
        for width,scheme in [(360,'dark'),(1366,'light')]:
            ctx=b.new_context(offline=True,viewport=dict(width=width,height=820),color_scheme=scheme)
            p=ctx.new_page()
            remote=[]
            p.on('request', lambda req: remote.append(req.url) if req.url.startswith('http') else None)
            p.goto((root/'docs/CLASE_SIN_CONEXION.html').as_uri())
            assert p.locator('article').count()==15
            for link in p.locator('nav a').all():
                link.click()
                assert p.url.endswith(link.get_attribute('href'))
            for hint in p.locator('summary').all():
                hint.click()
            assert p.locator('details[open]').count()==15
            assert p.evaluate('document.documentElement.scrollWidth')<=width and not remote
            print(width,scheme,'15 pistas, sin solicitudes externas')
            ctx.close()
        b.close()
    connection.close()
