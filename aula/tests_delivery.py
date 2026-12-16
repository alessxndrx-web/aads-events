import os
from unittest.mock import patch
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.contrib.auth.models import User
from .models import Inscripcion, CorreoSaliente


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_DISPATCH_MODE='outbox')
class Queue(TestCase):
    @patch.dict(os.environ, AADS_WORKER_SECRET='w'*48)
    def test_reset_worker(self):
        u=User.objects.create_user('test@example.invalid','test@example.invalid','Password-de-prueba!')
        Inscripcion.objects.create(usuario=u,correo=u.email)
        for _ in range(2):
            self.client.post('/recuperar/',{'email':u.email})
        self.assertEqual(len(mail.outbox),0)
        self.assertEqual(CorreoSaliente.objects.filter(tipo='clave',estado='Pendiente').count(),1)
        c=Client(enforce_csrf_checks=True)
        path='/interno/correos/'
        self.assertEqual(c.get(path).status_code,405)
        self.assertEqual(c.post(path).status_code,403)
        for n in [1,0]:
            r=c.post(path,HTTP_AUTHORIZATION='Bearer '+'w'*48)
            self.assertEqual(r.json()['aceptado'],n)
        self.assertEqual(len(mail.outbox),1)
        self.assertIn('/clave/',mail.outbox[0].body)
        self.assertFalse(CorreoSaliente.objects.exclude(cuerpo='').exists())
