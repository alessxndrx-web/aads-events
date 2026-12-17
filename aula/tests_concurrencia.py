import concurrent.futures
import secrets
import unittest
import pyotp
from django.contrib.auth.models import User
from django.core import signing
from django.db import connection, connections
from django.test import Client, TransactionTestCase, override_settings
from aula.models import Avance, CorreoSaliente, Evento, Factor, Inscripcion, Intento, Laboratorio, Limite
from aula.seguridad import configurar, limite


def _asegurar_datos_base():
    Evento.objects.get_or_create(pk=1, defaults={'sala': True, 'abierto': True})
    for codigo in ('LAB-001', 'LAB-003', 'LAB-005'):
        Laboratorio.objects.get_or_create(codigo=codigo, defaults={'publicado': True})


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_DISPATCH_MODE='outbox')
@unittest.skipUnless(connection.vendor == 'postgresql', 'Las pruebas de concurrencia paralela requieren PostgreSQL')
class ConcurrenciaRealPostgreSQL(TransactionTestCase):
    def setUp(self):
        _asegurar_datos_base()
        Limite.objects.all().delete()

    def _alta_payload(self, correo):
        return {
            'nombre': 'Participante Paralelo Ñ',
            'correo': correo,
            'pais': 'Nicaragua',
            'experiencia': 'Inicial',
            'franja': 'adulto',
            'edad': 'on',
            'acepto': 'on',
            'clave': 'ClaveParalelaSegura2026!',
        }

    @override_settings(ADMISSION_LIMIT=2)
    def test_cupo_atomico(self):
        from threading import Barrier
        barrier=Barrier(6)
        def alta(i):
            try:
                barrier.wait(timeout=20)
                return Client(REMOTE_ADDR=f'192.0.2.{i+1}').post(
                    '/?alta',self._alta_payload(f'cupo{i}@example.invalid')).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(list(pool.map(alta,range(6))).count(302),2)
        self.assertEqual(Inscripcion.objects.filter(estado='Pendiente').count(),2)
        self.assertEqual(User.objects.count(),2)
        self.assertEqual(CorreoSaliente.objects.count(),2)
        Inscripcion.objects.update(estado='Confirmada')
        self.client.post('/?alta',self._alta_payload('otra@example.invalid'))
        self.assertEqual(User.objects.count(),2)
        Evento.objects.update(abierto=False)
        with override_settings(ADMISSION_LIMIT=10):
            self.client.post('/?alta',self._alta_payload('otra@example.invalid'))
        self.assertEqual(User.objects.count(),2)

    def test_inscripciones_paralelas_unicidad_y_cero_huerfanos(self):
        # 1) 8 hilos intentando registrar el MISMO correo simultáneamente
        mismo = f'dup_{secrets.token_hex(4)}@example.invalid'
        def reg_dup(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+10}')
                return c.post('/?alta', self._alta_payload(mismo)).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            statuses = list(pool.map(reg_dup, range(8)))
        self.assertEqual(statuses.count(302), 1)
        self.assertEqual(Inscripcion.objects.filter(correo=mismo).count(), 1)
        self.assertEqual(User.objects.filter(username=mismo).count(), 1)

        # 2) 10 hilos registrando 10 correos distintos en paralelo
        correos = [f'par_{i}_{secrets.token_hex(3)}@example.invalid' for i in range(10)]
        def reg_distinto(args):
            i, correo = args
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+30}')
                return c.post('/?alta', self._alta_payload(correo)).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
            st2 = list(pool.map(reg_distinto, enumerate(correos)))
        self.assertEqual(st2.count(302), 10)
        # Cero usuarios huérfanos
        self.assertEqual(User.objects.filter(is_staff=False).count(), Inscripcion.objects.count())

    def test_confirmaciones_paralelas_distintas_y_mismo_token(self):
        # Crear 12 inscripciones pendientes
        tokens = []
        for i in range(12):
            correo = f'conf_{i}_{secrets.token_hex(3)}@example.invalid'
            u = User.objects.create_user(correo, correo, 'ClaveSegura2026!')
            ins = Inscripcion.objects.create(usuario=u, correo=correo, nombre=f'User {i}', pais='NI', experiencia='Inicial', estado='Pendiente', franja='adulto')
            tokens.append(signing.dumps([ins.pk, str(ins.nonce)], salt='alta'))

        # 12 usuarios confirmando en paralelo desde la misma IP compartida
        def confirmar_uno(tok):
            try:
                c = Client(REMOTE_ADDR='198.51.100.77')
                return c.post('/verificar/', {'token': tok,'new_password1':'OtraPruebaLarga72!','new_password2':'OtraPruebaLarga72!'}).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            st = list(pool.map(confirmar_uno, tokens))
        self.assertEqual(st.count(302), 12)
        self.assertEqual(st.count(429), 0)

        # 8 hilos intentando confirmar el MISMO token simultáneamente: solo 1 debe ganar
        u_race = User.objects.create_user('race@example.invalid', 'race@example.invalid', 'ClaveSegura2026!')
        ins_race = Inscripcion.objects.create(usuario=u_race, correo='race@example.invalid', nombre='Race', pais='NI', experiencia='Inicial', estado='Pendiente', franja='adulto')
        tok_race = signing.dumps([ins_race.pk, str(ins_race.nonce)], salt='alta')
        def confirmar_mismo(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+100}')
                return c.post('/verificar/', {'token': tok_race,'new_password1':'OtraPruebaLarga72!','new_password2':'OtraPruebaLarga72!'}).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            st_race = list(pool.map(confirmar_mismo, range(8)))
        self.assertEqual(st_race.count(302), 1)
        self.assertTrue(all(x in (302, 400, 429) for x in st_race))

    def test_rate_limiting_atomico_en_paralelo(self):
        clave = ('par_test', secrets.token_hex(6))
        def hit(_):
            try:
                return limite(clave, 5, 60)
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
            res = list(pool.map(hit, range(20)))
        self.assertEqual(res.count(True), 5)
        self.assertEqual(res.count(False), 15)

    def test_reenvios_paralelos_dejan_un_solo_trabajo_vigente(self):
        correo = 'reenvio_par@example.invalid'
        u = User.objects.create_user(correo, correo, 'ClaveSegura2026!')
        Inscripcion.objects.create(usuario=u, correo=correo, nombre='Reenvio', pais='NI', experiencia='Inicial', estado='Pendiente', franja='adulto')
        # 3 reenvíos paralelos (dentro de cuota de 3/15min)
        def reenv(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+120}')
                return c.post('/reenviar/', {'correo': correo}).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            st = list(pool.map(reenv, range(3)))
        self.assertEqual(st.count(302), 3)
        pendientes = list(CorreoSaliente.objects.filter(destinatario=correo, estado='Pendiente'))
        obsoletos = CorreoSaliente.objects.filter(destinatario=correo, estado='Obsoleto').count()
        self.assertEqual(len(pendientes), 1)
        self.assertEqual(obsoletos, 2)
        ins = Inscripcion.objects.get(correo=correo)
        self.assertEqual(pendientes[0].nonce, ins.nonce)

    def test_progreso_simultaneo_mismo_paso_sin_duplicados(self):
        correo = 'prog_par@example.invalid'
        u = User.objects.create_user(correo, correo, 'ClaveSegura2026!')
        Inscripcion.objects.create(usuario=u, correo=correo, nombre='Prog', pais='NI', experiencia='Inicial', estado='Confirmada', franja='adulto')
        def guardar(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+140}')
                c.force_login(u)
                return c.post('/?lab=LAB-001', {
                    'paso': '0', 'opcion': '1', 'fuente': '1',
                    'razon': 'Justificación paralela válida para paso cero'
                }).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            st = list(pool.map(guardar, range(8)))
        self.assertEqual(st.count(302), 1)
        self.assertEqual(st.count(409), 7)
        av = Avance.objects.get(alumno=u, laboratorio__codigo='LAB-001')
        self.assertEqual(av.paso, 1)
        self.assertEqual(av.intentos, 1)
        self.assertEqual(Intento.objects.filter(avance=av).count(), 1)

    def test_mfa_consumo_unico_en_paralelo(self):
        admin = User.objects.create_superuser('mfa_par', 'mfa@example.invalid', 'ClaveAdmin2026!')
        seed, codes = configurar(admin)
        totp_code = pyotp.TOTP(seed).now()
        def enviar_totp(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+160}')
                c.force_login(admin)
                return c.post('/factor/', {'codigo': totp_code}).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            st = list(pool.map(enviar_totp, range(6)))
        self.assertEqual(st.count(302), 1)

        # Mismo código de reserva en paralelo: exactamente 1 consumo
        Limite.objects.all().delete()
        reserva = codes[0]
        def enviar_reserva(i):
            try:
                c = Client(REMOTE_ADDR=f'198.51.100.{i+180}')
                c.force_login(admin)
                return c.post('/factor/', {'codigo': reserva}).status_code
            finally:
                connections.close_all()
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            st2 = list(pool.map(enviar_reserva, range(6)))
        self.assertEqual(st2.count(302), 1)
        self.assertEqual(len(Factor.objects.get(usuario=admin).reservas), 7)
