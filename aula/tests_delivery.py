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

    @override_settings(STAGING=True,TEST_MAILBOX='test@example.invalid')
    def test_preview_rejects_extra_recipients(self):
        from .delivery import PreviewSMTP
        from django.core.mail import EmailMessage
        m=EmailMessage(to=['test@example.invalid'],bcc=['other@example.invalid'])
        with self.assertRaises(PermissionError):
            PreviewSMTP().send_messages([m])

    @patch.dict(os.environ, CRON_SECRET='c'*48)
    def test_cron_recovers_reset_and_scrubs(self):
        from django.utils.timezone import now
        from datetime import timedelta
        u=User.objects.create_user('test@example.invalid','test@example.invalid','Password-de-prueba!')
        Inscripcion.objects.create(usuario=u,correo=u.email)
        path='/interno/cron/'
        auth={'HTTP_AUTHORIZATION':'Bearer '+'c'*48}
        self.assertEqual(self.client.get(path).status_code,403)
        self.assertEqual(self.client.post(path,**auth).status_code,405)
        self.client.post('/recuperar/',{'email':u.email})
        with patch('aula.seguridad.send_mail',side_effect=TimeoutError):
            self.assertEqual(self.client.get(path,**auth).json()['reintento'],1)
        old=now()-timedelta(minutes=3)
        CorreoSaliente.objects.update(estado='Enviando',actualizado=old,siguiente_intento=old)
        self.assertEqual(self.client.get(path,**auth).json()['aceptado'],1)
        self.client.post('/recuperar/',{'email':u.email})
        CorreoSaliente.objects.filter(estado='Pendiente').update(expira_en=old)
        self.assertEqual(self.client.get(path,**auth).json()['expirado'],1)
        self.assertFalse(CorreoSaliente.objects.exclude(cuerpo='').exists())

    def test_interrupted_claim_budget(self):
        from .seguridad import procesar_outbox
        from django.utils.timezone import now
        from datetime import timedelta
        u=User.objects.create_user('qa@example.invalid','qa@example.invalid','password-example')
        Inscripcion.objects.create(usuario=u,correo=u.email)
        self.client.post('/recuperar/',{'email':u.email})
        CorreoSaliente.objects.update(estado='Enviando',intentos=1,max_intentos=1,actualizado=now()-timedelta(minutes=3))
        self.assertEqual(procesar_outbox()['fallido'],1)
        self.assertFalse(CorreoSaliente.objects.get().cuerpo)
        self.assertEqual(len(mail.outbox),0)

    def test_failed_enqueue_rolls_back(self):
        from django.db import IntegrityError
        with patch('aula.seguridad.enviar',side_effect=IntegrityError):
            self.client.post('/?alta',dict(correo='atomic@example.invalid',nombre='Ensayo',pais='NI',
                experiencia='Inicial',edad='on',acepto='on',franja='adulto'))
        self.assertFalse(User.objects.exists())
        self.assertFalse(Inscripcion.objects.exists())

    def test_proxy_chain(self):
        import ipaddress
        from django.test import RequestFactory
        from django.http import HttpResponse
        from .middleware import Proteccion,_cliente_ip
        app=Proteccion(lambda r:HttpResponse(str(r.is_secure())))
        with override_settings(TRUSTED_PROXY_NETS=(ipaddress.ip_network('10.0.0.0/24'),),
                TRUSTED_PROXY_HOPS=2,SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO','https')):
            for peer,xff,proto,ip,secure in [
                ('192.0.2.3','192.0.2.8','https','192.0.2.3',False),
                ('10.0.0.1','192.0.2.8','https,http','10.0.0.1',False),
                ('10.0.0.1','192.0.2.8,192.0.2.9','http','10.0.0.1',False),
                ('10.0.0.1','192.0.2.8,10.0.0.2','https','192.0.2.8',True)]:
                r=RequestFactory().get('/',REMOTE_ADDR=peer,HTTP_X_FORWARDED_FOR=xff,HTTP_X_FORWARDED_PROTO=proto)
                self.assertEqual(_cliente_ip(r),ip)
                self.assertEqual(app(r).content,str(secure).encode())
