## Dictamen Astra · 15 dic 2026 · NO-GO para publicación

Base de código disponible para ensayo privado aislado. La búsqueda por AADS no devolvió proyectos dedicados en Neon o Vercel. No se crearon recursos ni se conectó Festival o Core. No hay URL de staging certificada. Confirmar proyecto, aislamiento, protección de preview, variables por entorno, migraciones y estáticos WhiteNoise. Verificar host y proxies de confianza frente a la red real. No habilitar cabeceras de proxy sin saneamiento en origen. Validar TLS PostgreSQL y secreto MFA independiente.

El vercel.json heredado solo dirige tráfico al WSGI. No acredita que exista un consumidor. En host persistente ejecutar python manage.py procesar_correos --bucle supervisado. En funciones usar un ejecutor programado autenticado y privado para lotes, con exclusión y alertas de retraso. No depender de hilos tras responder. El modo sync intenta la primera entrega, los reintentos también necesitan consumidor. Verificar SMTP, buzón autorizado, SPF/DKIM, recuperación y expiración de enlaces antes de aceptar inscripciones.

Condiciones pendientes: privacidad, tratamiento de menores (mantener restringido), modelo de certificado, copia de seguridad y restauración del proveedor, segundo administrador con MFA, Meet confirmado para tres horas, aforo, carga sostenida, prueba integral y autorización expresa de Alessandro. No activar publicación automática al integrar. Ver ASTRA_FRONTEND_HANDOVER.md. Los informes posteriores a este encabezado son antecedentes del proveedor.

---

# Verificación de Ingeniería, QA Adversarial y Veredictos — AADS Events (Fase 1.4)

- **Fecha**: 15/12/2026
- **Rama**: `feat/events-1.1` (base remota confirmada `6a23f1f`, candidato Fase 1.2 `3ddabd5`, candidato Fase 1.3 `ef55e17`, candidato final Fase 1.4 en parche entregable).
- **Naturaleza de esta verificación**: Auditoría técnica y QA adversarial ejecutada en entorno aislado local (PostgreSQL 15.20 + SQLite + Python 3.11.2). **No sustituye una certificación independiente externa ni la ejecución de CI remota en GitHub Actions.**
- **Servicios contratados**: USD 0. **CI remota en GitHub Actions**: `BLOCKED` (pendiente de push del commit final a `feat/events-1.1`).

## Defectos detectados y corregidos en Fase 1.4

1. **MFA con `MFA_KEY` corrupta o rotada causaba HTTP 500 (`aula/seguridad.py:segundo`)**: Captura explícita de `cryptography.fernet.InvalidToken` con registro de auditoría `'Error de descifrado MFA'` y respaldo operativo vía códigos de recuperación.
2. **Crecimiento sin límite de la tabla `aula_limite` en PostgreSQL (`aula/seguridad.py`, `procesar_correos.py`)**: Añadida purga segura `limpiar_limites()` (conservando ventanas activas de 60 s y 900 s) integrada al comando `procesar_correos`.
3. **Mutante `M4_allow_obsolete_outbox` sobreviviente en Mutation Testing**: Añadida prueba de regresión directa en `aula/tests_adversarial.py` validando la guarda de obsolescencia por `nonce` en `procesar_outbox()` (tasa final de mutantes eliminados: **10/10 = 100%**).
4. **Riesgo de OOM en contenedores de 512 MB con `waitress --threads=4` (`Procfile`)**: Medición real de RSS bajo ráfaga concurrente de 12 registros Argon2id demostró pico de **482.3 MB** (5.8% de margen) con `--threads=4` frente a **376.0 MB** (26.6% de margen) con `--threads=3`. `Procfile` ajustado a `--threads=3`.
5. **Hardening de CI (`.github/workflows/ci.yml`)**: Añadido `set -euo pipefail` explícito en pasos con `tee` para impedir falsos positivos ante fallos de pruebas.

## Riesgos residuales y rectificaciones explícitas

- **G5 (Contraseña previa a verificación de correo)**: El registro `/?alta` define la contraseña antes de confirmar el enlace de correo; un correo no verificado queda reservado en estado `Pendiente` hasta su limpieza o cancelación, y si un tercero confirma un enlace que no solicitó, el iniciador conoce la contraseña. Requiere decisión de diseño (mantener con aviso explícito o migrar a flujo de contraseña post-verificación).
- **G8 (Compatibilidad real con Vercel Serverless)**: En `EMAIL_DISPATCH_MODE=sync`, si un envío SMTP falla transitoriamente, `CorreoSaliente` persiste el reintento en PostgreSQL, pero `vercel.json` **no define `crons` ni existe endpoint protegido de drenaje** para procesar reintentos automáticamente en serverless. Requiere añadir cron protegido o worker externo antes de producción en Vercel.
- **G10 (`limite_memoria` en `/estado/`)**: El límite en memoria del polling es **por proceso**, no distribuido entre réplicas ni instancias serverless.
- **G12 (Prueba prolongada)**: La corrida ejecutada en Fase 1.3 fue de **47.64 s**, no una prueba sostenida de 30 min, 60 min ni 3 horas. Queda pendiente ejecutar un soak test prolongado en staging.
- **G17 (E2E navegador real)**: No ejecutado en este entorno (sin Playwright/navegadores ni dispositivo Android físico).

## Veredictos independientes (Fase 1.4)

| Dimensión | Veredicto | Evidencia y bloqueos reales |
|---|---|---|
| **1. Calidad del código** | **GO CONDICIONAL** | 38/38 pruebas en PostgreSQL 15.20, 32 OK + 6 PG-only omitidas en SQLite, cobertura de ramas **91%** (`models`/`factor`/`catalogo`/`urls` 100%, `views` 97%, `seguridad` 93%), **10/10 (100%)** mutantes eliminados, Hypothesis fuzzing (0 errores 500), `ruff` y `compileall` limpios. Condición: ejecutar CI remota en PR #1. |
| **2. Seguridad** | **GO CONDICIONAL** | `bandit` (0 hallazgos), `pip-audit` (0 vulnerabilidades), `InvalidToken` MFA corregido, matriz de URLs verificada programáticamente, proxy trust CIDR/IP + IPv6/XFF malformado probados. Condición: revisar riesgo residual G5, verificar CIDRs reales en staging y aprobar política de privacidad/menores. |
| **3. Integridad** | **GO** | `git fsck`, `git diff --check`, parche aplicado limpiamente con `git am --keep-cr` sobre `6a23f1f` con igualdad exacta de árbol (`HEAD^{tree}`), 6 pruebas de concurrencia real en PostgreSQL, secuencias post-`pg_restore` verificadas sin colisión de PK. |
| **4. Rendimiento** | **NO-GO** | Latencias locales saludables y RSS corregido a **376.0 MB** (`--threads=3`), pero **falta prueba prolongada real (30–180 min)**; la corrida de 47.64 s no certifica una Masterclass de 3 horas. |
| **5. Capacidad** | **GO CONDICIONAL** | Margen de memoria ≥20% acreditado en 512 MB con `--threads=3` (26.6%) o `--threads=2` (47.3%) bajo ráfaga Argon2id. Capacidad final supeditada a staging real, edición de Google Meet y capacidad operativa del instructor. |
| **6. Recuperación** | **GO CONDICIONAL** | `pg_dump -Fc` (59 ms) + `pg_restore` (486 ms) + escrituras post-restauración (0 errores de secuencia) y recuperación de outbox/Fernet probados en local. Condición: repetir backup/restore en Neon staging y resolver drenaje de outbox en Vercel (G8). |
| **7. Experiencia educativa** | **GO CONDICIONAL** | Alcance congelado respetado (`LAB-001`, `LAB-003`, `LAB-005` defensivos sintéticos verificados en `catalogo.py`; las justificaciones se validan por longitud 12–500 caracteres y requieren revisión docente vía `Intento.revisada`). Condición: pruebas E2E en navegador real y móvil Android (G17). |
| **8. Staging** | **NO-GO** | Sin despliegue en vivo ni credenciales de Vercel/Neon/SMTP; `vercel.json` requiere resolver drenaje de reintentos de outbox (G8) antes de certificar staging serverless. |
| **9. Lanzamiento público** | **NO-GO** | Bloqueado por: CI remota en PR #1, staging HTTPS + Neon, acreditación SMTP real, soak test prolongado (G12), E2E móvil/escritorio (G17), brecha de cron/outbox en Vercel (G8), confirmación de Google Meet (3 h) y aprobación institucional. |
