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
