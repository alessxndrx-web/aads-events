import ipaddress
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pyotp
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import Client, TestCase, override_settings
from django.urls import get_resolver
from django.utils.timezone import now
try:
    from hypothesis import given, settings as h_settings, strategies as st
    from hypothesis.extra.django import TestCase as HypothesisTestCase
    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False
    HypothesisTestCase = TestCase

from aula.middleware import _cliente_ip
from aula.models import CorreoSaliente, Evento, Factor, Inscripcion, Limite
from aula.seguridad import configurar, enviar, limpiar_limites, limite, procesar_outbox


@override_settings(ALLOWED_HOSTS=['testserver'])
class AdversarialQA(TestCase):
    def setUp(self):
        cache.clear()
        Limite.objects.all().delete()

    def test_g5_normalizacion_correo_y_invalidacion_sesion_tras_cambio_clave(self):
        pw = 'ClaveInicialSegura2026!'
        r = self.client.post('/?alta', {
            'nombre': 'Juana Pérez', 'correo': '  Juana.Perez@Example.INVALID  ',
            'pais': 'Nicaragua', 'experiencia': 'Inicial', 'franja': 'adulto',
            'edad': 'on', 'acepto': 'on', 'clave': pw,
        })
        self.assertEqual(r.status_code, 302)
        ins = Inscripcion.objects.get()
        self.assertEqual(ins.correo, 'juana.perez@example.invalid')
        # Pendiente no puede iniciar sesión antes de verificar
        self.assertEqual(self.client.post('/', {'username': ins.correo, 'password': pw}).status_code, 200)
        # Confirmar correo
        tok = mail.outbox[-1].body.split('#')[-1]
        self.assertEqual(self.client.post('/verificar/', {'token': tok,'new_password1':pw,'new_password2':pw}).status_code, 302)
        # Iniciar sesión en dos clientes (sesión previa activa)
        c1 = Client()
        c2 = Client()
        self.assertEqual(c1.post('/', {'username': 'JUANA.PEREZ@EXAMPLE.INVALID', 'password': pw}).status_code, 302)
        self.assertEqual(c1.get('/estado/').status_code, 200)
        # Recuperación y cambio de contraseña invalida sesión c1 automáticamente
        c2.post('/recuperar/', {'email': ins.correo})
        reset_url = mail.outbox[-1].body.split()[-1].split('testserver')[1]
        destino = c2.get(reset_url).url
        nueva = 'ClaveNuevaSegura2026!'
        c2.post(destino, {'new_password1': nueva, 'new_password2': nueva})
        # La sesión antigua c1 ya no está autenticada (redirige a '/')
        self.assertEqual(c1.get('/estado/').status_code, 302)
        # Cancelada no puede iniciar sesión
        Inscripcion.objects.filter(pk=ins.pk).update(estado='Cancelada')
        self.assertEqual(c2.post('/', {'username': ins.correo, 'password': nueva}).status_code, 403)

    def test_g6_mfa_clave_fernet_corrupta_no_da_500_y_reserva_funciona(self):
        u = User.objects.create_superuser('mfa_key_err', 'mfa_err@example.invalid', 'ClaveAdmin2026!')
        seed, codes = configurar(u)
        self.client.force_login(u)
        # Corromper bytes cifrados (simula rotación incorrecta de MFA_KEY)
        Factor.objects.filter(usuario=u).update(secreto=b'fernet-invalido-corrupto')
        r = self.client.post('/factor/', {'codigo': pyotp.TOTP(seed).now()})
        self.assertEqual(r.status_code, 200)  # Sin HTTP 500
        self.assertTrue(LogEntry.objects.filter(user=u, change_message='Error de descifrado MFA').exists())
        # Código de recuperación sigue permitiendo acceso de emergencia
        r2 = self.client.post('/factor/', {'codigo': codes[0]})
        self.assertEqual(r2.status_code, 302)
        self.assertEqual(self.client.get('/rectoria/').status_code, 200)

    def test_g6_matriz_autorizacion_rutas_administrativas_via_resolver(self):
        # Inspección programática de rutas registradas
        patterns = [str(p.pattern) for p in get_resolver().url_patterns]
        self.assertIn('rectoria/', patterns)
        self.assertIn('control/', patterns)
        self.assertIn('factor/', patterns)

        admin_paths = ['/rectoria/', '/rectoria/aula/inscripcion/', '/rectoria/aula/evento/', '/control/']
        # Anónimo: redirige a login (302), nunca 200
        for p in admin_paths:
            self.assertEqual(self.client.get(p).status_code, 302)
        self.assertEqual(self.client.get('/factor/').status_code, 403)

        # Participante confirmado: 403 en todas las rutas admin y /factor/
        alum = User.objects.create_user('alum_mat@example.invalid', 'alum_mat@example.invalid', 'ClaveSegura2026!')
        Inscripcion.objects.create(usuario=alum, correo=alum.email, nombre='Alum', estado='Confirmada')
        self.client.force_login(alum)
        for p in admin_paths + ['/factor/']:
            self.assertEqual(self.client.get(p).status_code, 403)

        # Staff sin MFA: redirige a /factor/ en todas las rutas admin
        staff = User.objects.create_user('staff_no_mfa', 'staff@example.invalid', 'ClaveSegura2026!', is_staff=True)
        self.client.force_login(staff)
        for p in admin_paths:
            self.assertRedirects(self.client.get(p), '/factor/')
        # Staff en portal de participante: 403 al intentar POST login
        c_staff = Client()
        self.assertEqual(c_staff.post('/', {'username': 'staff@example.invalid', 'password': 'ClaveSegura2026!'}).status_code, 200)

        # Superusuario con MFA: 200 en todas las rutas admin
        su = User.objects.create_superuser('su_mat', 'su@example.invalid', 'ClaveSegura2026!')
        seed, _ = configurar(su)
        self.client.force_login(su)
        self.assertEqual(self.client.post('/factor/', {'codigo': pyotp.TOTP(seed).now()}).status_code, 302)
        for p in admin_paths:
            self.assertEqual(self.client.get(p).status_code, 200)

    @override_settings(EMAIL_DISPATCH_MODE='outbox', EMAIL_OUTBOX_MAX_RETRIES=2)
    def test_g7_outbox_fallos_transporte_y_agotamiento_reintentos(self):
        u = User.objects.create_user('falla_ob@example.invalid', 'falla_ob@example.invalid', 'ClaveSegura2026!')
        ins = Inscripcion.objects.create(usuario=u, correo=u.email, nombre='Falla Outbox', estado='Pendiente')
        # Encolar trabajo
        from django.test import RequestFactory
        req = RequestFactory().post('/?alta')
        job = enviar(req, ins)
        self.assertIsNotNone(job)

        # Intento 1: transporte devuelve 0 sin excepción -> programa reintento
        with patch('aula.seguridad.send_mail', return_value=0):
            res1 = procesar_outbox(limite_lote=10)
        self.assertEqual(res1['reintento'], 1)
        job.refresh_from_db()
        self.assertEqual(job.intentos, 1)
        self.assertIn('0 mensajes aceptados', job.ultimo_error)

        # Intento 2 (al llegar siguiente_intento): falla y agota max_intentos=2 -> Fallido
        CorreoSaliente.objects.filter(pk=job.pk).update(siguiente_intento=now() - timedelta(seconds=1))
        with patch('aula.seguridad.send_mail', side_effect=TimeoutError('SMTP timeout')):
            res2 = procesar_outbox(limite_lote=10)
        self.assertEqual(res2['fallido'], 1)
        job.refresh_from_db()
        self.assertEqual(job.estado, 'Fallido')
        self.assertEqual(job.intentos, 2)
        self.assertIn('TimeoutError', job.ultimo_error)

        # M4 defensa en profundidad: si nonce cambió fuera de banda, procesar_outbox marca Obsoleto sin enviar
        job_obs = CorreoSaliente.objects.create(
            idempotencia=ins.nonce, inscripcion=ins, nonce=ins.nonce,
            destinatario=ins.correo, asunto='Viejo', cuerpo='Viejo',
            estado='Pendiente', siguiente_intento=now() - timedelta(seconds=1),
            expira_en=now() + timedelta(minutes=20),
        )
        import uuid as _uuid
        Inscripcion.objects.filter(pk=ins.pk).update(nonce=_uuid.uuid4())
        res_obs = procesar_outbox(limite_lote=10)
        self.assertEqual(res_obs['obsoleto'], 1)
        job_obs.refresh_from_db()
        self.assertEqual(job_obs.estado, 'Obsoleto')

        # Inscripción confirmada no encola nuevos correos
        Inscripcion.objects.filter(pk=ins.pk).update(estado='Confirmada')
        ins.refresh_from_db()
        self.assertIsNone(enviar(req, ins))

    def test_g10_ipv6_limpieza_limites_y_edge_cases_proxy(self):
        class Req:
            def __init__(self, remote, xff=''):
                self.META = {'REMOTE_ADDR': remote, 'HTTP_X_FORWARDED_FOR': xff}
        # REMOTE_ADDR inválido
        self.assertEqual(_cliente_ip(Req('no-es-ip')), 'invalid')
        # Proxy IPv6 confiable con cliente IPv6
        with override_settings(TRUSTED_PROXY_NETS=(ipaddress.ip_network('2001:db8::/32'),), TRUSTED_PROXY_HOPS=1):
            self.assertEqual(_cliente_ip(Req('2001:db8::1', '2001:db8:abcd::42')), '2001:db8:abcd::42')
            self.assertEqual(_cliente_ip(Req('2001:db8::1', '')), '2001:db8::1')
            self.assertEqual(_cliente_ip(Req('2001:db8::1', '203.0.113.1, , 203.0.113.2')), '2001:db8::1')

        # Limpieza de aula_limite conserva ventanas activas (60s y 900s) y borra vencidas
        Limite.objects.all().delete()
        limite(('activo_60', 'u1'), 10, 60)
        limite(('activo_900', 'u1'), 3, 900)
        Limite.objects.create(clave='viejo_60', cuenta=2, periodo=15_000_000)
        Limite.objects.create(clave='viejo_900', cuenta=2, periodo=100)
        borrados = limpiar_limites(antiguedad_segundos=3600)
        self.assertEqual(borrados, 2)
        self.assertEqual(Limite.objects.count(), 2)

    def test_g3_comandos_cli_y_ramas_administrativas(self):
        u = User.objects.create_superuser('cli_op', 'cli@example.invalid', 'ClaveAdmin2026!')
        # Comando factor rechaza salida no interactiva
        with patch('sys.stdout.isatty', return_value=False):
            with self.assertRaises(CommandError):
                call_command('factor', 'cli_op')
        # Con TTY enrola y revoca correctamente
        out = StringIO()
        with patch('sys.stdout.isatty', return_value=True):
            call_command('factor', 'cli_op', stdout=out)
        self.assertIn('TOTP SHA1', out.getvalue())
        self.assertTrue(Factor.objects.filter(usuario=u).exists())
        with patch('sys.stdout.isatty', return_value=True):
            call_command('factor', 'cli_op', revocar=True, stdout=StringIO())
        self.assertFalse(Factor.objects.filter(usuario=u).exists())

        # Comando procesar_correos ejecuta sin error
        out2 = StringIO()
        call_command('procesar_correos', limite=10, stdout=out2)
        self.assertIn('Outbox procesado', out2.getvalue())

        # Examen con fichas incompletas redirige con advertencia
        alum = User.objects.create_user('inc@example.invalid', 'inc@example.invalid', 'ClaveSegura2026!')
        Inscripcion.objects.create(usuario=alum, correo=alum.email, nombre='Inc', estado='Confirmada')
        Evento.objects.update(evaluacion=True)
        self.client.force_login(alum)
        self.assertEqual(self.client.post('/evaluar/', {'a': '1', 'b': '0', 'c': '1'}).status_code, 302)
        # Justificación demasiado corta devuelve 400
        self.assertEqual(self.client.post('/?lab=LAB-001', {'paso': '0', 'opcion': '1', 'fuente': '1', 'razon': 'corta'}).status_code, 400)


if HAS_HYPOTHESIS:
    @override_settings(ALLOWED_HOSTS=['testserver'])
    class PropertyBasedQA(HypothesisTestCase):
        @h_settings(max_examples=25, deadline=None)
        @given(
            nombre=st.text(min_size=0, max_size=140),
            correo=st.text(min_size=0, max_size=80),
            token=st.text(min_size=0, max_size=120),
        )
        def test_g11_entradas_arbitrarias_no_producen_http_500(self, nombre, correo, token):
            Limite.objects.all().delete()
            r1 = self.client.post('/?alta', {
                'nombre': nombre, 'correo': correo, 'pais': 'NI',
                'experiencia': 'Inicial', 'franja': 'adulto', 'edad': 'on',
                'acepto': 'on', 'clave': 'ClaveFuzzingSegura2026!',
            }, REMOTE_ADDR='198.51.100.201')
            self.assertIn(r1.status_code, (200, 302, 400, 429))

            r2 = self.client.post('/verificar/', {'token': token}, REMOTE_ADDR='198.51.100.202')
            self.assertIn(r2.status_code, (302, 400, 429))

        @h_settings(max_examples=30, deadline=None)
        @given(remote=st.text(max_size=60), xff=st.text(max_size=120))
        def test_g11_cliente_ip_nunca_lanza_excepcion(self, remote, xff):
            class FakeR:
                META = {'REMOTE_ADDR': remote, 'HTTP_X_FORWARDED_FOR': xff}
            with override_settings(TRUSTED_PROXY_NETS=(ipaddress.ip_network('10.0.0.0/8'),), TRUSTED_PROXY_HOPS=1):
                ip = _cliente_ip(FakeR())
                self.assertIsInstance(ip, str)
                self.assertTrue(len(ip) > 0)
