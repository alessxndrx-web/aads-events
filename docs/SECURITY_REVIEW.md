# Verificación del 16 de diciembre de 2026

Aplicación 4e53d7f7e030cdb7f3c71df8b1d7c673300cc070. PostgreSQL pasó las 54 pruebas. SQLite pasó 48 y omitió seis exclusivas de PostgreSQL. La prueba de red compartida es secuencial. Las seis de tests_concurrencia.py usan hilos y conexiones independientes para altas, confirmación, límite, reenvío, progreso y segundo factor.

- Fuera de Vercel, solo aceptar el proxy inmediato si pertenece a un CIDR configurado. Para N saltos, validar la cadena y los intermediarios de confianza. Una cadena inválida o corta conserva la dirección inmediata. Se descarta X-Forwarded-Proto múltiple o de origen sin autorización antes de SecurityMiddleware. Configurar el borde para sobrescribir el esquema y restringir acceso directo.
- En Vercel comprobar la dirección individual del borde y el esquema en Preview. Nunca definir VERCEL manualmente en un origen directo. La Preview privada observada sigue en 520fb954, READY con redirección anónima 302. Este cambio requiere un nuevo ensayo privado.
- Alta y trabajo se confirman juntos. Cada reclamo consume intento incluso ante caída. El reemplazo invalida el enlace anterior, aunque un transporte ya iniciado podría entregar el mensaje viejo. SMTP aplazado. Aceptación por transporte no prueba recepción. Antes de habilitar altas comprobar recepción, caducidad, reenvío y recuperación con el buzón autorizado. Mantener protegido GET /interno/cron/ cada minuto y no registrar claves ni mensajes.
- Pendientes enrolamiento del titular, recuperación privada y validación externa. Mantener cerrada la admisión.

## Antecedentes

---

# Revisión Defensiva y Concurrencia — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Pruebas ejecutadas**: **30/30 OK en PostgreSQL 15.20** (incluye 6 pruebas de concurrencia paralela real en `aula/tests_concurrencia.py` con conexiones independientes) y **24/24 OK en SQLite** (6 exclusivas de PostgreSQL omitidas).

## 1. Controles de seguridad endurecidos en Fase 1.3
- **Confianza estricta en proxies (`aula/middleware.py`, `portal/settings.py`)**:
  - `AADS_TRUSTED_PROXIES` es vacío por defecto: **nunca se confía automáticamente en `X-Forwarded-For` por el solo hecho de que `LIVE=True`**.
  - Solo se lee `X-Forwarded-For` si `REMOTE_ADDR` pertenece a un CIDR listado en `TRUSTED_PROXY_NETS`.
  - Se valida cada dirección con `ipaddress.ip_address`: ante cabeceras malformadas o inválidas se descarta la cabecera y se usa `REMOTE_ADDR`.
  - Se respeta `TRUSTED_PROXY_HOPS` (de derecha a izquierda), neutralizando IPs inyectadas a la izquierda por el cliente.
  - `SECURE_PROXY_SSL_HEADER` (`X-Forwarded-Proto`) solo se activa en `LIVE` cuando existe un proxy confiable configurado (`TRUSTED_PROXY_NETS` o `AADS_TRUST_PROXY_SSL=1`).
- **Concurrencia paralela real certificada en PostgreSQL (`aula/tests_concurrencia.py`)**:
  - 8 registros paralelos del mismo correo → exactamente 1 alta, 0 duplicados, 0 usuarios huérfanos.
  - 10 registros paralelos de correos distintos → 10 altas limpias, `User == Inscripcion`.
  - 12 confirmaciones paralelas en IP compartida → 12/12 `302` (0 HTTP 429); 8 hilos sobre el mismo token → exactamente 1 `302`.
  - 20 hilos paralelos contra `limite()` con cupo 5 → exactamente 5 `True` y 15 `False`.
  - 3 reenvíos paralelos al mismo correo → exactamente 1 `CorreoSaliente` `Pendiente` (alineado a `Inscripcion.nonce`) y 2 `Obsoleto`.
  - 8 guardados simultáneos del mismo paso de laboratorio → exactamente 1 `302` y 7 `409`, `Avance.paso == 1`, `Intento == 1`.
  - 6 envíos paralelos del mismo código TOTP y 6 del mismo código de reserva MFA → exactamente 1 `302` en cada caso.

## 2. Bloqueos remanentes
- **P0 — SMTP real**: Validación de transporte, SPF/DKIM/DMARC y recepción en buzón autorizado.
- **P0 — Staging HTTPS y cabeceras reales de proxy**: Confirmar CIDR y saltos reales del proxy de Vercel/Render antes de activar `AADS_TRUSTED_PROXIES`.
- **P0 — Privacidad y menores**: Aprobación institucional de política definitiva, consentimiento y retención (`RETENTION_DAYS=90`).
