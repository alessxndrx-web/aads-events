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


 size(1440)
 assert p.locator('.cards article').count()==5
 snap('Laboratorios',1440,True)
 go('/?masterclass')
 assert p.locator('.mc details').count()==6
 for d in p.locator('.mc summary').all():d.click()
 for code in ['I','II','III','V','IV']:
  size(1440)
  go('/?m='+code)
  assert not p.locator('a[href^="/material/"]').count()
  field=p.locator('#command input')
  field.fill('desconocido');field.press('Enter')
  assert 'no reconocido' in p.inner_text('#screen')
  p.click('#quick button:last-child')
  assert not p.inner_text('#screen')
  for b1 in p.locator('#quick button').all()[:-2]:b1.click()
  field.press('ArrowUp');assert field.input_value()
  field.fill('')
  if code=='I':p.click('[data-note]')
  if code=='II':p.select_option('#classify',index=1)
  if code=='III':p.click('.line');p.locator('.visor summary').first.click()
  if code in ('IV','V'):
   p.fill('#buscar','1089')
   assert p.locator('#logs div:visible').count()==1
   p.click('#reverse')
   p.fill('#buscar','')
  if code=='IV':p.locator('.visor label select').first.select_option(index=1)
  p.wait_for_selector('output:has-text("Borrador guardado")')
  assert p.input_value('[name=trace]')
  snap(code,1440,True)
  p.reload()
  assert p.input_value('[name=trace]')
  size(390);snap(code,390,True)
  print(code,issues[-3:],flush=True)
 b.close()
server.close()
assert not issues,issues
