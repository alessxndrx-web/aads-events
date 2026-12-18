from django.test import Client, TestCase, override_settings
from django.conf import settings


@override_settings(ALLOWED_HOSTS=['testserver'])
class Origin(TestCase):
    def test_secure_form(self):
        c = Client(enforce_csrf_checks=True)
        r = c.get('/?alta', secure=True)
        self.assertEqual(r['Referrer-Policy'], 'same-origin')
        token = c.cookies[settings.CSRF_COOKIE_NAME].value
        for origin, value, status in [('null', token, 403), ('https://other.invalid', token, 403),
                ('https://testserver', 'bad', 403), ('https://testserver', token, 200)]:
            r = c.post('/?alta', {'csrfmiddlewaretoken':value}, secure=True, HTTP_ORIGIN=origin)
            self.assertEqual(r.status_code, status)
            if status == 403:
                self.assertContains(r, 'Volver al formulario', status_code=403)
