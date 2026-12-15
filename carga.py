import os,sys,time,subprocess,secrets,concurrent.futures,statistics,psutil,math
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
import django
django.setup()
from django.test import Client
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import connections,connection
from django.conf import settings
from aula.models import Inscripcion,Intento
assert not settings.LIVE and os.getenv('PGPORT')=='56591' and os.getenv('PGHOST')=='127.0.0.1' and not User.objects.exists()
settings.ALLOWED_HOSTS.append('testserver')
admin=User.objects.create_superuser('rector',password=secrets.token_hex())
def flujo(i):
    c=Client(REMOTE_ADDR='192.0.2.'+str(i+1))
    correo=secrets.token_hex(8)+'@example.invalid'
    clave=secrets.token_hex()
    muestras=[]
    def medir(k,fn,code):
        t=time.perf_counter()
        try:ok=fn().status_code==code
        except Exception:ok=False
        muestras.append((k,(time.perf_counter()-t)*1000,ok))
        return ok
    try:
        medir('portal',lambda:c.get('/'),200)
        if not medir('alta',lambda:c.post('/?alta',dict(nombre='Ejemplo Prueba',correo=correo,clave=clave,pais='NI',experiencia='Inicial',edad='on',acepto='on')),302):return muestras
        c.post('/salir/')
        if not medir('login',lambda:c.post('/',dict(username=correo,password=clave)),302):return muestras
        medir('ruta',lambda:c.get('/'),200)
        medir('lab',lambda:c.get('/?lab=LAB-001'),200)
        medir('guardar',lambda:c.post('/?lab=LAB-001',dict(paso=0,opcion=1,fuente=1,razon='La fracción da sesenta por ciento')),302)
        if i%10==0:
            c.force_login(admin)
            medir('rectoria',lambda:c.get('/control/'),200)
        return muestras
    finally:connections.close_all()
proc=psutil.Process()
for n in [10,25,50,100,200]:
    t=time.time()
    with concurrent.futures.ThreadPoolExecutor(min(n,8)) as pool:
        rows=sum(pool.map(flujo,range(n)),[])
    print(n, 'seg',round(time.time()-t,2),'RSS_MB',round(proc.memory_info().rss/1e6),'CPU_s_acum',round(sum(proc.cpu_times()[:2]),2),'altas/intentos_acum',Inscripcion.objects.count(),Intento.objects.count(),flush=True)
    for k in sorted(set(r[0] for r in rows)):
        group=[r for r in rows if r[0]==k]
        a=sorted(r[1] for r in group)
        print(k,len(a),sum(not r[2] for r in group),*[round(a[math.ceil(len(a)*q)-1]) for q in (.5,.95,.99)],flush=True)
