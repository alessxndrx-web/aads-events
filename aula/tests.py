from django.test import TestCase,override_settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import Evento,Avance,Laboratorio
from .catalogo import CASOS
import secrets

@override_settings(ALLOWED_HOSTS=['testserver'])
class Flujo(TestCase):
    def test_registro(self):
        p=secrets.token_urlsafe(18)
        data=dict(franja='adulto',nombre='Ejemplo Uno',correo='uno@example.invalid',pais='NI',experiencia='Inicial',acepto='on',clave=p)
        self.client.post('/?alta',data)
        self.assertFalse(User.objects.exists())
        data['edad']='on'
        self.assertEqual(self.client.post('/?alta',data).status_code,302)
        token=mail.outbox[-1].body.split('#')[-1]
        self.assertEqual(self.client.post('/verificar/',dict(token=token)).status_code,302)
        self.assertEqual(self.client.post('/verificar/',dict(token=token)).status_code,400)
        self.assertContains(self.client.get('/'),'confirmada')
        self.client.post('/salir/')
        self.client.post('/?alta',data)
        self.assertEqual(User.objects.count(),1)
        self.assertEqual(self.client.post('/',dict(username='uno@example.invalid',password=p)).status_code,302)
    def test_ruta(self):
        u=User.objects.create_user('uno')
        self.client.force_login(u)
        Inscripcion.objects.create(usuario=u,nombre='Uno',correo='uno@example.invalid',pais='NI',experiencia='Inicial')
        for k,c in CASOS.items():
            url='/?lab='+k
            self.assertEqual(self.client.post(url,dict(paso=0,opcion=88)).status_code,400)
            for n,q in enumerate(c['preguntas']):
                r=self.client.post(url,dict(paso=n,opcion=q[2],fuente=c['fuentes'][n][0],razon='Explicación ficticia suficiente'),follow=True)
                self.assertContains(r,'Correcto.')
                self.assertEqual(self.client.post(url,dict(paso=n,opcion=q[2],fuente=c['fuentes'][n][0],razon='Explicación ficticia suficiente')).status_code,409)
            self.assertContains(r,'Actividad completada')
        self.assertEqual(self.client.post('/evaluar/',dict(a=1,b=0,c=1)).status_code,403)
        Evento.objects.update(evaluacion=True)
        for v in [1,0]:self.client.post('/evaluar/',dict(a=v,b=0,c=v))
        self.assertEqual(Resultado.objects.get().puntos,3)
        self.client.logout()
        dos=User.objects.create_user('dos')
        Inscripcion.objects.create(usuario=dos,correo='dos@example.invalid')
        self.client.force_login(dos)
        self.assertNotContains(self.client.get(url),'Actividad completada')
        self.assertEqual(self.client.get('/rectoria/').status_code,403)
        self.client.force_login(u)
        self.assertContains(self.client.get(url),'Actividad completada')
        Laboratorio.objects.update(publicado=False)
        self.assertEqual(self.client.get(url).status_code,302)
    def test_panel(self):
        mfa(self.client,User.objects.create_superuser('prueba',password=secrets.token_hex()))
        self.assertEqual(self.client.get('/rectoria/').status_code,200)
        e=Evento.objects.get()
        e.meet='https://example.org/'
        self.assertRaises(ValidationError,e.full_clean)
        self.assertEqual(self.client.get('/guia/').status_code,200)

from .models import Inscripcion,Certificado,Resultado
from django.core import mail
from django.test import Client

@override_settings(ALLOWED_HOSTS=['testserver'])
class Control(TestCase):
    def setUp(self):
        self.u=User.objects.create_user('test@example.invalid','test@example.invalid',secrets.token_urlsafe())
        self.r=Inscripcion.objects.create(usuario=self.u,correo=self.u.email,nombre='Nombre Sintético')
        self.client.force_login(self.u)
    def test_suspension(self):
        Inscripcion.objects.update(estado='Suspendida')
        self.assertEqual(self.client.get('/estado/').status_code,403)
        self.assertNotIn('_auth_user_id',self.client.session)
    def test_aviso(self):
        Evento.objects.update(aviso='Pausa',sala=False)
        self.assertEqual(self.client.get('/estado/').json()['aviso'],'Pausa')
    def test_privacidad(self):
        self.assertEqual(self.client.get('/control/').status_code,403)
        self.assertEqual(self.client.get('/rectoria/aula/inscripcion/').status_code,403)
    def test_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/?alta',{}).status_code,403)
    def test_recuperacion(self):
        self.client.logout()
        self.client.post('/recuperar/',{'email':self.u.email})
        self.assertEqual(len(mail.outbox),1)
        url=mail.outbox[0].body.split()[-1].split('testserver')[1]
        destino=self.client.get(url).url
        clave=secrets.token_urlsafe()
        self.client.post(destino,dict(new_password1=clave,new_password2=clave))
        self.u.refresh_from_db()
        self.assertTrue(self.u.check_password(clave))
    def test_exportacion(self):
        mfa(self.client,User.objects.create_superuser('admin',password=secrets.token_hex()))
        self.assertEqual(self.client.get('/control/').status_code,200)
        path='/rectoria/aula/inscripcion/'
        def accion(k):return self.client.post(path,dict(action=k,_selected_action=self.r.pk,index=0))
        export=accion('exportar')
        self.assertContains(export,self.r.correo)
        self.assertContains(export,'puntos_sobre_3')
        accion('emitir')
        self.assertFalse(Certificado.objects.exists())
        Inscripcion.objects.update(asistencia=True)
        accion('emitir')
        c=Certificado.objects.get()
        url=f'/validar/{c.verificacion}/'
        self.assertContains(self.client.get(url),'vigente')
        Certificado.objects.update(revocado=True)
        self.assertContains(self.client.get(url),'Revocado')

    def test_pausa_y_reapertura(self):
        rector=Client()
        mfa(rector,User.objects.create_superuser('director',password=secrets.token_hex()))
        lab=Laboratorio.objects.get(codigo='LAB-001')
        path=f'/rectoria/aula/laboratorio/{lab.pk}/change/'
        for publicado in (False,True):
            datos={'_save':'Guardar'}
            if publicado:datos['publicado']='on'
            self.assertEqual(rector.post(path,datos).status_code,302)
            self.assertEqual('LAB-001' in self.client.get('/estado/').json()['labs'],publicado)
            self.assertEqual(self.client.get('/?lab=LAB-001').status_code,200 if publicado else 302)
            self.assertEqual(self.client.get('/?lab=LAB-005').status_code,200)
    def test_reintento(self):
        url='/?lab=LAB-001'
        for opcion in (0,1):
            self.client.post(url,dict(paso=0,opcion=opcion,fuente=1,razon='Cálculo de porcentaje verificado'))
        avance=Avance.objects.get()
        self.assertEqual((avance.paso,avance.intentos,avance.intento_set.count()),(1,2,2))


from .seguridad import configurar
from unittest.mock import patch
from django.db import IntegrityError
import pyotp

def mfa(client,u):
    seed,_=configurar(u)
    client.force_login(u)
    assert client.post('/factor/',{'codigo':pyotp.TOTP(seed).now()}).status_code==302

@override_settings(ALLOWED_HOSTS=['testserver'])
class Seguridad(TestCase):
    def datos(self):
        return dict(correo='test@example.invalid',nombre='Persona Prueba',edad='on',acepto='on',clave=secrets.token_hex(),franja='adulto',pais='NI',experiencia='Inicial')
    def test_colision(self):
        with patch('aula.models.Inscripcion.save',side_effect=IntegrityError()):
            r=self.client.post('/?alta',self.datos())
        self.assertEqual(r.status_code,200)
        self.assertIn('correo',r.context['form'].errors)
        self.assertFalse(User.objects.exists())
        self.assertNotIn('_auth_user_id',self.client.session)
    def test_menor(self):
        self.client.post('/?alta',dict(self.datos(),franja='menor'))
        self.assertFalse(User.objects.exists())
    def test_factor(self):
        u=User.objects.create_superuser('admin',password=secrets.token_hex())
        self.client.force_login(u)
        self.assertRedirects(self.client.get('/control/'),'/factor/')
        seed,codes=configurar(u)
        for code in [pyotp.TOTP(seed).now(),codes[0]]:
            self.assertEqual(self.client.post('/factor/',dict(codigo=code)).status_code,302)
            self.assertEqual(self.client.get('/control/').status_code,200)
            self.assertEqual(self.client.post('/factor/',dict(codigo=code)).status_code,200)
        configurar(u,True)
        self.assertEqual(self.client.get('/control/').status_code,302)
    def test_reenvio(self):
        data=self.datos()
        self.client.post('/?alta',data)
        token=mail.outbox[-1].body.split('#')[-1]
        for _ in range(3):self.client.post('/reenviar/',data)
        self.assertEqual(self.client.post('/reenviar/',data).status_code,429)
        self.assertEqual(self.client.post('/verificar/',dict(token=token)).status_code,400)
        self.assertEqual(self.client.post('/reenviar/',{'correo':'otro@example.invalid'}).status_code,302)
    def test_fallo(self):
        with patch('aula.seguridad.send_mail',side_effect=OSError()):
            self.client.post('/?alta',self.datos())
        self.assertEqual(Inscripcion.objects.get().envio,'Error de envío')
    def test_caducidad(self):
        self.client.post('/?alta',self.datos())
        token=mail.outbox[-1].body.split('#')[-1]
        import time
        with patch('django.core.signing.time.time',return_value=time.time()+1900):
            self.assertEqual(self.client.post('/verificar/',dict(token=token)).status_code,400)
