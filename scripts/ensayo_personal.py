"""Simulación presencial, únicamente en loopback y sin correo."""
import getpass
import os
from pathlib import Path
import secrets
import sys
import tempfile


def password(profile):
    while True:
        first=getpass.getpass(f'Contraseña temporal de {profile} (mínimo 14 caracteres): ')
        if len(first)>=14 and first==getpass.getpass('Repetí la contraseña: '):
            return first
        print('Revisá longitud y coincidencia.')


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit('Abrí una consola privada sin redirección.')
    if any(os.environ.get(x) for x in ('PGDATABASE','AADS_ENV','VERCEL','SMTP_PASSWORD','DATABASE_URL','DJANGO_SETTINGS_MODULE')):
        raise SystemExit('Usá una consola limpia sin configuración de servidores.')
    root=Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0,str(root))
    os.environ.update(AADS_SECRET=secrets.token_urlsafe(60),DJANGO_SETTINGS_MODULE='portal.settings',
                      AADS_MC20='1',AADS_EMAIL_DISPATCH_MODE='outbox',AADS_TLS='0')
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from django.db import connection
    from django.utils.timezone import now
    from aula.models import User, Inscripcion, Evento
    from aula.seguridad import configurar
    from waitress import serve
    if settings.LIVE or connection.vendor!='sqlite' or settings.EMAIL_BACKEND!='django.core.mail.backends.locmem.EmailBackend':
        raise SystemExit('Requiere ensayo local.')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        connection.settings_dict['NAME']=str(Path(folder)/'ensayo.sqlite3')
        settings.STATIC_ROOT=Path(folder)/'static'
        settings.STORAGES['staticfiles']={'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'}
        call_command('migrate',verbosity=0)
        call_command('collectstatic',interactive=False,verbosity=0)
        print('ENSAYO LOCAL. No reutilicés claves reales. Al cerrar se descarta el avance.')
        guiado='--guiado' in sys.argv
        alumno=secrets.token_urlsafe(15) if guiado else password('estudiante')
        rector=secrets.token_urlsafe(15) if guiado else password('rector')
        while rector==alumno:
            print('Elegí una contraseña distinta.')
            rector=secrets.token_urlsafe(15) if guiado else password('rector')
        alias='estudiante@example.invalid'
        u=User.objects.create_user(alias,alias,alumno)
        Inscripcion.objects.create(usuario=u,alias='alumno',carnet='aads-001',nombre='Ensayo local',correo=alias,verificado=now(),franja='adulto')
        a=User.objects.create_superuser('rector','rector@example.invalid',rector)
        seed,_=configurar(a)
        from aula.mc import instalar
        from aula.models import Material
        from aula.materiales import validar
        instalar()
        for title in ('Masterclass_Overview','Official_Schedule','Student_Handbook','Student_Activity_Guide'):
            doc=next((root.parent/'material20'/'Student').rglob(title+'.pdf'),None)
            if doc:
                raw=validar(doc.read_bytes())
                Material.objects.create(titulo=title,autor=a,descripcion='Copia local para ensayo',
                    categoria='MC20',pdf=raw,tamano=len(raw),estado='publicado',publico='alumno',publicado=now())
        Evento.objects.update(fase='activo',abierto=False,sala=False,evaluacion=False)
        print('Desde /control/curso/ habilitá ET y los módulos que quieras ensayar.')
        print('Solo en tu autenticador, añadí una cuenta temporal AADS Local (TOTP 6 dígitos, 30 s):')
        print(seed)
        if guiado:
            print('SOLO ENSAYO LOCAL · No compartás esta consola.')
            print('Rectoría · Usuario rector · Contraseña temporal',rector)
            print('Estudiante · Usuario alumno · Carné AADS-001 · Contraseña temporal',alumno)
            print('Agregá la clave de arriba al autenticador. Esta cuenta se descarta al cerrar la consola.')
        else:
            input('Pulsá Enter al terminar. No compartás la pantalla. ')
            if os.name=='nt':
                os.system('cls')
        print('Estudiante · http://127.0.0.1:8877/?acceso · estudiante@example.invalid')
        print('Ventana privada · http://127.0.0.1:8877/rectoria/ · rector')
        print('Dejá esta ventana abierta. Ctrl+C para terminar.')
        try:
            serve(get_wsgi_application(),listen='127.0.0.1:8877',threads=4)
        finally:
            connection.close()


if __name__=='__main__':
    main()
