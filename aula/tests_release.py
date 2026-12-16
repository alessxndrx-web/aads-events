from unittest.mock import patch
from django.test import TestCase, override_settings
from django.core.cache import cache
from django.contrib.auth.models import User
from .models import Evento, Laboratorio, Inscripcion, Avance
from .seguridad import cupo_estado


@override_settings(ALLOWED_HOSTS=['testserver'])
class Masterclass(TestCase):
    def setUp(self):
        u=User.objects.create_user('test@example.invalid')
        Inscripcion.objects.create(usuario=u,correo=u.username)
        self.client.force_login(u)

    def test_post_evento(self):
        Evento.objects.update(fase='lectura',sala=True,evaluacion=True)
        self.assertContains(self.client.get('/?lab=LAB-001'),'Material de consulta')
        self.assertFalse(self.client.get('/estado/').json()['sala'])
        self.assertEqual(self.client.post('/?lab=LAB-001',{'paso':'0'}).status_code,409)
        self.assertEqual(self.client.post('/evaluar/').status_code,403)
        Evento.objects.update(fase='cerrado')
        self.assertEqual(self.client.get('/guia/').status_code,403)
        self.assertEqual(self.client.get('/estado/').json()['labs'],[])
        self.assertFalse(Avance.objects.exists())

    def test_guia(self):
        Laboratorio.objects.filter(codigo='LAB-003').update(publicado=False)
        response=self.client.get('/guia/')
        self.assertNotContains(response,'LAB-003')
        self.assertIn('no-store',response['Cache-Control'])
        self.client.logout()
        self.assertEqual(self.client.get('/guia/').status_code,302)

    @patch('aula.seguridad.time')
    def test_cupo_distribuido(self,clock):
        clock.time.return_value=1800000001
        for _ in range(6):
            cache.clear()
            self.assertTrue(all(cupo_estado('qa') for _ in range(5)))
        cache.clear()
        self.assertFalse(cupo_estado('qa'))
        clock.time.return_value+=60
        self.assertTrue(cupo_estado('qa'))
