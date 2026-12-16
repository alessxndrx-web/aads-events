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
        self.assertFalse(User.objects.get().has_usable_password())
        self.assertEqual(self.client.post('/verificar/',dict(token=token)).status_code,400)
        self.assertEqual(self.client.post('/verificar/',dict(token=token,new_password1=p,new_password2='otra')).status_code,400)
        anterior=p
        p=secrets.token_urlsafe(20)
        self.assertEqual(self.client.post('/verificar/',dict(token=token,new_password1=p,new_password2=p)).status_code,302)
        self.assertFalse(User.objects.get().check_password(anterior))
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


from .models import Limite,Factor
from django.contrib.admin.models import LogEntry
from django.core.cache import cache

import ipaddress
from datetime import timedelta
from django.utils.timezone import now
from .models import CorreoSaliente
from .middleware import _cliente_ip
from .seguridad import procesar_outbox

@override_settings(ALLOWED_HOSTS=['testserver'])
class Fase12Validacion(TestCase):
    def setUp(self):
        cache.clear()
        Limite.objects.all().delete()

    def _alta_datos(self, correo):
        return dict(correo=correo,nombre='Persona Prueba',edad='on',acepto='on',clave=secrets.token_urlsafe(16),franja='adulto',pais='NI',experiencia='Inicial')

    def test_verificacion_simultanea_sin_429_red_compartida(self):
        # Comprobación funcional secuencial en red compartida (concurrencia paralela real en tests_concurrencia.py)
        tokens=[]
        for i in range(15):
            correo=f'u{i}@example.invalid'
            r=self.client.post('/?alta',self._alta_datos(correo),REMOTE_ADDR='198.51.100.50')
            self.assertEqual(r.status_code,302)
            tokens.append(mail.outbox[-1].body.split('#')[-1])
        for tok in tokens:
            r=self.client.post('/verificar/',dict(token=tok,new_password1='OtraPruebaLarga72!',new_password2='OtraPruebaLarga72!'),REMOTE_ADDR='198.51.100.50')
            self.assertEqual(r.status_code,302)
        self.assertEqual(Inscripcion.objects.filter(estado='Confirmada').count(),15)

    def test_verificacion_abuso_mismo_token_429(self):
        for _ in range(6):
            r=self.client.post('/verificar/',dict(token='token-invalido-repetido'),REMOTE_ADDR='198.51.100.60')
            self.assertEqual(r.status_code,400)
        r=self.client.post('/verificar/',dict(token='token-invalido-repetido'),REMOTE_ADDR='198.51.100.60')
        self.assertEqual(r.status_code,429)

    @patch('aula.seguridad.time')
    def test_polling_sin_escrituras_bd_y_con_limite_memoria(self, clock):
        clock.time.return_value=1800000010
        u=User.objects.create_user('poll@example.invalid','poll@example.invalid',secrets.token_urlsafe(16))
        Inscripcion.objects.create(usuario=u,correo=u.email,nombre='Poll User')
        self.client.force_login(u)
        Limite.objects.all().delete()
        for _ in range(30):
            self.assertEqual(self.client.get('/estado/').status_code,200)
        self.assertEqual(Limite.objects.count(),0)
        self.assertEqual(self.client.get('/estado/').status_code,429)
        clock.time.return_value+=60
        self.assertEqual(self.client.get('/estado/').status_code,200)

    @override_settings(TRUSTED_PROXY_NETS=(),TRUSTED_PROXY_HOPS=1)
    def test_proxy_no_confiable_ignora_xff_y_protege_rate_limit(self):
        class FakeReq:
            def __init__(self,remote,xff=''):
                self.META={'REMOTE_ADDR':remote,'HTTP_X_FORWARDED_FOR':xff}
        # Acceso directo: XFF falsificado se ignora
        self.assertEqual(_cliente_ip(FakeReq('198.51.100.9','203.0.113.1')),'198.51.100.9')
        # Intentar evadir rate limit cambiando XFF desde origen directo debe bloquearse igual
        for i in range(6):
            r=self.client.post('/verificar/',dict(token='tok-spoof'),REMOTE_ADDR='198.51.100.9',HTTP_X_FORWARDED_FOR=f'203.0.113.{i+1}')
            self.assertEqual(r.status_code,400)
        r=self.client.post('/verificar/',dict(token='tok-spoof'),REMOTE_ADDR='198.51.100.9',HTTP_X_FORWARDED_FOR='203.0.113.99')
        self.assertEqual(r.status_code,429)

    @override_settings(TRUSTED_PROXY_NETS=(ipaddress.ip_network('10.0.0.0/8'),),TRUSTED_PROXY_HOPS=1)
    def test_proxy_confiable_valida_saltos_y_rechaza_cabecera_invalida(self):
        class FakeReq:
            def __init__(self,remote,xff=''):
                self.META={'REMOTE_ADDR':remote,'HTTP_X_FORWARDED_FOR':xff}
        # Proxy confiable con 1 salto ignora IP inyectada a la izquierda por cliente
        self.assertEqual(_cliente_ip(FakeReq('10.0.0.5','1.1.1.1, 203.0.113.5')),'203.0.113.5')
        # Cabecera XFF malformada cae de vuelta a REMOTE_ADDR
        self.assertEqual(_cliente_ip(FakeReq('10.0.0.5','evil-host, not-an-ip')),'10.0.0.5')
        # Origen fuera de TRUSTED_PROXY_NETS ignora XFF
        self.assertEqual(_cliente_ip(FakeReq('192.0.2.8','203.0.113.5')),'192.0.2.8')

    def test_mfa_rotacion_auditoria_y_rutas(self):
        u=User.objects.create_superuser('auditor',password=secrets.token_urlsafe(16))
        normal=User.objects.create_user('alum@example.invalid','alum@example.invalid',secrets.token_urlsafe(16))
        Inscripcion.objects.create(usuario=normal,correo=normal.email,nombre='Alumno')
        self.client.force_login(normal)
        self.assertEqual(self.client.get('/factor/').status_code,403)
        self.assertEqual(self.client.get('/rectoria/').status_code,403)
        self.assertEqual(self.client.get('/control/').status_code,403)
        self.client.logout()

        self.client.force_login(u)
        self.assertRedirects(self.client.get('/rectoria/'),'/factor/')
        self.assertRedirects(self.client.get('/control/'),'/factor/')
        seed,codes=configurar(u)
        totp_spaced=pyotp.TOTP(seed).now()
        totp_spaced=totp_spaced[:3]+' '+totp_spaced[3:]
        self.assertEqual(self.client.post('/factor/',dict(codigo=totp_spaced)).status_code,302)
        self.assertEqual(self.client.get('/rectoria/').status_code,200)
        seed2,codes2=configurar(u)
        self.assertRedirects(self.client.get('/rectoria/'),'/factor/')
        self.assertRedirects(self.client.get('/control/'),'/factor/')
        self.assertEqual(self.client.post('/factor/',dict(codigo='000000')).status_code,200)
        self.assertEqual(self.client.post('/factor/',dict(codigo=codes2[0])).status_code,302)
        self.assertEqual(len(Factor.objects.get(usuario=u).reservas),7)
        self.assertEqual(self.client.post('/factor/',dict(codigo=codes2[0])).status_code,200)
        configurar(u,revocar=True)
        self.assertRedirects(self.client.get('/rectoria/'),'/factor/')
        acciones=set(LogEntry.objects.filter(user=u,object_repr='MFA').values_list('change_message',flat=True))
        self.assertTrue({'Enrolamiento o rotación','TOTP válido','Segundo factor rechazado','Reserva consumida','Revocación'}.issubset(acciones))

    @override_settings(EMAIL_DISPATCH_MODE='outbox',EMAIL_OUTBOX_MAX_RETRIES=2)
    def test_outbox_persistencia_reintentos_obsolescencia_recuperacion_y_expiracion(self):
        # 1. Encola en PostgreSQL/SQLite sin enviar inmediatamente
        r=self.client.post('/?alta',self._alta_datos('outbox@example.invalid'))
        self.assertEqual(r.status_code,302)
        self.assertEqual(len(mail.outbox),0)
        job1=CorreoSaliente.objects.get(destinatario='outbox@example.invalid')
        self.assertEqual(job1.estado,'Pendiente')
        self.assertEqual(Inscripcion.objects.get(correo='outbox@example.invalid').envio,'En cola')

        # 2. Reenvío marca trabajo previo como Obsoleto
        self.client.post('/reenviar/',{'correo':'outbox@example.invalid'})
        job1.refresh_from_db()
        self.assertEqual(job1.estado,'Obsoleto')
        job2=CorreoSaliente.objects.filter(destinatario='outbox@example.invalid',estado='Pendiente').get()

        # 3. Fallo transitorio programa reintento con backoff y registra error
        with patch('aula.seguridad.send_mail',side_effect=OSError('SMTP temporal')):
            res=procesar_outbox(limite_lote=10)
        self.assertEqual(res['reintento'],1)
        job2.refresh_from_db()
        self.assertEqual(job2.estado,'Pendiente')
        self.assertEqual(job2.intentos,1)
        self.assertTrue(job2.ultimo_error)
        self.assertNotIn('SMTP temporal',job2.ultimo_error)
        self.assertGreater(job2.siguiente_intento,now())

        # 4. Recuperación tras caída: trabajo atorado en 'Enviando' > 120s se reclama y entrega
        CorreoSaliente.objects.filter(pk=job2.pk).update(estado='Enviando',siguiente_intento=now()-timedelta(seconds=5),actualizado=now()-timedelta(seconds=180))
        res=procesar_outbox(limite_lote=10)
        self.assertEqual(res['aceptado'],1)
        job2.refresh_from_db()
        self.assertEqual(job2.estado,'Aceptado')
        self.assertEqual(Inscripcion.objects.get(correo='outbox@example.invalid').envio,'Aceptado por transporte')

        # 5. Expiración: trabajo vencido se marca Expirado sin enviar
        self.client.post('/?alta',self._alta_datos('expira@example.invalid'))
        job_exp=CorreoSaliente.objects.get(destinatario='expira@example.invalid')
        CorreoSaliente.objects.filter(pk=job_exp.pk).update(expira_en=now()-timedelta(seconds=10))
        res=procesar_outbox(limite_lote=10)
        self.assertEqual(res['expirado'],1)
        job_exp.refresh_from_db()
        self.assertEqual(job_exp.estado,'Expirado')
