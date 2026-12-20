"""Recorrido concurrente en PostgreSQL local desechable."""
import os,sys,time,secrets,statistics,threading,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path.cwd()))
os.environ.update(DJANGO_SETTINGS_MODULE='portal.settings',AADS_MC20='1')
import django
django.setup()
from django.conf import settings
from django.test import Client
from django.db import connections
from django.core.management import call_command
from aula.mc import instalar
from aula.models import User,Inscripcion,Cuaderno,Intento,Evento,Modulo,Factor
from aula.programa import CAMPUS_ORDER,ITEMS,EXAM,FIELDS,UNITS
if settings.LIVE or os.getenv('PGHOST')!='127.0.0.1' or os.getenv('PGDATABASE')!='aads_qa_stress' or os.getenv('AADS_EPHEMERAL_BENCH')!='yes':
    raise RuntimeError('Solo ensayo local')
settings.ALLOWED_HOSTS=['testserver']
call_command('migrate','aula','0007',verbosity=0)
call_command('migrate',verbosity=0)
instalar()
Evento.objects.update(abierto=False,fase='activo',evaluacion=True)
Modulo.objects.update(estado='activo')
admin=User.objects.create_superuser('ensayo')
factor=Factor.objects.create(usuario=admin,secreto=b'test')
teacher=Client()
teacher.force_login(admin)
session=teacher.session
session['factor']=str(factor.version)
session.save()
for count in map(int,sys.argv[1:]):
    tag=secrets.token_hex(4)
    gate=threading.Barrier(count)
    timings=[]
    def run(i):
        try:
            u=User.objects.create_user(tag+str(i))
            Inscripcion.objects.create(usuario=u,nombre=u.username,correo=u.username+'@example.invalid')
            c=Client()
            c.force_login(u)
            gate.wait(timeout=70)
            def check(method,url,*args):
                start=time.monotonic()
                r=method(url,*args)
                timings.append(time.monotonic()-start)
                assert r.status_code==200,(url,r.status_code)
                return r
            for code in CAMPUS_ORDER:
                steps=UNITS[code][2]
                check(c.get,'/?m='+code)
                b=Cuaderno.objects.get(avance__alumno=u,avance__laboratorio__modulo__codigo=code)
                for n in steps:
                    url='/progreso/'+code+'/'
                    data={'reason':u.username}
                    if 1<n<13:
                        from aula.terminal import FILES
                        data['trace']='cat '+FILES[n][0]
                    if n<13:data['choice']=b.orden[str(n)].index(ITEMS[n]['key'])
                    elif n==13:data.update({k:u.username for k in FIELDS})
                    else:data.update({k:b.orden[k].index(key) for k,_,_,key in EXAM})
                    for op in ['draft','send']:
                        b.revision=check(c.post,url,dict(data,rev=b.revision,op=op)).json()['rev']
                check(c.get,'/pulso/')
            assert Intento.objects.filter(avance__alumno=u,razon=u.username,acierto=True).count()==11
            assert Cuaderno.objects.get(pk=b.pk).puntos==6
        finally:connections.close_all()
    start=time.monotonic()
    polls=0
    with ThreadPoolExecutor(max_workers=count) as pool:
        jobs=[pool.submit(run,i) for i in range(count)]
        while not all(j.done() for j in jobs):
            assert teacher.get('/control/curso/?fragment=1').status_code==200
            polls+=1
            time.sleep(2)
        for j in jobs:j.result()
    html=teacher.get('/control/curso/?fragment=1').content
    assert all((tag+str(i)).encode() in html for i in range(count))
    print('RESULT',json.dumps(dict(users=count,requests=len(timings),polls=polls,seconds=round(time.monotonic()-start,2),p95=round(statistics.quantiles(timings,n=100)[94],3),maximum=round(max(timings),3))),flush=True)
