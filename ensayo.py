import os, subprocess, sys, time, urllib.request, secrets, concurrent.futures, statistics
from playwright.sync_api import sync_playwright
if os.getenv('AADS_ENV')=='production' or os.getenv('PGDATABASE'):
    raise RuntimeError('Solo SQLite de ensayo')
base='http://127.0.0.1:8884'
p=subprocess.Popen([sys.executable,'-m','waitress','--listen=127.0.0.1:8884','--threads=8','portal.wsgi:application'],stderr=subprocess.DEVNULL)
def carga(i):
    t=time.perf_counter()
    try:
        with urllib.request.urlopen(base,timeout=20) as r:
            assert b'AADS' in r.read()
        return round((time.perf_counter()-t)*1000)
    except Exception:return -1
try:
    for _ in range(20):
        if carga(0)>=0:break
        time.sleep(.5)
    with sync_playwright() as pw:
        fallos=[]
        for engine,options in [(pw.chromium,dict(channel='chrome')),(pw.chromium,dict(channel='msedge')),(pw.firefox,{})]:
            try:
                b=engine.launch(timeout=35000,**options)
                page=b.new_page(viewport={'width':360,'height':800})
                page.set_default_timeout(35000)
                page.route('**/static/*',lambda route:(time.sleep(.4),route.continue_()))
                page.goto(base+'/?alta')
                alias=secrets.token_hex(6)+'@example.invalid'
                clave=secrets.token_urlsafe(18)
                for k,v in dict(nombre='Ejemplo Alumno',correo=alias,pais='NI',clave=clave).items():page.fill('#id_'+k,v)
                page.select_option('#id_experiencia','Inicial')
                page.check('#id_edad')
                page.check('#id_acepto')
                page.locator('article form button').click()
                page.locator('nav a').first.focus()
                page.keyboard.press('Enter')
                page.locator('#filtro').wait_for()
                page.wait_for_load_state('load')
                page.fill('#filtro','503')
                assert page.locator('blockquote:visible').count()==1, page.locator('blockquote:visible').all_text_contents()
                page.fill('#filtro','')
                for _ in range(2):
                    page.locator('input[value="1"][type=radio]').check()
                    page.select_option('select[name=fuente]','1')
                    page.fill('textarea','Los registros permiten comparar las cifras')
                    page.locator('article form button').click()
                page.wait_for_selector('h3:text("Actividad completada")')
                for w in [360,768,1440]:
                    page.set_viewport_size(dict(width=w,height=800))
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),page.evaluate('[innerWidth,...Array.from(document.querySelectorAll("*")).filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>e.tagName)]')
                page.context.set_offline(True)
                page.wait_for_timeout(1000)
                page.context.set_offline(False)
                page.reload()
                page.locator('header button').click()
                page.fill('#id_username',alias)
                page.fill('#id_password',clave)
                page.locator('article form button').click()
                page.locator('nav a').first.click()
                page.wait_for_selector('h3:text("Actividad completada")')
                print(options or 'firefox','OK 360 768 1440 y retorno',flush=True)
                b.close()
            except Exception as exc:
                fallos.append(str(options))
                print(options or 'firefox',repr(exc)[:300],flush=True)
                if 'b' in locals():b.close()
        if fallos:raise RuntimeError('Revisar navegadores '+str(fallos))
finally:
    p.terminate()
    p.wait()