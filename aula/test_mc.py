from django.test import TestCase,override_settings
from django.template.loader import render_to_string
from .programa import ITEMS,UNITS,CAMPUS_ORDER

class Mapa(TestCase):
    def test_visores(self):
        self.assertEqual([n for _,_,steps,_ in UNITS.values() for n in steps],list(range(1,15)))
        self.assertEqual(sum(x["tiempo_min"] for x in ITEMS.values()),65)
        for code in ("I","II","III","V","IV"):
            html=render_to_string("visor.html",dict(code=code))
            self.assertIn("<h3>",html)
            self.assertNotIn("https://",html)


from .mc import instalar
from .models import User,Inscripcion,Cuaderno,Modulo,Evento,Intento
@override_settings(MC20=True)
class Campus(TestCase):
    def setUp(self):
        instalar()
        Evento.objects.filter(pk=1).update(fase='activo',evaluacion=True)
        Modulo.objects.update(estado='activo')
        self.u=User.objects.create_user('test20')
        Inscripcion.objects.create(usuario=self.u,correo='test20@example.invalid',nombre='Prueba')
        self.client.force_login(self.u)

    def test_constancia_mc(self):
        from .models import Certificado
        from django.utils.timezone import now
        staff=self.teacher()
        r=self.u.inscripcion
        def issue():
            staff.post('/rectoria/aula/inscripcion/',dict(action='emitir',_selected_action=r.pk,index=0))
        self.client.get('/?m=D')
        issue()
        self.assertFalse(Certificado.objects.exists())
        r.asistencia=True
        r.save()
        issue()
        self.assertFalse(Certificado.objects.exists())
        Cuaderno.objects.update(enviado=now())
        issue()
        issue()
        cert=Certificado.objects.get()
        path='/validar/'+str(cert.verificacion)+'/'
        self.assertContains(self.client.get(path),'vigente')
        cert.revocado=True
        cert.save()
        self.assertContains(self.client.get(path),'Revocado')

    def test_manual(self):
        import secrets
        from django.test import Client
        staff=self.teacher()
        path='/control/estudiante/'
        self.assertEqual(self.client.get(path).status_code,403)
        self.assertContains(staff.get(path),'Crear estudiante')
        pw=secrets.token_urlsafe(18)
        data=dict(nombre='Prueba',correo='otro@example.invalid',alias='Alumno01',carnet='AADS-003',telefono='+505 12345678',pais='NI',franja='adulto',experiencia='Inicial',edad='on',acepto='on',clave=pw,repetir=pw)
        Evento.objects.update(abierto=False)
        self.assertEqual(staff.post(path,data).status_code,302)
        account=Inscripcion.objects.get(alias='alumno01')
        self.assertTrue(account.temporal)
        c=Client()
        self.assertEqual(c.post('/',dict(username='AADS-003',password=pw)).status_code,302)
        self.assertEqual(c.get('/').url,'/renovar/')
        self.assertEqual(c.get('/material/1/').url,'/renovar/')
        new=secrets.token_urlsafe()
        self.assertEqual(c.post('/renovar/',dict(new_password1=new,new_password2=new)).status_code,302)
        self.assertContains(c.get('/'),'Recorrido')
        for identity in ['alumno01','AADS-003','otro@example.invalid']:
            c.logout()
            self.assertEqual(c.post('/',dict(username=identity,password=new)).status_code,302)
            self.assertEqual(c.get('/control/curso/').status_code,403)
        data.update(alias='AADS-003',carnet='AADS-111',correo='otra@example.invalid')
        self.assertContains(staff.post(path,data),'en uso')
        self.assertFalse(User.objects.filter(username=data['correo']).exists())

    def test_prealta_lote(self):
        staff=self.teacher()
        path='/control/estudiantes/'
        self.assertEqual(self.client.get(path).status_code,403)
        ans=staff.post(path,dict(nombres='Una Persona\nOtra Persona'))
        self.assertEqual(ans.status_code,200)
        self.assertIn('attachment',ans['Content-Disposition'])
        created=Inscripcion.objects.filter(correo__isnull=True)
        self.assertEqual(created.count(),2)
        for r in created:
            self.assertTrue(r.temporal)
            self.assertIsNone(r.verificado)
            self.assertFalse(r.usuario.is_staff)
            self.assertFalse(r.usuario.is_superuser)
            self.assertEqual(r.condiciones,'')
        retry=staff.post(path,dict(nombres='Una Persona\nTercera Persona'))
        self.assertContains(retry,'No se creó ninguna cuenta')
        self.assertEqual(created.count(),2)

    def test_preingreso_sin_correo(self):
        import secrets
        from django.test import Client
        pw=secrets.token_urlsafe(18)
        u=User.objects.create_user('alumno_provisional',password=pw)
        r=Inscripcion.objects.create(usuario=u,alias='alumno_provisional',correo=None,
            nombre='Preingreso',temporal=True,condiciones='',franja='sin_dato',envio='Prealta sin correo')
        c=Client()
        self.assertEqual(c.post('/',dict(username=r.alias,password=pw)).status_code,302)
        self.assertEqual(c.get('/?m=I').url,'/renovar/')
        self.assertContains(c.get('/renovar/'),'Ingreso provisional')
        new=secrets.token_urlsafe(18)
        data=dict(new_password1=new,new_password2=new)
        self.assertEqual(c.post('/renovar/',data).status_code,200)
        r.refresh_from_db()
        self.assertTrue(r.temporal)
        self.assertEqual(c.post('/renovar/',dict(data,edad='on',acepto='on')).status_code,302)
        r.refresh_from_db()
        self.assertFalse(r.temporal)
        self.assertEqual(r.franja,'adulto')
        self.assertEqual(r.condiciones,'MC-2026-v1')
        self.assertIsNone(r.correo)
        self.assertIsNone(r.verificado)
        self.assertEqual(c.get('/control/curso/').status_code,403)
        self.assertContains(c.get('/?m=I'),'arquitectura.txt')

    def test_reanudar(self):
        self.assertContains(self.client.get('/?m=I'),'arquitectura.txt')
        book=Cuaderno.objects.get()
        path='/progreso/I/'
        data=dict(rev=0,op='draft',reason='Privacidad',trace='cat arquitectura.txt',choice=book.orden['2'].index(ITEMS[2]['key']))
        self.assertEqual(self.client.post(path,dict(data,op='send',trace='ls')).status_code,400)
        self.assertEqual(self.client.post(path,data).status_code,200)
        resumed=self.client.get('/?m=I')
        self.assertContains(resumed,'Privacidad')
        self.assertContains(resumed,'type="radio"',count=3)
        self.assertContains(resumed,'value="'+str(data['choice'])+'" checked')
        self.assertEqual(self.client.post(path,dict(data,op='send',rev=1,reason='')).status_code,400)
        self.assertFalse(Intento.objects.exists())
        data.update(rev=1,op='send')
        self.assertEqual(self.client.post(path,data).status_code,200)
        self.assertEqual(self.client.post(path,data).status_code,409)
        self.assertEqual(Intento.objects.count(),1)


    def test_privacidad(self):
        from .models import Material
        from .materiales import validar
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):validar(b'%PDF-1.4')
        d=Material.objects.create(titulo='Privado',estado='publicado',publico='docente',pdf=b'pdf',tamano=3)
        path=f'/material/{d.pk}/'
        self.assertNotContains(self.client.get('/'),'Privado')
        self.assertEqual(self.client.get(path).status_code,404)
        d.publico='alumno'
        d.save()
        self.assertEqual(self.client.get(path).status_code,200)
        d.estado='archivo'
        d.save()
        self.assertEqual(self.client.get(path).status_code,404)


    def teacher(self):
        from .models import Factor
        from django.test import Client
        user=User.objects.create_superuser('instructor20')
        f=Factor.objects.create(usuario=user,secreto=b'test')
        staff=Client()
        staff.force_login(user)
        session=staff.session
        session['factor']=str(f.version)
        session.save()
        return staff

    def test_reemplazo(self):
        from .models import Material
        from django.core.files.uploadedfile import SimpleUploadedFile
        from io import BytesIO
        from pypdf import PdfWriter
        pdf=PdfWriter()
        pdf.add_blank_page(width=300,height=300)
        out=BytesIO()
        pdf.write(out)
        self.client.get('/?m=II')
        book=Cuaderno.objects.get()
        staff=self.teacher()
        data=dict(titulo='Agenda',categoria='Guía',descripcion='Agenda del evento',orden=0,publico='alumno',estado='publicado',_save='Guardar')
        for action in ('add','1/change'):
            if action!='add':action=str(Material.objects.get().pk)+'/change'
            data['archivo']=SimpleUploadedFile('prueba.pdf',out.getvalue())
            r=staff.post('/rectoria/aula/material/'+action+'/',data)
            self.assertEqual(r.status_code,302)
        self.assertEqual(Material.objects.get(estado='publicado').version,2)
        self.assertEqual(Material.objects.get(estado='archivo').version,1)
        self.assertEqual(Cuaderno.objects.get().orden,book.orden)


    def test_control(self):
        path='/control/curso/'
        self.assertEqual(self.client.get(path).status_code,403)
        staff=self.teacher()
        self.client.get('/?m=II')
        self.assertContains(staff.get(path+'?fragment=1&m=II'),'Prueba')
        self.assertEqual(staff.post(path,dict(module='II',state='pausado')).status_code,302)
        self.assertEqual(self.client.post('/progreso/II/',dict(op='draft',rev=0)).status_code,423)


    def test_welcome_retired(self):
        self.assertNotContains(self.client.get('/'),'/?m=ET')
        self.assertRedirects(self.client.get('/?m=ET'),'/')
        self.assertEqual(self.client.post('/progreso/ET/',dict(op='draft',rev=0)).status_code,404)

    def test_completo(self):
        from .programa import EXAM,FIELDS
        staff=self.teacher()
        from .models import Avance
        from .programa import VERSION
        legacy=Avance.objects.create(alumno=self.u,laboratorio=Modulo.objects.get(codigo='ET').laboratorio,version=VERSION,paso=1)
        Cuaderno.objects.create(avance=legacy,orden={'1':[0,1,2]})
        self.assertContains(self.client.get('/'),'0/13')
        for code in CAMPUS_ORDER:
            steps=UNITS[code][2]
            for n in steps:
                page=self.client.get('/?m='+code)
                b=page.context['book']
                url='/progreso/'+code+'/'
                data=dict(op='send',rev=b.revision)
                if n<13:
                    from .terminal import FILES
                    data.update(trace='cat '+FILES[n][0] if n>1 else '',choice=b.orden[str(n)].index(ITEMS[n]['key']),reason='Justificación de ensayo')
                    self.assertNotContains(page,ITEMS[n]['explicacion'])
                else:
                    self.assertEqual(self.client.post(url,data).status_code,400)
                    if n==13:data.update({k:'Ejemplo '+k for k in FIELDS})
                    else:
                        self.assertContains(page,'type="radio"',count=24)
                        data.update({k:b.orden[k].index(key) for k,_,_,key in EXAM})
                self.assertEqual(self.client.post(url,data).status_code,200)
                if n>=13:self.assertEqual(self.client.post(url,data).status_code,409)
        self.assertContains(self.client.get('/?evaluacion'),'6/6')
        self.assertContains(self.client.get('/'),'13/13')
        path=f'/control/curso/{self.u.inscripcion.pk}/'
        self.assertContains(staff.get(path),'Ejemplo Hallazgo')
        self.assertEqual(staff.post(path,dict(review='Buen análisis')).status_code,302)
        self.assertContains(self.client.get('/?m=D'),'Buen análisis')
        download=staff.post('/rectoria/aula/inscripcion/',dict(action='exportar',_selected_action=self.u.inscripcion.pk,index=0))
        self.assertContains(download,'puntos_sobre_6')
        self.assertContains(download,',13,Revisado,6,')

    @override_settings(ADMISSION_LIMIT=40)
    def test_limite_rectoria(self):
        Evento.objects.update(cupo=1,abierto=True)
        self.client.logout()
        data=dict(franja='adulto',nombre='Ejemplo Uno',correo='otro@example.invalid',pais='NI',experiencia='Inicial',acepto='on',edad='on')
        self.assertContains(self.client.post('/?alta',data),'límite de inscripciones')
        self.assertEqual(Inscripcion.objects.count(),1)

from django.test import TransactionTestCase,Client,skipUnlessDBFeature
from django.db import connections
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

@override_settings(MC20=True)
class Concurrencia(TransactionTestCase):
    @skipUnlessDBFeature('has_select_for_update')
    def test_aislamiento(self):
        Evento.objects.update_or_create(pk=1,defaults=dict(fase='activo',abierto=False))
        instalar()
        Modulo.objects.update(estado='activo')
        jobs=[]
        for i in range(5):
            u=User.objects.create_user('s'+str(i))
            Inscripcion.objects.create(usuario=u,correo=u.username+'@example.invalid')
            c=Client()
            c.force_login(u)
            b=c.get('/?m=II').context['book']
            payload=dict(op='send',rev=0,trace='cat casos.log',choice=b.orden['4'].index(ITEMS[4]['key']),reason=u.username)
            for _ in range(2):
                clone=Client()
                clone.cookies=c.cookies.copy()
                jobs.append((clone,payload))
        gate=Barrier(len(jobs))
        def submit(job):
            c,data=job
            try:
                gate.wait(timeout=12)
                return c.post('/progreso/II/',data).status_code
            finally:connections.close_all()
        with ThreadPoolExecutor(max_workers=len(jobs)) as pool:
            self.assertCountEqual(list(pool.map(submit,jobs)),[200,409]*5)
        self.assertEqual(Intento.objects.count(),5)
        for x in Intento.objects.select_related('avance__alumno'):
            self.assertEqual(x.razon,x.avance.alumno.username)
            self.assertEqual(x.avance.paso,1)
