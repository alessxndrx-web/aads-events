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
Evento.objects.update(evaluacion=True)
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
 for w in sizes:
  size(w);go('/');snap('portal',w)
  if w<=1200:p.locator('.mobileMenu>summary').click()
  m=p.locator('.menu:visible>summary');m.focus();p.keyboard.press('Enter')
  assert p.locator('.menu[open] a:visible').count()==4
  snap('menu',w);p.keyboard.press('Escape');assert not p.locator('.menu[open]').count()
  m.click();p.locator('.menu[open] a').first.click()
  assert p.url.endswith('#programa-I')
  for j,d in enumerate(p.locator('.course details').all()):
   d.locator('summary').click()
   assert d.locator('li:visible').count()==[10,12,11,11][j]
  snap('catalog',w,True)
  p.locator('#masterclass details summary').click();p.locator('#masterclass').evaluate('e=>e.scrollIntoView()');snap('masterclass',w)
  p.fill('#demo input','60');p.click('#demo button');assert 'Correcto' in p.inner_text('#demo output')
  for n,r in [('alta','/?alta'),('login','/?acceso'),('reset','/recuperar/')]:
   go(r);snap(n,w,True)
  if w in (390,1440):
   go('/');p.click('#theme');snap('dark',w);p.click('#theme')
   for code in (400,403,404,429,500,503):
    go('/qa/'+str(code)+'/',code);snap(str(code),w)
  if w==1440:
   go('/');p.evaluate("document.documentElement.style.zoom='2'");snap('zoom200',w)
   go('/');assert 'Programas' in p.locator('header').aria_snapshot()
   p.locator('.menu:visible>summary').click();p.locator('h1').click()
   assert not p.locator('.menu[open]').count()
  print('public',w,issues[-2:])
 go('/?alta')
 p.fill('[name=nombre]','Ejemplo de ensayo')
 p.locator('[name=correo]').first.fill('ensayo@example.invalid')
 p.fill('[name=pais]','NI')
 p.select_option('[name=franja]','adulto')
 p.select_option('[name=experiencia]','Inicial')
 for n in ['edad','acepto']:p.check('[name='+n+']')
 with p.expect_response(lambda r:r.request.method=='POST') as result:p.click('.account button')
 assert result.value.status==302

 go('/?acceso');p.fill('[name=username]',u.username);p.fill('[name=password]',pw1);p.click('.account button')
 p.wait_for_selector('.campusnav')
 for name,route in [('campus','/'),('roadmap','/?ruta'),('soc','/?lab=LAB-001'),('risk','/?lab=LAB-003'),('ai','/?lab=LAB-005')]:
  go(route)
  for w in sizes:size(w);snap(name,w,True)
  print(name,issues[-3:])
 size(390);go('/?lab=LAB-001')
 case=CASOS['LAB-001'];p.check('[name=opcion][value="'+str(case['preguntas'][0][2])+'"]')
 p.click('[data-mode=evidence]');p.locator('blockquote[data-index="'+str(case['fuentes'][0][0])+'"] button').click()
 p.fill('textarea','Justificación sintética de prueba');p.reload()
 assert 'sintética' in p.input_value('textarea')
 p.click('#room form button');p.wait_for_selector('#room[data-step="1"]')
 p.reload();p.wait_for_selector('#room[data-step="1"]');print('saved')
 p.click('form[action="/salir/"] button')
 go('/rectoria/login/');p.fill('[name=username]','qa');p.fill('[name=password]',pw1);p.click('[type=submit]')
 p.wait_for_selector('[name=codigo]');snap('factor',390);p.fill('[name=codigo]',pyotp.TOTP(seed).now());p.click('.narrow button')
 p.wait_for_url(url+'/rectoria/')
 for n,r in [('admin','/rectoria/'),('live','/control/'),('list','/rectoria/aula/inscripcion/')]:
  go(r)
  for w in sizes:size(w);snap(n,w,True)
 go('/control/');p.locator('button[value=pausar]').first.click();p.wait_for_selector('button[value=publicar]');p.locator('button[value=publicar]').first.click()
 print('DONE',issues)
 assert not [v for v in issues if 'unload is not allowed' not in str(v)],issues
 b.close()
server.close()
assert Inscripcion.objects.filter(correo='ensayo@example.invalid',estado='Pendiente').exists()
connection.close()
