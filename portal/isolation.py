"""Production runtime must use a provisioned, least-privilege database."""
import hashlib
import secrets
from django.core.exceptions import ImproperlyConfigured


def verify(connection, seal):
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT current_database(),current_user, fingerprint,
                   has_table_privilege(current_user,'public.aads_release','UPDATE,INSERT,DELETE,TRUNCATE'),
                   has_schema_privilege(current_user,'public','CREATE'),
                   EXISTS (SELECT 1 FROM pg_roles WHERE rolname=current_user AND
                           (rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls)),
                   EXISTS (SELECT 1 FROM pg_auth_members WHERE member=current_user::regrole)
            FROM public.aads_release
        """)
        rows=cursor.fetchall()
    expected=hashlib.sha256(seal.encode()).hexdigest()
    if len(rows)!=1 or rows[0][:2]!=('aads_events_prod','aads_runtime') or any(rows[0][3:]) or not secrets.compare_digest(rows[0][2],expected):
        raise ImproperlyConfigured('Base no autorizada')


def check_runtime():
    from django.db import connection
    from django.contrib.auth.models import User
    from django.db.migrations.executor import MigrationExecutor
    from aula.models import Inscripcion
    import os
    verify(connection,os.environ['AADS_DB_SEAL'])
    executor=MigrationExecutor(connection)
    if executor.migration_plan(executor.loader.graph.leaf_nodes()):
        raise ImproperlyConfigured('Migraciones pendientes')
    staff=User.objects.filter(is_active=True,is_staff=True)
    if not staff.filter(is_superuser=True).exists() or staff.filter(factor__isnull=True).exists():
        raise ImproperlyConfigured('Falta personal con MFA')
    if any(Inscripcion.objects.filter(correo__iendswith=end).exists() or
           User.objects.filter(email__iendswith=end).exists() for end in ('.invalid','.test','.localhost')):
        raise ImproperlyConfigured('Datos de ensayo')
