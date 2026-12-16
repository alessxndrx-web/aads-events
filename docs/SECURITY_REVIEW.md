# Revisión Defensiva — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Commit base auditado**: `6a23f1f` + correcciones P0 de Fase 1.2.

## 1. Controles verificados (SQLite y PostgreSQL 15.20)
- **Registro y verificación de correo**: Estados `Pendiente`/`Confirmada`/`Suspendida`/`Cancelada`; tokens firmados de un solo uso con expiración de 30 minutos entregados en fragmento `#`; reenvío limitado a 3 intentos cada 15 minutos con invalidación del nonce previo; restricción provisional a mayores de 18 años (`franja='adulto'`).
- **MFA administrativo**: TOTP RFC 6238 (`PyOTP`), semilla cifrada con Fernet (`MFA_KEY` obligatoria en `LIVE`), 8 códigos de recuperación almacenados como HMAC-SHA256 comparados en tiempo constante, prevención de reutilización de TOTP (`ultimo`) y códigos de reserva, invalidación inmediata de sesiones al rotar o revocar (`version`), protección de `/rectoria/*` y `/control/`, y auditoría en `django_admin_log`.
- **Rate limiting compartido y granular**: Implementado con `INSERT ... ON CONFLICT ... DO UPDATE ... RETURNING` atómico en PostgreSQL/SQLite; granularidad por operación y clave (`alta`, `login`, `verificar` por token, `clave` por `uidb64`, `rectoria_login` separado de `rectoria_admin`); extracción segura de IP detrás de proxy (`TRUST_PROXY` + `TRUSTED_PROXY_HOPS`); polling `/estado/` limitado en memoria sin escrituras a BD.
- **Protección de contraseñas y sesiones**: `Argon2PasswordHasher` intacto (sin reducción criptográfica), hash fuera de la transacción de registro, `IntegrityError` manejado sin fugar existencia de cuentas, sesiones en servidor de 4 horas, `cycle_key()` al aprobar MFA, cookies `Secure` en producción, CSRF y CSP restrictiva.

## 2. Bloqueos remanentes
- **P0 — SMTP real**: Verificar entrega, TLS 587 y registros SPF/DKIM/DMARC con un buzón autorizado en staging.
- **P0 — Staging HTTPS y proxy**: Confirmar en infraestructura real que el proxy sobrescribe `X-Forwarded-Proto` y `X-Forwarded-For` según `TRUSTED_PROXY_HOPS`.
- **P0 — Privacidad y menores**: Aprobar política institucional definitiva de privacidad, conservación (`RETENTION_DAYS=90`) y consentimiento de menores.
- **P1 — Privilegios mínimos**: Revisar trazas de correo/recuperación en logs de staging y separar operadores de rectoría con privilegios mínimos.
