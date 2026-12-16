# Certificación de Staging — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Presupuesto objetivo**: USD 0–15 mensuales (sujeto a autorización de Alessandro).
- **Estado actual**: **No desplegado** (no se contrató infraestructura ni se publicaron datos reales sin autorización).

## 1. Evaluación técnica de arquitectura recomendada (USD 0–15/mes)

| Componente | Opción recomendada | Coste estimado | Justificación técnica medida |
|---|---|---:|---|
| Aplicación Django + Waitress | **Render Web Service Starter** (persistente, sin suspensión, 512 MB RAM, 0.5 vCPU) o VPS equivalente 1–2 vCPU | USD 7/mes | Con `waitress --threads=4`, la aplicación consume **~60–64 MB RSS base** (4x menos que Gunicorn 4w), dejando margen seguro dentro de 512 MB para los buffers transitorios de Argon2id (100 MiB/hash). HTTPS administrado con terminación TLS en proxy. |
| Base de datos PostgreSQL | **Neon PostgreSQL** (plan Free: 100 CU-h/mes) | USD 0/mes | Compatible con `psycopg 3`, `sslmode=verify-full`, `DISABLE_SERVER_SIDE_CURSORS=True`, `prepare_threshold=None` y `CONN_MAX_AGE=60` ya configurados en `portal/settings.py`. |
| Correo transaccional SMTP | Proveedor SMTP STARTTLS 587 (plan gratuito/básico autorizado) | USD 0/mes | `EMAIL_PORT=587`, `EMAIL_USE_TLS=True`, `EMAIL_TIMEOUT=8`, despacho no bloqueante (`ASYNC_EMAIL=True`). |
| **Total estimado** | | **USD 7/mes** | Dentro del objetivo de USD 0–15/mes. |

## 2. Lista de verificación obligatoria para habilitar staging restringido

1. **Variables de entorno** (`AADS_ENV=production` también en staging):
   - `AADS_SECRET` (≥ 50 caracteres aleatorios exclusivos de staging).
   - `AADS_HOST` (host sin protocolo).
   - `MFA_KEY` (clave Fernet válida exclusiva).
   - `PGDATABASE`, `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGSSLROOTCERT`.
   - `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.
   - `AADS_TRUST_PROXY=1`, `AADS_TRUSTED_PROXY_HOPS=1` (ajustar según la cantidad de proxies delante de Waitress).
   - `PG_CONN_MAX_AGE=60`, `AADS_ASYNC_EMAIL=1`.
2. **Despliegue manual (sin autodeploy a producción)**:
   - Ejecutar `sh build.sh` (`pip install`, `collectstatic --noinput`, `migrate --noinput`).
   - Arrancar con `Procfile`: `python -m waitress --listen=0.0.0.0:$PORT --threads=4 portal.wsgi:application`.
3. **Pruebas obligatorias sobre staging real antes de pasar a producción**:
   - HTTPS, `HSTS`, cookies `Secure`/`HttpOnly`, CSRF y redirección HTTP→HTTPS.
   - Verificación de extracción real de IP cliente vía `X-Forwarded-For` detrás del proxy de Render/Cloudflare.
   - Respaldo `pg_dump -Fc -f ...` y restauración `pg_restore --no-owner --exit-on-error` contra una base vacía en Neon.
   - Rollback ensayado: detener escrituras, fijar commit previo, restaurar respaldo en base nueva.
   - Entrega SMTP real en buzón autorizado y prueba de carga progresiva real con latencia de red hacia Neon.

## 3. Veredicto
- **Staging**: **NO-GO** (especificación lista; provisión, despliegue restringido y pruebas en vivo pendientes de autorización de infraestructura).
