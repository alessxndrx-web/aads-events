# Validación de MFA Administrativo — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Implementación auditada**: `aula/seguridad.py`, `aula/middleware.py`, `aula/management/commands/factor.py`, `aula/templates/factor.html`, `portal/settings.py`.
- **Criptografía utilizada**: `PyOTP` (TOTP RFC 6238, SHA1, 6 dígitos, 30 s) + `cryptography.fernet.Fernet` para cifrado en reposo de la semilla + `django.utils.crypto.salted_hmac` (SHA-256) para códigos de recuperación. No se introdujo criptografía propia.

## 1. Matriz de verificación ejecutada (SQLite y PostgreSQL 15.20)

| Control verificado | Evidencia / Prueba | Resultado |
|---|---|---|
| Enrolamiento (`configurar(u)` y `manage.py factor`) | Requiere `is_active` e `is_staff`, consola interactiva (`isatty()`) en CLI, almacena semilla cifrada Fernet y 8 códigos de recuperación en HMAC-SHA256 | ✅ Verificado |
| Validación TOTP (incluyendo espacios `123 456`) | `test_factor`, `test_mfa_rotacion_auditoria_y_rutas` | ✅ Verificado |
| Prevención de reutilización TOTP | `f.ultimo` registra el último slot consumido; reenvío del mismo código en el mismo intervalo devuelve `200` con error y rechaza acceso | ✅ Verificado |
| Códigos de recuperación y consumo único | Comparación en tiempo constante (`secrets.compare_digest`), elimina código consumido (`8 → 7`) y rechaza reintento | ✅ Verificado |
| Rotación de semilla (`configurar(u)`) | Genera nuevo `Factor.version` UUID, invalidando inmediatamente cualquier sesión MFA previa (`/rectoria/` y `/control/` redirigen a `/factor/`) | ✅ Verificado |
| Revocación (`configurar(u, revocar=True)`) | Elimina el registro `Factor`; acceso inmediato a `/rectoria/` y `/control/` bloqueado y redirigido a `/factor/` | ✅ Verificado |
| Acceso administrativo sin segundo factor | Usuario staff sin `Factor` o sin verificación MFA en sesión es redirigido a `/factor/` en todas las rutas `/rectoria/*` (excepto `/rectoria/logout/`) y `/control/` | ✅ Verificado |
| Protección de rutas alternativas y no-staff | Usuario participante autenticado recibe `403` en `/factor/`, `/rectoria/` y `/control/`; usuario staff bloqueado en portal de participantes (`403`) | ✅ Verificado |
| Expiración / rotación de sesión | `request.session.cycle_key()` al aprobar MFA; `SESSION_COOKIE_AGE=14400` (4 h) | ✅ Verificado |
| Integridad de auditoría (`django_admin_log`) | Verificadas entradas `LogEntry` con `object_repr='MFA'` para `Enrolamiento o rotación`, `TOTP válido`, `Reserva consumida`, `Segundo factor rechazado` y `Revocación` | ✅ Verificado |
| Persistencia de secreto tras `pg_dump` / `pg_restore` | Descifrado Fernet y verificación `pyotp.TOTP` exitosos tras restauración UTF-8 en PostgreSQL | ✅ Verificado |

## 2. Veredicto
- **MFA administrativo**: **GO** (en código y pruebas locales).
- **Requisito operativo previo a producción**: Provisionar `MFA_KEY` exclusiva (clave Fernet válida de 32 bytes base64-url) en variables de entorno de staging/producción y enrolar a cada operador de rectoría por consola privada (`python manage.py factor <usuario>`), custodiando los 8 códigos de recuperación fuera de línea.
