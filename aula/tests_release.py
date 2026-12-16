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

    def test_pausa_entre_lectura_y_envio(self):
        url='/?lab=LAB-001'
        self.assertContains(self.client.get(url),'name="paso"')
        Laboratorio.objects.filter(codigo='LAB-001').update(publicado=False)
        self.assertContains(self.client.post(url,{'paso':'0'}),'No se guardó',status_code=409)
        self.assertFalse(Avance.objects.exists())

    def test_sala_sin_enlace(self):
        Evento.objects.update(sala=True,meet='')
        self.assertFalse(self.client.get('/estado/').json()['sala'])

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

    def test_control_requires_mfa_and_logs_closure(self):
        from .tests import mfa
        from django.contrib.admin.models import LogEntry
        path='/control/operar/'
        self.assertEqual(self.client.post(path,{'accion':'cerrado'}).status_code,403)
        staff=User.objects.create_superuser('operador',password=None)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(path,{'accion':'cerrado'}).url,'/factor/')
        mfa(self.client,staff)
        for action in ['pausar','publicar']:
            self.assertEqual(self.client.post(path,{'accion':action,'codigo':'LAB-001'}).status_code,302)
            self.assertEqual(Laboratorio.objects.get(codigo='LAB-001').publicado,action=='publicar')
        self.client.post(path,{'accion':'lectura'})
        e=Evento.objects.get(pk=1)
        self.assertEqual(e.fase,'lectura')
        self.assertFalse(e.abierto or e.sala or e.evaluacion)
        self.assertTrue(LogEntry.objects.filter(change_message='lectura').exists())
