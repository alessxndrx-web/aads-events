from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import RequestFactory, TestCase, override_settings

from .models import Inscripcion
from .seguridad import enviar, procesar_outbox, _ejecutar_trabajo_reclamado


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_DISPATCH_MODE='outbox')
class Integridad(TestCase):
    def setUp(self):
        self.request = RequestFactory().post('/?alta')
        u = User.objects.create_user('qa@example.invalid')
        self.ins = Inscripcion.objects.create(usuario=u, correo=u.username, estado='Pendiente')

    def test_personal_sin_factor_no_recibe_datos_de_sala(self):
        self.client.force_login(User.objects.create_user('docente', is_staff=True))
        self.assertEqual(self.client.get('/estado/').status_code, 403)

    def test_reenvio_durante_transporte_no_reabre_trabajo(self):
        job = enviar(self.request, self.ins)

        def resend(*args):
            enviar(self.request, self.ins)
            return 1

        with patch('aula.seguridad.send_mail', side_effect=resend):
            procesar_outbox()
        job.refresh_from_db()
        self.assertEqual(job.estado, 'Obsoleto')
        self.assertEqual(job.cuerpo, '')
        self.assertEqual(procesar_outbox()['aceptado'], 1)

    def test_entrega_en_curso_no_se_puede_reclamar(self):
        job = enviar(self.request, self.ins)

        def simultaneous(*args):
            self.assertEqual(_ejecutar_trabajo_reclamado(job.pk), 'ignorado')
            return 1

        with patch('aula.seguridad.send_mail', side_effect=simultaneous) as send:
            procesar_outbox()
        self.assertEqual(send.call_count, 1)
        job.refresh_from_db()
        self.assertEqual(job.cuerpo, '')
