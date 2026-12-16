"""Certificación automatizada y reproducible de respaldo/restauración PostgreSQL UTF-8.

Incluye: nombres Unicode/tildes, UUIDs, relaciones, inscripciones, avances, intentos,
resultados, certificados, MFA (descifrado Fernet + TOTP) y trabajos pendientes de CorreoSaliente.
"""
import json,hashlib,secrets
import os
import subprocess
import sys
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portal.settings')

import django
django.setup()
from django.conf import settings
if (settings.LIVE or os.getenv('AADS_EPHEMERAL_BENCH')!='yes' or
        os.getenv('PGHOST')!='127.0.0.1' or not os.getenv('PGDATABASE','').startswith('aads_qa_')):
    raise RuntimeError('Se requiere PostgreSQL local de ensayo aads_qa_*')

import pyotp
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.db import connection
from django.utils.timezone import now
from aula.models import (
    Avance, Certificado, CorreoSaliente, Evento, Factor, Incidencia,
    Inscripcion, Intento, Laboratorio, Limite, Resultado, Solicitud,
)
from aula.seguridad import configurar, limite, llave


def _table_counts():
    return {
        'User': User.objects.count(),
        'Evento': Evento.objects.count(),
        'Laboratorio': Laboratorio.objects.count(),
        'Inscripcion': Inscripcion.objects.count(),
        'Avance': Avance.objects.count(),
        'Intento': Intento.objects.count(),
        'Resultado': Resultado.objects.count(),
        'Certificado': Certificado.objects.count(),
        'Incidencia': Incidencia.objects.count(),
        'Solicitud': Solicitud.objects.count(),
        'Factor': Factor.objects.count(),
        'Limite': Limite.objects.count(),
        'CorreoSaliente': CorreoSaliente.objects.count(),
        'LogEntry': LogEntry.objects.count(),
    }


def populate(snapshot_path):
    admin = User.objects.create_superuser('rector_cert', 'rector@example.invalid', secrets.token_urlsafe(32))
    seed, _ = configurar(admin)

    samples = [
        ('Sofía Núñez-Pérez', 'sofia@example.invalid', 'Nicaragua', 'Inicial', 'Confirmada', True),
        ('José Ángel Muñoz', 'jose@example.invalid', 'España', 'Intermedia', 'Confirmada', True),
        ('Andrés Güell · Ωmega', 'andres@example.invalid', 'Perú', 'Avanzada', 'Pendiente', False),
        ('María José O’Connor', 'maria@example.invalid', 'México', 'Intermedia', 'Suspendida', False),
        ('Lucía Peña (日本語/Ümlaut)', 'lucia@example.invalid', 'Argentina', 'Inicial', 'Cancelada', False),
    ]
    labs = list(Laboratorio.objects.order_by('codigo'))
    created = []
    for idx, (nombre, correo, pais, exp, estado, asist) in enumerate(samples):
        u = User.objects.create_user(correo, correo, None)
        ins = Inscripcion.objects.create(
            usuario=u, nombre=nombre, correo=correo, pais=pais,
            experiencia=exp, estado=estado, franja='adulto', asistencia=asist,
            envio='Aceptado por transporte' if estado == 'Confirmada' else 'En cola',
        )
        created.append((u, ins))

    u0, ins0 = created[0]
    u1, ins1 = created[1]
    _, ins_pend = created[2]
    for lab in labs:
        av = Avance.objects.create(alumno=u0, laboratorio=lab, version=2, paso=2, intentos=3)
        Intento.objects.create(
            avance=av, paso=0, opcion=1, evidencia=1,
            razon='Verificación con tildes: correlación crítica en bitácora (áéíóúñ)',
            acierto=True,
        )
    Resultado.objects.create(alumno=u0, puntos=3)
    Certificado.objects.create(registro=ins0, nombre=ins0.nombre, revocado=False)
    Certificado.objects.create(registro=ins1, nombre=ins1.nombre, revocado=True)
    Incidencia.objects.create(detalle='Latencia observada en enlace de prueba — verificación UTF-8', cerrada=False)
    Solicitud.objects.create(registro=ins0, tipo='Acceso', resuelta=False)
    CorreoSaliente.objects.create(
        idempotencia=ins_pend.nonce,
        inscripcion=ins_pend,
        nonce=ins_pend.nonce,
        destinatario=ins_pend.correo,
        asunto='Confirmá tu inscripción AADS',
        cuerpo='Enlace de confirmación para Andrés Güell · Ωmega',
        estado='Pendiente',
        siguiente_intento=now(),
        expira_en=now() + timedelta(minutes=30),
    )
    limite(('cert_test', 'clave_unicode_ñ'), 10, 60)

    snapshot = {
        'counts': _table_counts(),
        'inscripciones': [
            {**r, 'codigo': str(r['codigo']), 'nonce': str(r['nonce'])}
            for r in Inscripcion.objects.order_by('correo').values('correo', 'nombre', 'pais', 'estado', 'codigo', 'nonce')
        ],
        'certificados': [
            {**r, 'verificacion': str(r['verificacion'])}
            for r in Certificado.objects.order_by('nombre').values('nombre', 'verificacion', 'revocado')
        ],
        'outbox': [
            {**r, 'idempotencia': str(r['idempotencia']), 'nonce': str(r['nonce'])}
            for r in CorreoSaliente.objects.order_by('pk').values('idempotencia', 'nonce', 'destinatario', 'cuerpo', 'estado')
        ],
        'intentos_razones': list(Intento.objects.order_by('pk').values_list('razon', flat=True)),
        'factor_version': str(Factor.objects.get(usuario=admin).version),
        'factor_digest': hashlib.sha256(seed.encode()).hexdigest(),
    }
    with connection.cursor() as cur:
        cur.execute('SHOW server_encoding;')
        snapshot['encoding'] = cur.fetchone()[0]
        cur.execute('SELECT count(*) FROM django_migrations;')
        snapshot['migrations'] = cur.fetchone()[0]

    Path(snapshot_path).write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding='utf-8')
    print('POPULATE_OK', json.dumps(snapshot['counts']))


def verify(snapshot_path, report_json_path=None):
    src = json.loads(Path(snapshot_path).read_text(encoding='utf-8'))
    counts = _table_counts()
    assert counts == src['counts'], f'Count mismatch: {counts} vs {src["counts"]}'

    dst_ins = [
        {**r, 'codigo': str(r['codigo']), 'nonce': str(r['nonce'])}
        for r in Inscripcion.objects.order_by('correo').values('correo', 'nombre', 'pais', 'estado', 'codigo', 'nonce')
    ]
    assert dst_ins == src['inscripciones'], 'Inscripciones/UTF-8/UUID mismatch'

    dst_cert = [
        {**r, 'verificacion': str(r['verificacion'])}
        for r in Certificado.objects.order_by('nombre').values('nombre', 'verificacion', 'revocado')
    ]
    assert dst_cert == src['certificados'], 'Certificados mismatch'

    dst_outbox = [
        {**r, 'idempotencia': str(r['idempotencia']), 'nonce': str(r['nonce'])}
        for r in CorreoSaliente.objects.order_by('pk').values('idempotencia', 'nonce', 'destinatario', 'cuerpo', 'estado')
    ]
    assert dst_outbox == src['outbox'], 'CorreoSaliente outbox mismatch'

    dst_razones = list(Intento.objects.order_by('pk').values_list('razon', flat=True))
    assert dst_razones == src['intentos_razones'], 'Intentos UTF-8 mismatch'

    f_obj = Factor.objects.select_related('usuario').get(usuario__username='rector_cert')
    assert str(f_obj.version) == src['factor_version']
    decrypted_seed = llave().decrypt(bytes(f_obj.secreto)).decode()
    assert hashlib.sha256(decrypted_seed.encode()).hexdigest() == src['factor_digest'], 'MFA Fernet seed mismatch'
    assert pyotp.TOTP(decrypted_seed).verify(pyotp.TOTP(decrypted_seed).now()), 'TOTP verification failed'

    with connection.cursor() as cur:
        cur.execute('SHOW server_encoding;')
        enc = cur.fetchone()[0]
        cur.execute('SELECT count(*) FROM django_migrations;')
        migs = cur.fetchone()[0]
    assert enc == 'UTF8' and migs == src['migrations']

    result = {
        'status': 'OK',
        'encoding': enc,
        'migrations': migs,
        'mfa_fernet_totp_verified': True,
        'outbox_pending_verified': len(dst_outbox),
        'table_counts': counts,
    }
    if report_json_path:
        Path(report_json_path).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print('VERIFY_OK', json.dumps(result))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'populate':
        populate(sys.argv[2])
    elif cmd == 'verify':
        verify(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        raise SystemExit('Uso: cert_pg_restore.py [populate|verify] <snapshot.json> [report.json]')
