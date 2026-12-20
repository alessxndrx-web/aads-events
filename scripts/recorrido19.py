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
Evento.objects.update(evaluacion=True,fase='activo',abierto=True)
a=User.objects.create_superuser('qa','qa@example.invalid',pw1)
seed,_=configurar(a)
portal.urls.urlpatterns.append(path('qa/<int:code>/',lambda request,code:HttpResponse(status=code)))
from aula.models import Material,Cuaderno
from aula.programa import CAMPUS_ORDER,ITEMS,EXAM,UNITS
from django.core import mail
from pypdf import PdfWriter
from io import BytesIO
writer=PdfWriter()
writer.add_blank_page(width=300,height=300)
buf=BytesIO()
writer.write(buf)
raw=buf.getvalue()
doc=Material.objects.create(titulo='Horario',descripcion='Programa',categoria='Agenda',pdf=raw,tamano=len(raw),estado='publicado',publico='alumno')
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
 p.set_default_timeout(20000)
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
 go('/?alta')
 p.fill('[name=nombre]','Ejemplo de ensayo')
 p.locator('[name=correo]').first.fill('ensayo@example.invalid')
 p.fill('[name=pais]','NI')
 p.select_option('[name=franja]','adulto')
 p.select_option('[name=experiencia]','Inicial')
 for n in ['edad','acepto']:p.check('[name='+n+']')
 with p.expect_response(lambda r:r.request.method=='POST') as result:p.click('.account button')
 assert result.value.status==302


 go('/verificar/#'+mail.outbox[-1].body.split('#')[-1].strip())
 for x in ['new_password1','new_password2']:p.fill('[name='+x+']',pw1)
 p.click('article form button')
 from concurrent.futures import ThreadPoolExecutor
 dbpool=ThreadPoolExecutor(1)
 student=dbpool.submit(User.objects.get,username='ensayo@example.invalid').result()
 def login():
  go('/?acceso');p.fill('[name=username]',student.username);p.fill('[name=password]',pw1);p.click('.account button');p.wait_for_selector('.railLab')
 login()
 go('/?masterclass')
 with p.expect_download() as download:p.click('a[href="/material/'+str(doc.pk)+'/"]')
 assert download.value.path().read_bytes()==raw
 print('OK alta, correo local, login y descarga',flush=True)
 for code in CAMPUS_ORDER:
  steps=UNITS[code][2]
  go('/?m='+code)
  for n in steps:
   book=dbpool.submit(Cuaderno.objects.get,avance__alumno=student,avance__laboratorio__modulo__codigo=code).result()
   if 1<n<=12:
    from aula.terminal import FILES
    for cmd in ('ls','cat '+FILES[n][0]):
     p.fill('#command input',cmd);p.press('#command input','Enter')
    control=p.locator('#instrument select').first
    control.select_option(index=1)
    assert p.inner_text('#observation')
    p.click('#attach')
    assert p.input_value('#work textarea')
    print('Instrumento',n,flush=True)
   if n<=12:
    p.fill('#work textarea','Ensayo personal')
    if n==2:
     p.wait_for_selector('output:has-text("Borrador guardado")')
     p.click('form[action="/salir/"] button')
     login();go('/?m=I')
     assert p.input_value('#work textarea')=='Ensayo personal'
    if n>1:p.fill('[name=choice]',str(1+book.orden[str(n)].index(ITEMS[n]['key'])))
    else:p.check('[name=choice][value="'+str(book.orden[str(n)].index(ITEMS[n]['key']))+'"]')
   elif n==13:
    for field in p.locator('#work textarea').all():field.fill('Prueba')
   else:
    for key,_,_,answer in EXAM:p.check('[name="'+key+'"][value="'+str(book.orden[key].index(answer))+'"]')
   if n!=steps[-1]:
    p.click('#work button[type=submit]')
    p.click('#nextTask')
   else:
    with p.expect_navigation():p.click('#work button[type=submit]')
  print('OK',code,flush=True)
 assert '6/6' in p.inner_text('body')
 go('/?certificado');assert 'pendiente' in p.inner_text('body')
 p.click('form[action="/salir/"] button')
 go('/rectoria/login/');p.fill('#id_username','qa');p.fill('#id_password',pw1);p.click('input[type=submit]')
 p.fill('[name=codigo]',pyotp.TOTP(seed).now());p.click('main form button')
 go('/control/curso/');assert '13/13' in p.inner_text('body')
 print('OK MFA y resultados',issues)
 b.close()
server.close()
