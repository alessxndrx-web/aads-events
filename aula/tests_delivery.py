import os
from unittest.mock import patch
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.contrib.auth.models import User
from .models import Inscripcion, CorreoSaliente


@override_settings(ALLOWED_HOSTS=['testserver'], EMAIL_DISPATCH_MODE='outbox')
class Queue(TestCase):
    def test_reset_consumido_limpia_cola(self):
        from urllib.parse import urlsplit
        import secrets
        u=User.objects.create_user('qa@example.invalid','qa@example.invalid',secrets.token_hex())
        Inscripcion.objects.create(usuario=u,correo=u.email)
        self.client.post('/recuperar/',{'email':u.email})
        job=CorreoSaliente.objects.get()
        url=urlsplit(job.cuerpo.split()[-1]).path
        form=self.client.get(url).url
        pw=secrets.token_hex()
        self.assertEqual(self.client.post(form,dict(new_password1=pw,new_password2=pw)).status_code,302)
        job.refresh_from_db()
        self.assertEqual((job.estado,job.cuerpo),('Obsoleto',''))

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
