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
    def restrict(self, mc20=False):
        # El rol temporal y los permisos desaparecen al revertir el TestCase.
        role='qa_runtime_'+secrets.token_hex(6)
        sql=(Path(__file__).resolve().parents[1]/'ops/seal.sql').read_text()
        grants=sql[sql.index('GRANT USAGE ON SCHEMA'):sql.index('CREATE TABLE public.aads_release')]
        if mc20:
            # Reproducir también las autorizaciones académicas ya definidas para MC20.
            mc_sql=(Path(__file__).resolve().parents[1]/'ops/mc20.sql').read_text()
            grants+='\n'+'\n'.join(line for line in mc_sql.splitlines() if line.startswith('GRANT '))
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

    @override_settings(MC20=True)
    def test_renovacion_provisional_con_rol_restringido(self):
        from .test_mc import Campus
        Campus.setUp(self)
        self.restrict(mc20=True)
        Campus.test_preingreso_sin_correo(self)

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

    def test_sesion_completa_mc32(self):
        import pyotp
        from django.core import mail
        from django.test import Client
        from .catalogo import CASOS
        from .models import Avance, Resultado, Evento
        from .seguridad import configurar

        password = secrets.token_urlsafe(24)
        staff = User.objects.create_superuser('docente', password=password)
        seed, _ = configurar(staff)
        self.restrict()
        teacher, student = Client(), Client()
        self.assertEqual(teacher.post('/rectoria/login/', dict(
            username=staff.username, password=password, next='/control/')).status_code, 302)
        self.assertEqual(teacher.post('/factor/', {'codigo': pyotp.TOTP(seed).now()}).status_code, 302)
        self.assertEqual(teacher.get('/control/').status_code, 200)

        def operate(action, code=''):
            self.assertEqual(teacher.post('/control/operar/', dict(
                accion=action, codigo=code)).status_code, 302)

        self.assertEqual(student.get('/').status_code, 200)
        email = 'sesion@example.invalid'
        self.assertEqual(student.post('/?alta', dict(
            franja='adulto', nombre='Prueba Sesion', correo=email, pais='NI',
            experiencia='Inicial', acepto='on', edad='on')).status_code, 302)
        reg = Inscripcion.objects.get(correo=email)
        self.assertEqual(reg.estado, 'Pendiente')
        password = secrets.token_urlsafe(24)
        self.assertEqual(student.post('/verificar/', dict(token=mail.outbox[-1].body.split('#')[-1],
            new_password1=password, new_password2=password)).status_code, 302)
        student.post('/salir/')
        self.assertEqual(student.post('/', dict(username=email, password=password)).status_code, 302)
        self.assertContains(student.get('/?ruta'), 'Learning Roadmap')
        self.assertEqual(student.get('/control/').status_code, 403)
        operate('cerrar_abierto')
        operate('activo')
        operate('abrir_sala')
        self.assertFalse(student.get('/estado/').json()['sala'])
        for block, (code, case) in enumerate(CASOS.items(), 1):
            notice = f'Bloque {block}/3 · {code}'
            Evento.objects.update(aviso=notice)
            self.assertEqual(student.get('/estado/').json()['aviso'], notice)
            self.assertContains(student.get('/'), notice)
            operate('pausar', code)
            self.assertNotIn(code, student.get('/estado/').json()['labs'])
            operate('publicar', code)
            for step, question in enumerate(case['preguntas']):
                response = student.post('/?lab='+code, dict(paso=step, opcion=question[2],
                    fuente=case['fuentes'][step][0], razon='Justificación sintética de la decisión'), follow=True)
                self.assertContains(response, 'Correcto.')
        self.assertEqual(sum(Avance.objects.filter(alumno=reg.usuario).values_list('paso', flat=True)), 15)
        operate('abrir_evaluacion')
        student.post('/evaluar/', dict(a=1, b=0, c=1))
        self.assertEqual(Resultado.objects.get(alumno=reg.usuario).puntos, 3)
        path = '/rectoria/aula/inscripcion/'
        def action(name):
            return teacher.post(path, dict(action=name, _selected_action=reg.pk, index=0))
        action('emitir')
        self.assertFalse(Certificado.objects.exists())
        self.assertEqual(teacher.post(path+str(reg.pk)+'/change/',
            {'estado':'Confirmada','asistencia':'on','_save':'Guardar'}).status_code, 302)
        self.assertContains(action('exportar'), email)
        action('emitir')
        self.assertContains(student.get('/?certificado'), 'Certificado de participación')
        operate('cerrado')
        status = student.get('/estado/').json()
        self.assertEqual((status['labs'],status['sala'],status['evaluacion']), ([],False,False))
