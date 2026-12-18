"""Comprobar el sello en PostgreSQL efímero local sin datos externos."""
import hashlib
import os
import secrets
import sys
from pathlib import Path
import psycopg
from django.core.exceptions import ImproperlyConfigured

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from portal.isolation import verify

if (os.getenv('PGHOST')!='127.0.0.1' or os.getenv('AADS_EPHEMERAL_BENCH')!='yes'
        or os.getenv('PGDATABASE')!='aads_qa_stress' or os.getenv('AADS_ENV')):
    raise SystemExit('Solo clúster local efímero')
with psycopg.connect('',autocommit=True) as c:
    c.execute('CREATE DATABASE aads_events_prod TEMPLATE template0')
    c.execute('CREATE ROLE aads_runtime LOGIN')
# Ajustar solo la conexión local en el proceso migrador de este arnés.
import django
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
django.setup()
from django.db import connection
from django.core.management import call_command
connection.settings_dict['NAME']='aads_events_prod'
call_command('migrate','aula','0007',verbosity=0)
call_command('migrate',verbosity=0)
seal=secrets.token_urlsafe(36)
sql=(root/'ops/seal.sql').read_text().replace(":'fingerprint'","'"+hashlib.sha256(seal.encode()).hexdigest()+"'")
with psycopg.connect('',dbname='aads_events_prod',autocommit=True) as c:
    c.execute("INSERT INTO django_session VALUES ('qa','x',now())")
    try:
        c.execute(sql)
    except psycopg.errors.RaiseException:
        c.execute('ROLLBACK')
    else:
        raise AssertionError('Aceptó sesiones de ensayo')
    c.execute("DELETE FROM django_session WHERE session_key='qa'")
    c.execute(sql)
    c.execute((root/'ops/mc20.sql').read_text())
    c.execute('SET ROLE aads_runtime')
    assert c.execute("SELECT count(*) FROM aula_modulo WHERE estado='bloqueado'").fetchone()==(8,)
    for table in ('aula_cuaderno','aula_material'):
        for perm in ('SELECT','INSERT','UPDATE'):
            assert c.execute('SELECT has_table_privilege(current_user,%s,%s)',(table,perm)).fetchone()[0]
        assert c.execute("SELECT has_sequence_privilege(current_user,%s,'USAGE')",(table+'_id_seq',)).fetchone()[0]
    verify(c,seal)
    try:
        verify(c,'other')
    except ImproperlyConfigured:
        pass
    else:
        raise AssertionError('Sello inválido aceptado')
    assert c.execute('SELECT abierto,sala,evaluacion FROM aula_evento').fetchone()==(False,False,False)
    print('OK · base vacía, rechazo de sesión previa, rol, sello y cierre')

from django.contrib.auth.models import User
from django.conf import settings
from django.test import Client
from aula.seguridad import configurar
from portal.isolation import check_runtime
import pyotp
u=User.objects.create_superuser('rector',password=secrets.token_urlsafe(36))
seed,_=configurar(u)
settings.ALLOWED_HOSTS=['testserver']
os.environ['AADS_DB_SEAL']=seal
with connection.cursor() as cur:
    cur.execute('SET ROLE aads_runtime')
check_runtime()
client=Client()
client.force_login(u)
assert client.post('/factor/',{'codigo':pyotp.TOTP(seed).now()}).status_code==302
assert client.get('/control/').status_code==200
print('OK · preflight, MFA y control con rol restringido')

settings.MC20=True
assert client.get('/control/curso/').status_code==200
assert client.get('/rectoria/aula/material/').status_code==200
print('OK MC20 cerrado, permisos de tablas y secuencias, panel y materiales')
