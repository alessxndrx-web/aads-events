# Solo consola del propietario durante el aprovisionamiento.
import os
import sys

if (os.getenv('VERCEL') or os.getenv('PGUSER')!='aads_owner' or
        os.getenv('AADS_ENV')!='production' or not sys.stdin.isatty() or
        os.path.basename(sys.argv[0])!='manage.py' or
        sys.argv[1:2] not in (['migrate'],['createsuperuser'],['factor'],['changepassword'])):
    raise RuntimeError('Solo mantenimiento presencial autorizado')
from .settings import *  # noqa: F403
