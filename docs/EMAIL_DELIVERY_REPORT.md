# Informe de Verificación y Entrega de Correo — AADS Events (Fase 1.2)

- **Fecha**: 15/12/2026
- **Implementación auditada**: `aula/seguridad.py` (`enviar`, `_despachar_correo`, `reenviar`, `verificar`), `aula/static/confirmar.js`, `aula/templates/verificar.html`, `portal/settings.py`.

## 1. Controles verificados en entorno automatizado (SQLite y PostgreSQL)

| Escenario | Estado | Evidencia |
|---|---|---|
| Generación de token firmado con expiración de 30 min (`max_age=1800`) | ✅ Verificado | `test_registro`, `test_caducidad` |
| Entrega de token por fragmento `#` (no se filtra en logs HTTP `GET /verificar/`) | ✅ Verificado | `aula/seguridad.py`, `aula/static/confirmar.js` |
| Confirmación efectiva (`Pendiente` → `Confirmada`, `verificado=now()`, rotación de `nonce`) | ✅ Verificado | `test_registro`, `test_verificacion_simultanea_sin_429_red_compartida` |
| Prevención de reutilización del enlace (400 en segundo envío) | ✅ Verificado | `test_registro` |
| Expiración tras 30 minutos (400) | ✅ Verificado | `test_caducidad` |
| Reenvío con invalidación del enlace previo y límite 3 / 15 min | ✅ Verificado | `test_reenvio` |
| Verificación simultánea de 15+ usuarios desde red compartida sin HTTP 429 | ✅ Verificado | `test_verificacion_simultanea_sin_429_red_compartida` |
| Manejo de fallo de transporte (`envio='Error de envío'`) | ✅ Verificado | `test_fallo` |
| Despacho no bloqueante (`ASYNC_EMAIL=True` en `LIVE`) | ✅ Verificado | `test_envio_correo_asincrono_no_bloqueante` |
| Recuperación de contraseña (`PasswordResetView`, 30 min) | ✅ Verificado | `test_recuperacion` |

## 2. Pruebas pendientes (fuera del alcance del entorno aislado)
No se ejecutó envío contra un servidor SMTP real ni se validó recepción en un buzón externo autorizado porque el entorno no dispone de credenciales SMTP ni autorización de dominio/DNS.

Pendiente obligatorio en staging antes de abrir inscripciones públicas:
1. Configurar `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` y `SMTP_FROM` (STARTTLS puerto 587, `EMAIL_TIMEOUT=8`) de un proveedor autorizado.
2. Verificar recepción real en buzones de prueba autorizados (Gmail/Outlook), revisando entregabilidad (SPF/DKIM/DMARC del dominio remitente, sin caer en Spam).
3. Abrir el enlace real en navegador móvil y de escritorio, confirmar cambio de estado a `Confirmada`, probar reenvío, expiración y recuperación de acceso.
4. Simular credenciales/host SMTP inválidos para confirmar registro `Error de envío` sin degradar la respuesta HTTP de `POST /?alta`.

## 3. Veredicto
- **Correo real (SMTP)**: **NO-GO para producción** (lógica y manejo de fallos **GO** en local; certificación SMTP con buzón real **pendiente en staging**).
