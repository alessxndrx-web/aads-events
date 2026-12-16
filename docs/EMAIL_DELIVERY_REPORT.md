# Informe de Fiabilidad y Entrega de Correo — AADS Events (Fase 1.3)

- **Fecha**: 15/12/2026
- **Arquitectura implementada**: **Transactional Outbox persistente en PostgreSQL** (`aula.models.CorreoSaliente`, migración `0005_correosaliente`, `aula/seguridad.py`, comando `python manage.py procesar_correos`). Se eliminó `ThreadPoolExecutor` en memoria; no requiere Redis ni Celery.

## 1. Controles de fiabilidad verificados (SQLite y PostgreSQL 15.20)
- **Persistencia e idempotencia**: Cada solicitud crea un `CorreoSaliente` con `idempotencia = nonce` (UUID único) dentro de la misma transacción atómica que actualiza `Inscripcion`.
- **Reintentos limitados y backoff exponencial**: Hasta `EMAIL_OUTBOX_MAX_RETRIES=5` con espera exponencial `30s, 60s, 120s, 240s, 480s` (tope 600 s) y registro de `ultimo_error`.
- **Control de obsolescencia**: Reenvíos concurrentes (`POST /reenviar/`) o confirmación exitosa (`POST /verificar/`) marcan inmediatamente los trabajos previos como `Obsoleto` (verificado en prueba paralela real `test_reenvios_paralelos_dejan_un_solo_trabajo_vigente`).
- **Expiración**: Trabajos con `expira_en <= now()` (ventana de 30 min alineada al token) pasan a `Expirado` sin enviarse.
- **Recuperación tras reinicios**: Trabajos atorados en `Enviando` por > 120 s son reclamados automáticamente a `Pendiente` al siguiente ciclo de `procesar_outbox()` usando `SELECT ... FOR UPDATE SKIP LOCKED` en PostgreSQL.
- **Compatibilidad multi-hosting**: `AADS_EMAIL_DISPATCH_MODE=sync` (compatible con Vercel serverless, con persistencia de reintentos en PostgreSQL) o `outbox` (para hosting persistente con `manage.py procesar_correos --bucle`).
- **Separación de estados**: El estado `Aceptado por transporte` refleja únicamente la aceptación por el servidor SMTP, **no** la recepción efectiva en la bandeja del participante (acreditada únicamente al completar `POST /verificar/` → `Confirmada`).

## 2. Pendiente obligatorio en staging
- Certificación SMTP real (puerto 587 STARTTLS) hacia buzones autorizados, verificando entregabilidad (SPF/DKIM/DMARC), apertura del enlace real, expiración, reenvío y recuperación de contraseña.
