"""Ejecutar con AADS_SECRET efímero desde la raíz tras collectstatic. Solo SQLite local."""
import os,sys,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from waitress import create_server
sys.path.insert(0,str(Path.cwd()))
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
import django
django.setup()
from django.conf import settings
if settings.LIVE or os.getenv('PGDATABASE'):raise RuntimeError('Solo local')
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application
from django.test import Client
from django.db import connection
from aula.models import User,Inscripcion,Evento
from aula.seguridad import configurar
from aula.catalogo import CASOS
from django.http import HttpResponse
from django.urls import path
import portal.urls,pyotp,secrets
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
settings.DATABASES['default']['NAME']=tmp.name+'/demo.sqlite3'
connection.settings_dict['NAME']=settings.DATABASES['default']['NAME']
call_command('migrate',verbosity=0)
pw1=secrets.token_urlsafe(24)
u=User.objects.create_user('demo@example.invalid',password=pw1)
i=Inscripcion.objects.create(usuario=u,nombre='Estudiante de prueba',correo=u.username)
settings.MC20=True
from aula.mc import instalar
from aula.models import Modulo
instalar()
Modulo.objects.update(estado='activo')
Evento.objects.update(evaluacion=True,fase='activo',abierto=False)
a=User.objects.create_superuser('qa','qa@example.invalid',pw1)
seed,_=configurar(a)
portal.urls.urlpatterns.append(path('qa/<int:code>/',lambda request,code:HttpResponse(status=code)))
server=create_server(get_wsgi_application(),host='127.0.0.1',port=0,threads=4)
threading.Thread(target=server.run,daemon=True).start()
url='http://127.0.0.1:'+str(server.effective_port)
engine=sys.argv[1]
out=Path(sys.argv[2])
out.mkdir(parents=True,exist_ok=True)
issues=[]
with sync_playwright() as pw:
 b=pw.firefox.launch(timeout=50000) if engine=='firefox' else pw.chromium.launch(channel=engine)
 p=b.new_page(reduced_motion='reduce')
 p.set_default_timeout(7000)
 p.on('pageerror',lambda e:issues.append(str(e)))
 p.on('console',lambda e:issues.append(e.text[:120]) if e.type=='error' and 'Failed to load resource' not in e.text else None)
 p.on('requestfailed',lambda r:issues.append(r.url.split('?')[0]+' '+str(r.failure)) if r.failure!='net::ERR_ABORTED' else None)
 p.on('response',lambda r:issues.append(str(r.status)+' '+r.url.split('?')[0]) if r.status>=400 and '/qa/' not in r.url else None)
 sizes=[1440,320,360,390,414,768,1024,1280,1920] if engine=='chrome' else [390,1440]
 def snap(name,w,full=False):
  p.evaluate('document.fonts.ready')
  flaws=p.evaluate("""()=>[...document.querySelectorAll('button,a,summary,h1,h2,h3,input,select,textarea')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.left>-100&& (r.right>innerWidth+2||r.left< -1||e.scrollWidth>e.clientWidth+4&&e.clientWidth>0&&!e.matches('input,textarea,select'))}).map(e=>e.outerHTML.slice(0,42))""")
  if flaws or p.evaluate('document.documentElement.scrollWidth>innerWidth'):issues.append([name,w,flaws[:3]])
  p.screenshot(path=out/f'{name}-{w}.png',full_page=full,animations='disabled')
 def size(w):p.set_viewport_size(dict(width=w,height=900 if w>=1024 else 844))
 def go(route,status=200):
  r=p.goto(url+route);assert r.status==status,(route,r.status)
 go('/?acceso');p.fill('[name=username]',u.username);p.fill('[name=password]',pw1);p.click('.account button')
 p.wait_for_selector('.campusnav')

 for code in ['ET','I','II','III','V','IV','D','EV']:
  go('/?m='+code)
  for w in [320,390,768,1440]:
   size(w)
   if w in [390,768]:p.click('#theme')
   snap(code,w,True)
  print(code,issues[-2:],flush=True)
 go('/?m=I')
 p.click('[data-note]')
 p.context.set_offline(True)
 p.fill('#work textarea','Evidencia de ensayo')
 p.wait_for_selector('output:has-text("Sin confirmación")')
 assert any('/progreso/I/' in str(x) for x in issues)
 issues[:]=[x for x in issues if '/progreso/I/' not in str(x)]
 p.context.set_offline(False)
 p.wait_for_selector('output:has-text("Borrador guardado")')
 p.reload()
 assert p.input_value('#work textarea')=='Evidencia de ensayo'
 p.click('#tip')
 p.wait_for_selector('#hint:not(:empty)')
 p.locator('#work input[type=radio]').first.check()
 p.click('#work button[type=submit]')
 p.wait_for_function("document.querySelector('#nextTask:not([hidden])') || !document.querySelector('#work textarea')?.value || document.querySelector('.notice')?.textContent.includes('Revisá')")
 print('issues',issues)
 b.close()
server.close()
assert not issues
