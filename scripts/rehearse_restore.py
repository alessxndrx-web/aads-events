"""Restore synthetic data on an isolated local PostgreSQL cluster only."""
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path
import psycopg
from psycopg import sql

if __name__ != '__main__' or os.environ.get('PGHOST')!='127.0.0.1' or os.getenv('AADS_EPHEMERAL_BENCH')!='yes' or os.getenv('AADS_ENV') or os.getenv('VERCEL'):
    raise SystemExit('Solo PostgreSQL efímero local')
if any(os.getenv(k) for k in ('PGHOSTADDR','PGSERVICE','PGSERVICEFILE')):
    raise SystemExit('No se admiten destinos indirectos')
root=Path(__file__).resolve().parents[1]
os.chdir(root)
env=dict(os.environ,AADS_SECRET=secrets.token_urlsafe(48))
src='aads_qa_'+secrets.token_hex(8)
dst='aads_qa_'+secrets.token_hex(8)
def run(*args):
    subprocess.run(args,env=env,check=True)
def create(db):
    ctl.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(sql.Identifier(db)))
    env['PGDATABASE']=db
with psycopg.connect('',dbname='postgres',autocommit=True) as ctl,tempfile.TemporaryDirectory() as d:
    create(src)
    run(sys.executable,'manage.py','migrate','--noinput','--verbosity','0')
    snapshot=str(Path(d)/'fixture.json')
    run(sys.executable,'scripts/cert_pg_restore.py','populate',snapshot)
    if '--template' in sys.argv:
        ctl.execute(sql.SQL('CREATE DATABASE {} TEMPLATE {}').format(sql.Identifier(dst),sql.Identifier(src)))
        env['PGDATABASE']=dst
    else:
        archive=str(Path(d)/'qa.dump')
        run('pg_dump','--format=custom','--no-owner','--no-privileges','--file',archive,src)
        create(dst)
        run('pg_restore','--exit-on-error','--no-owner','--no-privileges','--dbname',dst,archive)
    run(sys.executable,'scripts/cert_pg_restore.py','verify',snapshot)
    with psycopg.connect('',dbname=dst) as db:
        assert db.execute('SELECT count(*) FROM aula_avance a JOIN auth_user u ON a.alumno_id=u.id WHERE a.paso=2').fetchone()==(3,)
        assert db.execute('SELECT count(*) FROM aula_resultado WHERE puntos=3').fetchone()==(1,)
        assert db.execute('INSERT INTO aula_incidencia(detalle,cerrada,fecha) VALUES (%s,false,now()) RETURNING id',('Revisión Ñ',)).fetchone()[0]>0
    print('POST_RESTORE_WRITE_OK')
