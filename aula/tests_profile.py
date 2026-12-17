from django.test import SimpleTestCase, TestCase, override_settings
from django.core.exceptions import ImproperlyConfigured
from portal.profile import validate


class Profile(SimpleTestCase):
    def test_boundaries(self):
        env=dict(AADS_ENV='production',VERCEL='1',VERCEL_ENV='production',AADS_MAIL='closed',
                 AADS_HOST='events.example.org',AADS_PRODUCTION_AUTH='release@events.example.org',
                 PGHOST='ep-example-pooler.us-east-1.aws.neon.tech', PGUSER='aads_runtime',PGDATABASE='aads_events_prod')
        for i,k in enumerate(('AADS_SECRET','MFA_KEY','AADS_WORKER_SECRET','CRON_SECRET','AADS_DB_SEAL','PGPASSWORD')):
            env[k]=str(i)*64
        self.assertEqual(validate(env),'production')
        host='academia-ejemplo.vercel.app'
        prod=dict(env,AADS_HOST=host,AADS_PRODUCTION_AUTH='release@'+host,
                  AADS_VERCEL_PRODUCTION_HOST=host,VERCEL_PROJECT_PRODUCTION_URL=host)
        self.assertEqual(validate(prod),'production')
        for h in ('*.vercel.app','aads-staging.vercel.app','x-git-dev.vercel.app','a.b.vercel.app'):
            with self.assertRaises(ImproperlyConfigured):
                validate(dict(prod,AADS_HOST=h,AADS_PRODUCTION_AUTH='release@'+h,
                              AADS_VERCEL_PRODUCTION_HOST=h,VERCEL_PROJECT_PRODUCTION_URL=h))
        for k in ['AADS_VERCEL_PRODUCTION_HOST','VERCEL_PROJECT_PRODUCTION_URL','VERCEL_ENV']:
            with self.assertRaises(ImproperlyConfigured):
                validate(dict(prod,**{k:'otro.vercel.app'}))
        self.assertEqual(validate({}),'development')
        self.assertEqual(validate(dict(AADS_ENV='staging',VERCEL='1',VERCEL_ENV='preview')),'staging')
        for change in [dict(VERCEL_ENV='preview'),dict(AADS_HOST='*'),dict(AADS_MAIL='smtp'),
                       dict(AADS_TEST_MAILBOX='a@example.invalid'),dict(AADS_ENV='staging'),
                       dict(CRON_SECRET=env['AADS_SECRET']),dict(PGUSER='neondb_owner'),
                       dict(AADS_PRODUCTION_AUTH=''),dict(PGDATABASE='neondb'),dict(PGHOST='localhost')]:
            with self.subTest(fields=list(change)),self.assertRaises(ImproperlyConfigured):
                validate({**env,**change})


@override_settings(ALLOWED_HOSTS=['testserver'],MAIL_CLOSED=True,PRODUCTION=True)
class Closed(TestCase):
    def test_private(self):
        self.assertEqual(self.client.get('/').status_code,200)
        for path in ['/?alta','/reenviar/','/recuperar/','/verificar/']:
            self.assertEqual(self.client.post(path).status_code,503)
        for path in ['/control/','/guia/','/estado/','/rectoria/']:
            self.assertEqual(self.client.get(path).status_code,302)
