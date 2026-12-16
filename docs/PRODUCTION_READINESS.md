# Certificación Operativa y Veredictos — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Rama**: `feat/events-1.1` (base remota `6a23f1f`, candidato local Fase 1.2 `3ddabd5`, candidato final Fase 1.3 en parche entregable).
- **Servicios contratados**: USD 0. **CI remota en GitHub Actions**: pendiente de push del commit final a `feat/events-1.1` (no se declara CI remota aprobada hasta su ejecución en GitHub).

| Área | Veredicto | Evidencia verificada y condición |
|---|---|---|
| **Código** | **GO** | 30/30 pruebas en PostgreSQL 15.20, 24/24 en SQLite, `ruff`, `check`, `makemigrations --check`, `collectstatic`, `pip-audit` (0 vulnerabilidades) e instalación limpia verificada. Congelación funcional respetada (`LAB-001`, `LAB-003`, `LAB-005`). |
| **Seguridad** | **GO CONDICIONAL** | Proxy trust estricto por CIDR/IP, `X-Forwarded-Proto` protegido, concurrencia paralela real verificada, CSRF/CSP/Argon2id intactos. Condición: verificar CIDRs reales del proxy en staging y aprobar política institucional de privacidad/menores. |
| **Correo** | **NO-GO** | Transactional Outbox persistente (`CorreoSaliente`, reintentos, backoff, recuperación, expiración, obsolescencia) certificado en local. Bloqueo: falta acreditación SMTP real hacia buzón autorizado. |
| **MFA** | **GO** | Enrolamiento, TOTP, códigos de reserva en tiempo constante, consumo único paralelo, rotación, revocación, rutas alternativas, auditoría y persistencia tras `pg_restore` verificados. |
| **PostgreSQL** | **GO** | Respaldo/restauración `pg_dump -Fc -f` / `pg_restore --no-owner --exit-on-error` automatizado (`scripts/cert_pg_restore.py`), UTF-8, UUIDs, 14 tablas (incluido `CorreoSaliente`), 23 migraciones y MFA descifrado certificados en local. Repetir en Neon al activar staging. |
| **Rendimiento** | **GO CONDICIONAL** | Soak test 47.6 s (30 usuarios + 1 instructor, 1,522 req, 0 errores): `nav_lab` p95 99.8 ms, `guardar` p95 267.9 ms, `polling` p95 73.1 ms. Hallazgo crítico: pico de **479.8 MB RSS** con `waitress --threads=4` por Argon2id; ajustar hilos en contenedores de 512 MB y revalidar en staging real. |
| **Capacidad** | **GO CONDICIONAL** | Acreditada localmente (2 vCPU) hasta 30–50 participantes con preinscripción y acceso escalonado. Capacidad final = `min(staging AADS Events, Google Meet disponible, capacidad operativa del instructor)`. |
| **Staging** | **NO-GO** | Configuración lista para Vercel + Neon (`vercel.json`, `portal/wsgi.py`, `AADS_EMAIL_DISPATCH_MODE=sync`, `PG_CONN_MAX_AGE=0`) y alternativa Render, pero sin provisión ni pruebas HTTPS/SMTP/restore en vivo. |
| **Lanzamiento público** | **NO-GO** | Requiere cerrar push/CI remota en PR #1, staging HTTPS, SMTP real, confirmación de edición de Google Meet para 3 horas (domingo 20/12/2026 2:00 p. m., Nicaragua) y aprobación institucional de privacidad/certificados. |

## Bloqueos externos y decisiones pendientes de Alessandro
1. **GitHub / PR #1**: Aplicar el parche `.patch` verificado sobre `feat/events-1.1` y hacer `git push` para disparar CI en GitHub Actions (sin `force push` ni fusión a `main`).
2. **Staging y base dedicada**: Provisionar proyecto staging restringido en Vercel + base Neon PostgreSQL dedicada (separada de Festival de la Bachata y AADS Core) y ejecutar el checklist de `docs/STAGING_CERTIFICATION.md`.
3. **Correo SMTP**: Proveer credenciales SMTP autorizadas y buzón de prueba para certificar entrega real y registros SPF/DKIM/DMARC.
4. **Google Meet (3 horas)**: Confirmar edición real de cuenta Google y cargar el enlace oficial en rectoría antes del 20/12/2026 2:00 p. m.
5. **Marco institucional**: Aprobar política de privacidad `MC-2026-v1`, tratamiento de menores, retención de 90 días, operadores de rectoría y texto de participación.
