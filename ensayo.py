import os,sys,threading,tempfile,secrets,pyotp
from pathlib import Path
from playwright.sync_api import sync_playwright
from wsgiref.simple_server import make_server,WSGIRequestHandler
sys.path.insert(0,str(Path.cwd()))
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
import django
django.setup()
from django.conf import settings
if settings.LIVE or os.getenv('PGDATABASE') or settings.EMAIL_BACKEND!='django.core.mail.backends.locmem.EmailBackend':
 raise RuntimeError('Se requiere SQLite local y correo en memoria')
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application

from aula.models import Evento,User
from aula.seguridad import configurar
from aula.catalogo import CASOS
from django.core import mail
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
settings.DATABASES['default']['NAME']=tmp.name+'/demo.sqlite3'
from django.db import connection
connection.settings_dict['NAME']=settings.DATABASES['default']['NAME']
call_command('migrate',verbosity=0)
Evento.objects.update(evaluacion=True)
adminpw=secrets.token_urlsafe(20)
a=User.objects.create_superuser('qa','qa@example.invalid',adminpw)
seed,reserves=configurar(a)
class Quiet(WSGIRequestHandler):
 def log_message(self,*args): pass
server=make_server('127.0.0.1',0,get_wsgi_application(),handler_class=Quiet)
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(server.server_port)

with sync_playwright() as pw:
 for engine in sys.argv[1:] or ['chrome','firefox']:
  b=pw.chromium.launch(channel=engine) if engine!='firefox' else pw.firefox.launch(timeout=45000)
  p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('console',lambda m:errors.append((m.text,m.location.get('url','').split('?')[0])) if m.type=='error' else None)
  p.set_default_timeout(10000)
  p.goto(url)
  p.click('[data-track=ai]')
  assert p.is_visible('#ai')
  p.click('#theme')
  p.goto(url+'/?alta')
  assert p.evaluate("document.documentElement.dataset.theme==='dark'")
  alias=secrets.token_hex(8)+'@example.invalid'
  key=secrets.token_urlsafe(20)
  for k,v in dict(nombre='Estudiante de prueba',correo=alias,pais='NI').items():p.fill('#id_'+k,v)
  p.select_option('#id_experiencia','Inicial')
  p.select_option('#id_franja','adulto')
  p.check('#id_edad')
  p.check('#id_acepto')
  p.click('article > form button')
  p.wait_for_url(url+'/')
  p.goto(mail.outbox[-1].body.split()[-1])
  for k in ['new_password1','new_password2']:p.fill('[name='+k+']',key)
  p.click('article form button')
  p.wait_for_url(url+'/')
  def login():
   p.goto(url+'/?acceso')
   p.fill('#id_username',alias)
   p.fill('#id_password',key)
   p.click('article > form button')
   p.wait_for_selector('.campusnav')
  login()
  for code,case in CASOS.items():
   p.goto(url+'/?ruta')
   link=p.locator('ol a[href*="'+code+'"]')
   link.focus()
   p.keyboard.press('Enter')
   for step,q in enumerate(case['preguntas']):
    p.wait_for_selector('#datos button')
    if step==0:
     if code=='LAB-001':
      p.select_option('#instant','0')
      assert p.inner_text('#reading').startswith('0 de 20')
     if code=='LAB-005':
      p.select_option('#claim','1')
      assert 'investigación' in p.inner_text('#contrast')
     p.click('[data-mode=read]')
     assert not p.is_visible('#datos')
     p.click('[data-mode=evidence]')
     p.fill('#filtro','inexistente')
     assert p.locator('blockquote:visible').count()==0
     p.fill('#filtro','')
     p.click('#orden')
     for box in p.locator('#datos input[type=checkbox]').all()[:2]:
      box.check()
     p.click('#compare')
     assert '↔' in p.inner_text('#pair')
    index=case['fuentes'][step][0]
    p.click('blockquote[data-index="'+str(index)+'"] button')
    assert p.input_value('[name=fuente]')==str(index)
    p.check('input[type=radio][value="'+str(q[2])+'"]')
    p.fill('textarea','La ficha registra el intervalo indicado.')
    p.context.set_offline(True)
    p.wait_for_selector('#connection:not(:empty)')
    p.context.set_offline(False)
    if step==0:
     p.reload()
     assert p.input_value('textarea')=='La ficha registra el intervalo indicado.'
     assert p.input_value('[name=fuente]')==str(index)
     assert p.locator('[name=opcion]:checked').input_value()==str(q[2])
    with p.expect_navigation():p.click('#room form button')
    assert 'Correcto.' in p.inner_text('main')
   assert 'Actividad completada' in p.inner_text('main')
  p.click('header form button')
  login()
  assert '15 de 15' in p.inner_text('main')
  p.goto(url+'/?evaluacion')
  for k,v in zip('abc','101'):p.select_option('[name='+k+']',v)
  p.click('main form button')
  p.goto(url+'/?evaluacion')
  assert '3/3' in p.inner_text('main')
  p.click('header form button')
  p.goto(url+'/rectoria/')
  p.fill('#id_username','qa')
  p.fill('#id_password',adminpw)
  p.click('input[type=submit]')
  p.wait_for_selector('[name=codigo]')
  p.fill('[name=codigo]',pyotp.TOTP(seed).now() if engine==(sys.argv[1:] or ['chrome'])[0] else reserves.pop())
  p.click('main form button')
  p.goto(url+'/control/')
  assert 'Panel de instructores' in p.inner_text('main')
  assert not errors,errors[:3]
  print(engine,'OK',flush=True)
  b.close()
server.shutdown()
connection.close()
tmp.cleanup()
