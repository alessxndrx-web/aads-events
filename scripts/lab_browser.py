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
 size(1440)
 p.emulate_media(reduced_motion='no-preference')
 go('/')
 p.screenshot(path=out/'Carga.png')
 p.wait_for_selector('.brandIntro',state='hidden')
 p.emulate_media(reduced_motion='reduce')
 snap('Portada',1440)
 size(390);snap('Portada',390);size(1440)
 go('/?acceso');p.fill('[name=username]',u.username);p.fill('[name=password]',pw1);p.click('.account button')
 p.wait_for_selector('.railLab')


 size(1440)
 assert p.locator('.cards article').count()==5
 assert p.locator('.railLab a[href^="/?m="]').evaluate_all("es=>es.map(e=>e.search)") == ['?m=I','?m=II','?m=III','?m=IV','?m=V','?m=D']
 go('/?m=D')
 assert p.locator('#auditLab').count()==1
 def audit(command,expected):
  p.fill('#auditCommand input',command);p.press('#auditCommand input','Enter')
  assert expected in p.locator('#auditScreen').inner_text()
 host='http://portal.aads.test'
 audit('curl.exe -i '+host+'/api/constancias/501','401 Unauthorized')
 audit('curl.exe -i '+host+'/robots.txt','/legacy/diagnostico')
 audit('curl.exe -i '+host+'/legacy/diagnostico','AADS{CONFIG_FICTICIA_20}')
 badlogin='curl.exe -i -X POST '+host+'/login -d "usuario=alumno&clave=incorrecta'
 audit(badlogin+'"','401 Unauthorized')
 audit(badlogin+'&modo=demo"','Set-Cookie: sesion=demo-alumno')
 audit('curl.exe -i -X POST '+host+'/login -d "usuario=alumno&clave=demo"','Set-Cookie: sesion=demo-alumno')
 prefix='curl.exe -i -b "sesion=demo-alumno" '+host
 audit(prefix+'/api/constancias/501','EST-305')
 audit(prefix+'/api/constancias/502','EST-418')
 audit(prefix+'/api/constancias/999','500 Internal Server Error')
 audit('curl.exe -I '+host+'/','Content-Type')
 audit('curl.exe -i https://example.invalid/','fuera del alcance')
 p.click('#auditFix')
 audit(badlogin+'&modo=demo"','401 Unauthorized')
 audit('curl.exe -i '+host+'/legacy/diagnostico','404 Not Found')
 audit('curl.exe -i -X POST '+host+'/login -d "usuario=alumno&clave=demo"','Set-Cookie: sesion=demo-alumno')
 audit(prefix+'/api/constancias/501','EST-305')
 audit(prefix+'/api/constancias/502','403 Forbidden')
 audit(prefix+'/api/constancias/999','404 Not Found')
 audit('curl.exe -I '+host+'/','X-Content-Type-Options: nosniff')
 assert p.locator('#auditCount').inner_text()=='6/6 comprobaciones'
 p.wait_for_selector('output:has-text("Borrador guardado")')
 p.reload()
 assert 'Versión corregida' in p.locator('#auditVersion').inner_text()
 for theme in ['light','dark']:
  p.evaluate("(theme)=>{localStorage.setItem('aads-theme',theme);document.documentElement.dataset.theme=theme}",theme)
  size(1440);snap('Desafio-'+theme,1440,True)
  size(390);snap('Desafio-'+theme,390,True)
 p.evaluate("()=>{localStorage.setItem('aads-theme','light');document.documentElement.dataset.theme='light'}")
 size(1440);go('/')
 snap('Laboratorios',1440,True)
 p.click('#fold');p.reload()
 assert p.is_visible('.labShell.folded')
 snap('Compacta',1440)
 p.click('#fold')
 go('/?masterclass')
 assert p.locator('.mc details').count()==6
 for d in p.locator('.mc summary').all():d.click()
 for code in ['I','II','III','IV','V']:
  size(1440)
  go('/?m='+code)
  assert not p.locator('a[href^="/material/"]').count()

  from aula.terminal import FILES
  filename=FILES[{'I':2,'II':4,'III':7,'V':9,'IV':11}[code]][0]
  assert not p.is_visible('#decision')
  for command in ['pwd','ls','desconocido','clear','cat '+filename]:
   p.fill('#command input',command);p.press('#command input','Enter')
  assert p.is_visible('#decision')
  assert p.locator('#decision input[type=radio]').count()==3
  p.locator('#decision input[type=radio]').nth(1).check()
  p.fill('[name=reason]','Justificación individual de prueba')
  p.wait_for_selector('output:has-text("Borrador guardado")')
  p.locator('#instrument select').first.select_option(index=1)
  p.wait_for_selector('output:has-text("Borrador guardado")')
  p.wait_for_timeout(1800)
  snap(code,1440,True)
  p.reload()
  assert p.is_visible('#decision')
  assert p.locator('#decision input[type=radio]').nth(1).is_checked()
  assert p.locator('[name=reason]').input_value()=='Justificación individual de prueba'
  assert p.locator('#instrument select').first.evaluate('e=>e.selectedIndex')==1
  size(390);snap(code,390,True)
  print(code,issues[-3:],flush=True)
 b.close()
server.close()
assert not issues,issues
