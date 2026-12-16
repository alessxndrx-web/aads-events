# Preparación para Producción — AADS Events (Fase 1.2)

**Veredicto global: NO-GO para lanzamiento público. GO CONDICIONAL para despliegue en staging restringido con datos sintéticos.**
Rama `feat/events-1.1` (base auditada `6a23f1f`, con correcciones P0 de Fase 1.2 aplicadas y verificadas localmente). Servicios contratados: USD 0.

| Área | Veredicto | Evidencia y condición |
|---|---|---|
| CI y pruebas automatizadas | **GO** | 23/23 pruebas en SQLite y 23/23 en PostgreSQL 15.20, `manage.py check`, `makemigrations --check`, `collectstatic`, `compileall`, `ruff` y `pip-audit` locales. Pendiente reflejar push en GitHub Actions. |
| Rate limiting y concurrencia | **GO** | Corregido bloqueo HTTP 429 en `/verificar/` (15/15 OK en red compartida), UPSERT atómico en `Limite`, polling `/estado/` sin escrituras BD, granularidad en `/rectoria/login/` vs admin y soporte `X-Forwarded-For`. |
| MFA administrativo | **GO** | Enrolamiento, TOTP, códigos de recuperación en tiempo constante, rotación, revocación, bloqueo de rutas alternativas y auditoría `LogEntry` verificados. |
| PostgreSQL y UTF-8 | **GO** | `pg_dump -Fc -f` y `pg_restore --no-owner --exit-on-error` certificados en bases UTF-8 aisladas: 13 tablas exactas, tildes/Unicode, UUIDs, 22 migraciones y descifrado Fernet + TOTP verificado. |
| Rendimiento y capacidad | **GO CONDICIONAL** | `waitress --threads=4` + `CONN_MAX_AGE=60` + consultas optimizadas + correo no bloqueante: 50 usuarios autenticados simultáneos en clase cumplen todos los SLO (`nav_lab` p95 454 ms, `guardar` p95 427 ms, 0 errores, 62 MB RSS). Ráfaga simultánea de 50 registros/logins Argon2id satura 2 vCPU (p95 ~4.9 s): exige preinscripción anticipada y repetir carga en staging real. |
| Correo real (SMTP) | **NO-GO** | Flujo, expiración, reenvío, no-reutilización y manejo de fallos probados en local. Falta certificación SMTP real con buzón autorizado. |
| Staging e infraestructura | **NO-GO** | Arquitectura evaluada (Render Starter + Neon ≈ USD 7/mes). Sin provisión ni pruebas HTTPS/proxy/restore en entorno real. |
| Google Meet (3 horas) | **NO-GO** | Sin verificación de edición real de cuenta Google (las cuentas personales gratuitas cortan llamadas grupales a los 60 minutos). |
| Privacidad y cumplimiento | **NO-GO** | Restricción provisional de menores activa en código (`franja='adulto'`), pero falta aprobación institucional de política de privacidad, retención y texto de certificado. |
| Lanzamiento público | **NO-GO** | Cerrar SMTP real, staging HTTPS, verificación de Google Meet y aprobación institucional antes de abrir inscripciones reales. |

## Decisiones pendientes de Alessandro
1. **Infraestructura y presupuesto**: Autorizar despliegue en staging (p. ej. Render Starter USD 7/mes + Neon Free USD 0/mes) y proveedor SMTP autorizado.
2. **Google Meet**: Confirmar si se dispone de cuenta Google Workspace (soporta reuniones grupales > 60 min) antes de anunciar cupos para la sesión de 3 horas.
3. **Operación y seguridad**: Designar operadores de rectoría para enrolamiento MFA por consola privada y custodia de códigos de recuperación.
4. **Privacidad y certificación**: Aprobar texto definitivo de condiciones `MC-2026-v1`, tratamiento de menores, retención de datos y criterio/texto de emisión de certificados.
5. **Control de versiones**: Aplicar el parche/commit candidato en `feat/events-1.1` para disparar CI en PR #1 sin `force push` ni fusión a `main`.
