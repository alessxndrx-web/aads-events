from django.core.management.base import BaseCommand,CommandError
from django.contrib.auth.models import User
from aula.seguridad import configurar
import sys

class Command(BaseCommand):
    def add_arguments(self,p):
        p.add_argument('usuario')
        p.add_argument('--revocar',action='store_true')
    def handle(self,usuario,revocar,**kwargs):
        if not sys.stdout.isatty():raise CommandError('Usar consola privada interactiva sin registros')
        data=configurar(User.objects.get(username=usuario),revocar)
        if data:
            seed,codes=data
            self.stdout.write('TOTP SHA1 · 6 dígitos · 30 segundos. Guardar reservas fuera de línea.\n'+seed+'\n'+'\n'.join(codes))
