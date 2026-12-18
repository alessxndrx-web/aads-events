from django.test import TestCase,override_settings
from django.template.loader import render_to_string
from .programa import ITEMS,UNITS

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

    def test_reanudar(self):
        self.assertContains(self.client.get('/?m=I'),'E-01')
        book=Cuaderno.objects.get()
        path='/progreso/I/'
        data=dict(rev=0,op='draft',reason='Privacidad',choice=book.orden['2'].index(ITEMS[2]['key']))
        self.assertEqual(self.client.post(path,data).status_code,200)
        self.assertContains(self.client.get('/?m=I'),'Privacidad')
        self.assertFalse(Intento.objects.exists())
        data.update(rev=1,op='send')
        self.assertEqual(self.client.post(path,data).status_code,200)
        self.assertEqual(self.client.post(path,data).status_code,409)
        self.assertEqual(Intento.objects.count(),1)
