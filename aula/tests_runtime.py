from pathlib import Path
import secrets
import unittest

from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase, override_settings
from . import tests
from .models import Limite, Inscripcion, Certificado
from .seguridad import limpiar_limites


@unittest.skipUnless(connection.vendor == 'postgresql', 'Requiere roles PostgreSQL')
@override_settings(ALLOWED_HOSTS=['testserver'])
class Runtime(TestCase):
    def restrict(self):
        # El rol temporal y los permisos desaparecen al revertir el TestCase.
        role='qa_runtime_'+secrets.token_hex(6)
        sql=(Path(__file__).resolve().parents[1]/'ops/seal.sql').read_text()
        grants=sql[sql.index('GRANT USAGE ON SCHEMA'):sql.index('CREATE TABLE public.aads_release')]
        with connection.cursor() as cur:
            cur.execute('CREATE ROLE '+role+' NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE')
            cur.execute(grants.replace('aads_runtime',role))
            cur.execute('SET LOCAL ROLE '+role)
            cur.execute("SELECT current_user, has_table_privilege('auth_user','DELETE'), has_schema_privilege('public','CREATE')")
            self.assertEqual(cur.fetchone(),(role,False,False))

    def test_registration_activation_login(self):
        self.restrict()
        tests.Flujo.test_registro(self)

    def test_progress(self):
        self.restrict()
        tests.Flujo.test_ruta(self)

    def test_reset(self):
        self.restrict()
        tests.Control.setUp(self)
        tests.Control.test_recuperacion(self)

    def test_staff_and_cleanup(self):
        staff=User.objects.create_superuser('qa',password=secrets.token_hex())
        from .seguridad import configurar
        import pyotp
        seed,_=configurar(staff)
        self.restrict()
        self.client.force_login(staff)
        self.assertEqual(self.client.post('/factor/',{'codigo':pyotp.TOTP(seed).now()}).status_code,302)
        self.assertEqual(self.client.get('/control/').status_code,200)
        u=User.objects.create_user('qa-student')
        r=Inscripcion.objects.create(usuario=u,nombre='Ensayo',correo='qa@example.invalid')
        path='/rectoria/aula/inscripcion/'
        self.assertEqual(self.client.post(path+str(r.pk)+'/change/',{'asistencia':'on','_save':'Guardar'}).status_code,302)
        r.refresh_from_db()
        self.assertTrue(r.asistencia)
        self.client.post(path,dict(action='emitir',_selected_action=r.pk,index=0))
        self.assertTrue(Certificado.objects.filter(registro=r).exists())
        Limite.objects.create(clave='old',periodo=1)
        limpiar_limites()
        self.assertFalse(Limite.objects.filter(clave='old').exists())
