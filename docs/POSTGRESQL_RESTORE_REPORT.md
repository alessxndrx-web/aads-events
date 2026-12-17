# Reproducción del 16 de diciembre de 2026

En clúster PostgreSQL local desechable y vacío, configurar PGHOST=127.0.0.1, PGPORT, PGUSER, PGPASSWORD, AADS_EPHEMERAL_BENCH=yes y omitir AADS_ENV. Desde la raíz ejecutar python scripts/rehearse_restore.py con pg_dump y pg_restore de la versión del servidor en PATH. El script crea dos bases nuevas aleatorias y un directorio temporal. Carga datos sintéticos y ejecuta cert_pg_restore.py con la misma clave efímera. Verifica también relaciones de avances, nota y escritura nueva. Desechar el clúster local tras revisar el resultado. CI 49951432556 pasó esta ruta. El modo --template local comprobó clonación por separado.

En las dos ramas sintéticas de Neon se verificaron UTF8, 25 migraciones, 3 avances, 2 certificados, un factor, dos trabajos pendientes y una nota por rama. Seis altas en origen y siete en destino por la escritura posterior. Son datos de la recuperación anterior. Sigue pendiente una nueva restauración administrada del candidato actual en destino vacío. No usar esas ramas para producción.

## Antecedentes

---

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
