# Certificación de Respaldo y Restauración PostgreSQL y UTF-8 — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Procedimiento reproducible en repositorio**: `scripts/cert_pg_restore.py`
- **Resultado JSON guardado**: `benchmarks/pg_restore_fase1_3.json`
- **Motor**: PostgreSQL 15.20 (`UTF8`, `C.UTF-8`), bases aisladas `aads_cert_src` → `aads_cert_dst`. Ningún respaldo se guarda en Git (`*.dump` en `.gitignore`).

## 1. Comandos nativos verificados (sin redirecciones de shell)
```bash
pg_dump -h 127.0.0.1 -p 5432 -U postgres -d aads_cert_src -Fc -Z 6 -f aads_cert.dump
pg_restore -h 127.0.0.1 -p 5432 -U postgres -d aads_cert_dst --no-owner --exit-on-error aads_cert.dump
python manage.py migrate --check
python scripts/cert_pg_restore.py verify snap.json benchmarks/pg_restore_fase1_3.json
```

## 2. Integridad verificada (14 tablas + 23 migraciones)
- **Conteos exactos origen = destino**: `User (6)`, `Evento (1)`, `Laboratorio (3)`, `Inscripcion (5)`, `Avance (3)`, `Intento (3)`, `Resultado (1)`, `Certificado (2)`, `Incidencia (1)`, `Solicitud (1)`, `Factor (1)`, `Limite (1)`, **`CorreoSaliente (1)`** y `LogEntry (1)`.
- **UTF-8 / Unicode intacto**: `Sofía Núñez-Pérez`, `José Ángel Muñoz`, `Andrés Güell · Ωmega`, `María José O’Connor`, `Lucía Peña (日本語/Ümlaut)`, justificaciones con `áéíóúñ` y cuerpo de correo pendiente en `CorreoSaliente`.
- **UUIDs y relaciones**: coincidencia exacta en `Inscripcion.codigo`, `Inscripcion.nonce`, `Certificado.verificacion`, `Factor.version` y `CorreoSaliente.idempotencia`.
- **MFA binario**: descifrado Fernet de `Factor.secreto` y validación `pyotp.TOTP` exitosos tras la restauración.
- **Pendiente**: repetir el mismo procedimiento contra una base aislada en Neon PostgreSQL cuando se autorice staging.
