# Evaluación de Infraestructura y Staging — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Estado**: **No provisionado / No desplegado** (el entorno local no posee credenciales de Vercel, Neon ni Render; no se contrató ningún servicio de pago ni se compartieron bases con Festival de la Bachata, AADS Core ni otros proyectos).

## 1. Evaluación primaria: Vercel + Neon PostgreSQL (servicios disponibles, USD 0/mes)

### Compatibilidad real de Django con Vercel Python Functions
Se preparó el repositorio para despliegue WSGI compatible (`vercel.json` apuntando a `portal/wsgi.py` y alias `app = application` en `portal/wsgi.py`, estáticos servidos por `WhiteNoiseMiddleware` tras `collectstatic`).

**Adaptaciones arquitectónicas exactas requeridas por el modelo serverless de Vercel**:
1. **Procesamiento de correo (`AADS_EMAIL_DISPATCH_MODE=sync`)**: En Vercel no existen hilos persistentes ni procesos en segundo plano que sobrevivan a la invocación HTTP. El patrón Transactional Outbox implementado (`CorreoSaliente`) persiste el trabajo en PostgreSQL en la misma transacción y, en modo `sync`, ejecuta el primer intento inmediato antes de responder. Si SMTP falla transitoriamente, el trabajo queda persistido en Neon para reintento vía Cron (`python manage.py procesar_correos` o endpoint cron protegido).
2. **Conexiones PostgreSQL (`PG_CONN_MAX_AGE=0`)**: En invocaciones serverless efímeras con Neon Pooler (PgBouncer), usar `PG_CONN_MAX_AGE=0` junto con `DISABLE_SERVER_SIDE_CURSORS=True` y `prepare_threshold=None` (ya activos en `LIVE`) evita agotar conexiones en Neon.
3. **Memoria y Argon2id**: Cada invocación serverless procesa 1 solicitud a la vez (~160 MB pico con Argon2id), evitando el apilamiento de **479.8 MB RSS** observado con 4 hilos concurrentes en un único proceso persistente.
4. **Riesgos a validar obligatoriamente en staging Vercel + Neon**:
   - Arranques en frío (*cold starts*) de Python + Django + despertar de Neon tras inactividad.
   - Tiempo máximo de ejecución por función (10 s en plan Hobby de Vercel: si `SMTP` + `Argon2id` + *cold start* coinciden, el riesgo de timeout es real; `EMAIL_TIMEOUT=8` debe vigilarse).
   - Extracción de IP cliente: configurar explícitamente `AADS_TRUSTED_PROXIES` y `AADS_TRUSTED_PROXY_HOPS` solo tras verificar la cabecera real entregada por el borde de Vercel.

## 2. Alternativa evaluada sin contratar: Render Web Service + Neon (~USD 7/mes)
- **Ventajas**: Proceso persistente sin *cold starts*, permite ejecutar `AADS_EMAIL_DISPATCH_MODE=outbox` con `manage.py procesar_correos --bucle`, y `PG_CONN_MAX_AGE=60`.
- **Restricción crítica demostrada en Fase 1.3**: El plan Starter de USD 7/mes ofrece **0.5 vCPU y 512 MB RAM**. Como el soak test midió **479.8 MB RSS pico** con `waitress --threads=4` debido a los 100 MiB transitorios de Argon2id por hilo, en una instancia de 512 MB **debe limitarse a `--threads=2`** (nunca 4 hilos ni Gunicorn 4w) y revalidar latencias reales antes de abrir cupos.

## 3. Variables de entorno obligatorias para Staging Restringido (base dedicada, datos sintéticos)
```env
AADS_ENV=production
AADS_HOST=<host-staging-sin-protocolo>
AADS_SECRET=<secreto-aleatorio-exclusivo-min-50-chars>
MFA_KEY=<clave-fernet-exclusiva-staging>
PGDATABASE=<bd-dedicada-staging-aads-events>
PGHOST=<host-neon-dedicado>
PGPORT=5432
PGUSER=<usuario-neon-staging>
PGPASSWORD=<password-neon-staging>
PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt
PG_CONN_MAX_AGE=0                  # 0 en Vercel serverless; 60 en hosting persistente
AADS_EMAIL_DISPATCH_MODE=sync      # sync en Vercel; outbox en hosting persistente con worker
AADS_TRUSTED_PROXIES=<cidrs-proxy> # Vacío por defecto; configurar solo CIDRs del proxy real
AADS_TRUSTED_PROXY_HOPS=1
AADS_TRUST_PROXY_SSL=1             # Solo si el proxy termina TLS y sobrescribe X-Forwarded-Proto
SMTP_HOST=<host-smtp-autorizado>
SMTP_USER=<usuario-smtp>
SMTP_PASSWORD=<password-smtp>
SMTP_FROM=<remitente-autorizado>
```

## 4. Checklist de certificación en staging real (pendiente de ejecución)
- HTTPS activo, cookies `Secure`, CSRF, estáticos WhiteNoise y restricción de acceso (Basic Auth / Vercel Deployment Protection).
- Migración controlada (`python manage.py migrate --noinput`) y enrolamiento MFA por consola privada (`python manage.py factor <operador>`).
- Prueba de `scripts/cert_pg_restore.py` (`pg_dump -Fc -f` / `pg_restore --no-owner --exit-on-error`) sobre una base Neon aislada.
- Ensayo de rollback (detener escrituras, fijar despliegue anterior, restaurar dump en nueva base).
- Entrega SMTP real a buzón autorizado y prueba de carga real contra staging.
