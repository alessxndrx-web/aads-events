"""Alta personal de rectoría en la base cerrada. Solo terminal local privada."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
from getpass import getpass

import certifi
from cryptography.fernet import Fernet
import psycopg


def main():
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.getenv('VERCEL'):
        raise SystemExit('Usá una consola privada sin redirección.')
    if any(k.startswith(('AADS_', 'PG', 'SMTP_', 'DJANGO_', 'VERCEL_')) for k in os.environ):
        raise SystemExit('Abrí una consola limpia, sin variables de otros entornos.')
    root = Path(__file__).resolve().parents[1]
    host = 'aads-events-production.vercel.app'
    direct = 'ep-misty-heart-aqe52pzb.c-8.us-east-1.aws.neon.tech'
    if input('Escribí ALTA para crear tu cuenta en producción cerrada: ') != 'ALTA':
        raise SystemExit('Cancelado.')
    username = 'rector'
    email = 'gerencia@aads.education'
    print(f'Cuenta autorizada: {username} ({email}).')
    owner = getpass('Contraseña de aads_owner en Neon: ')
    key = getpass('MFA_KEY de Production en Vercel: ').strip()
    Fernet(key)
    if not secrets.compare_digest(key, getpass('Confirmá MFA_KEY: ').strip()):
        raise SystemExit('Las claves no coinciden.')
    with psycopg.connect(host=direct, user='aads_owner', password=owner,
                         dbname='aads_events_prod', sslmode='verify-full',
                         sslrootcert=certifi.where(), connect_timeout=15) as db:
        state = db.execute("""SELECT fase, abierto, sala, evaluacion,
            (SELECT count(*) FROM auth_user), (SELECT count(*) FROM aula_factor),
            (SELECT count(*) FROM aula_inscripcion), (SELECT count(*) FROM aads_release),
            (SELECT count(*) FROM aula_laboratorio WHERE publicado)
            FROM aula_evento""").fetchall()
        if state != [('preparacion', False, False, False, 0, 0, 0, 1, 0)]:
            raise SystemExit('Base no inicial o abierta. No se modificó ninguna cuenta.')
    # Claves efímeras exclusivas de la consola. No sirven para iniciar el servidor.
    env = dict(os.environ, PGHOST=direct, PGUSER='aads_owner', PGDATABASE='aads_events_prod',
               PGPASSWORD=owner, PGPORT='5432', MFA_KEY=key, AADS_HOST=host,
               AADS_VERCEL_PRODUCTION_HOST=host, AADS_PRODUCTION_AUTH='release@'+host,
               AADS_ENV='production', AADS_MAIL='closed', DJANGO_SETTINGS_MODULE='portal.maintenance')
    for name in ('AADS_SECRET', 'AADS_DB_SEAL', 'AADS_WORKER_SECRET', 'CRON_SECRET'):
        env[name] = secrets.token_urlsafe(48)
    def manage(*args):
        subprocess.run([sys.executable, 'manage.py', *args], cwd=root, env=env, check=True)
    # Usar Django para ejecutar también las señales post_migrate, no marcar SQL a mano.
    manage('migrate', '--noinput')
    with psycopg.connect(host=direct, user='aads_owner', password=owner,
                         dbname='aads_events_prod', sslmode='verify-full',
                         sslrootcert=certifi.where(), connect_timeout=15, autocommit=True) as db:
        catalog = db.execute('SELECT codigo FROM aula_modulo ORDER BY codigo').fetchall()
        expected = [('D',), ('ET',), ('EV',), ('I',), ('II',), ('III',), ('IV',), ('V',)]
        if not catalog:
            db.execute((root / 'ops' / 'mc20.sql').read_text(encoding='utf-8'))
        elif catalog != expected:
            raise SystemExit('Catálogo inesperado; no se creó ninguna cuenta.')
    manage('createsuperuser', '--username', username, '--email', email)
    manage('factor', username)
    print('Cuenta creada. Guarda el secreto en tu autenticador y las reservas fuera de línea.')


if __name__ == '__main__':
    main()
