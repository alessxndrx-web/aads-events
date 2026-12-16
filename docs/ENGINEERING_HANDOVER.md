# Entrega de Ingeniería — AADS Events (Fase 1.2)

- **Repositorio**: `alessxndrx-web/aads-events`
- **Rama**: `feat/events-1.1`
- **Commit base auditado**: `6a23f1f25ec92787928c873ef9ce96e8d50617ff`
- **Fecha de auditoría y continuación**: 15/12/2026
- **Entorno de verificación**: Linux x86_64, 2 vCPU, 7.8 GiB RAM, Python 3.11.2, Django 5.2.20, PostgreSQL 15.20 (UTF8).

## 1. Funcionalidades heredadas de `6a23f1f` (conservadas y auditadas)
Se conservaron sin reconstruir:
- CI en `.github/workflows/ci.yml` (SQLite, PostgreSQL, migraciones, estáticos, `ruff`, `pip-audit`).
- Verificación de correo con tokens firmados de un solo uso y expiración de 30 minutos (`aula/seguridad.py`, `aula/static/confirmar.js`, `aula/templates/verificar.html`).
- Reenvío de correo con límite de 3 intentos cada 15 minutos (`POST /reenviar/`).
- MFA TOTP administrativo con secretos cifrados mediante Fernet, 8 códigos de recuperación en HMAC-SHA256, prevención de reutilización y comando interactivo `manage.py factor`.
- Separación del hash Argon2id respecto a la transacción de registro y manejo limpio de `IntegrityError`.
- Estados de inscripción (`Pendiente`, `Confirmada`, `Suspendida`, `Cancelada`) y restricción provisional de menores (`franja='adulto'`).
- Optimización de caché de `/guia/`, polling adaptativo en `aula/static/reloj.js` y congelación funcional (LAB-001, LAB-003, LAB-005).

## 2. Defectos P0 demostrados y corregidos

1. **Bloqueo HTTP 429 en verificación simultánea de correos (`aula/middleware.py`)**:
   - *Defecto reproducido*: En `6a23f1f`, `POST /verificar/` no envía `username`/`correo`/`email`, por lo que todos los participantes anónimos compartían la clave genérica `('verificar', '-')` con límite 10/min. Al verificar 15 usuarios distintos desde 15 IPs distintas, los primeros 10 recibieron `302` y los 5 restantes recibieron `429`.
   - *Corrección*: Granularidad por operación y clave específica: `POST /verificar/` usa `('tok', token)` (6/min por token) y cuota por IP de 300/min; `POST /clave/<uidb64>/...` usa `uidb64`; `POST /rectoria/login/` se separa de `rectoria_admin` (8/min vs 120/min para staff).
2. **Contención y race condition en `limite()` (`aula/seguridad.py`)**:
   - *Defecto*: `Limite.objects.select_for_update().get_or_create()` generaba transacciones de múltiples sentencias (`BEGIN`, `SELECT FOR UPDATE`, `SAVEPOINT`, `INSERT`, `RELEASE SAVEPOINT`, `UPDATE`, `COMMIT`) con riesgo de `IntegrityError` concurrente en primera inserción.
   - *Corrección*: Reemplazado por un `INSERT ... ON CONFLICT (clave) DO UPDATE ... RETURNING cuenta` atómico en una sola sentencia compatible con PostgreSQL y SQLite.
3. **Amplificación de escrituras en PostgreSQL durante polling (`aula/middleware.py`, `aula/seguridad.py`)**:
   - *Defecto*: Cada `GET /estado/` ejecutaba 12 sentencias SQL incluyendo escritura transaccional en `aula_limite`.
   - *Corrección*: `GET /estado/` usa limitación en memoria (`limite_memoria`, 30 req/min por usuario) con 0 escrituras a BD (bajó de 12 sentencias con bloqueo a 5 `SELECT` de solo lectura).
4. **IP cliente detrás de proxy inverso (`aula/middleware.py`, `portal/settings.py`)**:
   - *Corrección*: Extracción controlada desde `X-Forwarded-For` cuando `TRUST_PROXY=True` (activo en `LIVE` o con `AADS_TRUST_PROXY=1`), respetando `TRUSTED_PROXY_HOPS` (default 1).
5. **Consultas duplicadas y N+1 en vistas autenticadas (`aula/views.py`, `aula/middleware.py`)**:
   - *Corrección*: `Inscripcion` se almacena en `request._inscripcion` en el middleware; `inicio()` reutiliza `evento` y `labs_publicados` al construir `estado(...)` y consulta `Avance` en una sola consulta en lugar de N+1. `GET /` autenticado bajó de 13 a 8 consultas SQL; `POST /verificar/` de 15 a 3; `POST /?alta` de 23 a 11.
6. **Conexiones PostgreSQL sin persistencia (`portal/settings.py`)**:
   - *Corrección*: Activado `CONN_MAX_AGE=60` (configurable vía `PG_CONN_MAX_AGE`) y `CONN_HEALTH_CHECKS=True`.
7. **Envío síncrono de correo en inscripción (`aula/seguridad.py`, `portal/settings.py`)**:
   - *Corrección*: Despacho no bloqueante mediante `ThreadPoolExecutor(max_workers=4)` cuando `ASYNC_EMAIL=True` (default en `LIVE`, desactivado en `locmem`/pruebas para determinismo), manteniendo trazabilidad en `Inscripcion.envio` (`En proceso` → `Aceptado por transporte` / `Error de envío`) y cerrando conexiones en el hilo trabajador.
8. **Sobresuscripción de hilos en Waitress (`Procfile`)**:
   - *Corrección*: Ajustado de `--threads=8` a `--threads=4` tras medir una reducción de 62% en `alta_p95` a 10 usuarios concurrentes en 2 vCPU y un consumo estable de ~62 MB RSS.

## 3. Archivos modificados
- `aula/seguridad.py`
- `aula/middleware.py`
- `aula/views.py`
- `portal/settings.py`
- `Procfile`
- `aula/tests.py` (6 nuevas pruebas automatizadas; total 23/23 en SQLite y PostgreSQL)
- Informes en `docs/`

## 4. Bloqueos remanentes fuera del alcance local
- Push directo a GitHub (entorno sin credenciales de escritura).
- Certificación SMTP real con buzón autorizado en red externa.
- Provisión y prueba en entorno de staging HTTPS + Neon PostgreSQL.
- Verificación de edición/licencia real de Google Meet para sesión de 3 horas.
- Aprobación institucional de política de privacidad, tratamiento de menores y texto de certificado.
