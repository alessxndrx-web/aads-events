import time
from django.core.management.base import BaseCommand
from aula.seguridad import limpiar_limites,procesar_outbox

class Command(BaseCommand):
    help='Procesa trabajos pendientes del outbox de correo saliente en PostgreSQL.'

    def add_arguments(self,parser):
        parser.add_argument('--limite',type=int,default=50,help='Máximo de correos por lote.')
        parser.add_argument('--bucle',action='store_true',help='Ejecuta continuamente para hosting persistente.')
        parser.add_argument('--intervalo',type=float,default=5.0,help='Segundos entre ciclos en modo --bucle.')

    def handle(self,limite,bucle,intervalo,**kwargs):
        while True:
            res=procesar_outbox(limite_lote=limite)
            limpiar_limites()
            self.stdout.write(f"Outbox procesado: {res}")
            if not bucle:
                break
            time.sleep(max(1.0,intervalo))
