# AADS Masterclass Edition 1.0 · Matriz de decisión del 16 de diciembre de 2026

**Producción bloqueada. Entorno privado apto para revisión funcional.** Todas las filas marcadas RC corresponden al commit 520fb954e6b8f3efaa032149e36327f7d2d2427b, PR #13. La rama de evidencia #25 conserva pruebas posteriores sin adelantar ese candidato ni fusionar en main. Fechas y horarios de la clase en America/Managua.

[Preview privada](https://aads-events-staging-kq2blfsuh-alessandros-projects-ec113cf8.vercel.app/) · dpl_B2ewcXt1fHrTnFjSvoF21p2vsVwP · iad1 · PostgreSQL 18.7, AWS US East 1.

| Requisito | Commit | Resultado y evidencia | Condición pendiente |
|---|---|---|---|
| Identidad | RC | 65 de 65 entradas coinciden con [manifestación de Vercel](evidence/mc31-vercel.json). El panel tras MFA mostró SHA, árbol y huella esperados. | Repetir en cada nuevo despliegue. |
| CI | RC | [49905782916](https://github.com/alessxndrx-web/aads-events/actions/runs/49905782916) y [49905067561](https://github.com/alessxndrx-web/aads-events/actions/runs/49905067561) aprobadas. PostgreSQL 16.16, 49 de 49. SQLite, 43 aprobadas y 6 omitidas. pip-audit sin hallazgos conocidos. PostgreSQL 19 local, 49 aprobadas. | Revisiones humanas y autorización. |
| Inscripción | RC | Alta sintética en Preview, confirmación 302 y reutilización 400. Se leyó el enlace de la cola de QA. | No acredita recepción. Antes de abrir, comprobar alta externa completa. |
| Correo | RC | Aplazado expresamente por dirección. Sin envíos externos en esta fase. Previo Gmail asistido excluido de la certificación. | Transporte autorizado y recepción, caducidad y recuperación reales. |
| Cola | RC | POST sin Bearer y GET cron sin Bearer devuelven 403. Cron con secreto válido devuelve 503 por transporte desactivado. Pruebas de reintento de recuperación, reclamo abandonado y expiración con transporte simulado. | Falta disparo periódico efectivo y confirmar la cola tras interrupción. Un pendiente ficticio heredado en el corte. |
| Autenticación | RC | Alta, contraseña, login, campus y cierre verificados por HTTPS. Después de salir, estado redirige. | Acceso externo sin SSO de Vercel aislado de Preview. |
| MFA | RC | Enrolamiento de un administrador sintético mediante configurar. /control/ redirigió a /factor/. TOTP de hace 150 s rechazado, TOTP vigente aceptado. Reserva aceptada una vez y rechazada al repetir. Versión de factor rotada, sesión previamente válida volvió a exigir factor. Logout y desactivación del usuario verificados. | Se comprobó cookie con 3 599 s restantes, no la espera de una hora. Enrolar titular y suplente por consola privada. |
| Seguridad | RC | SSO anónimo 302. CSRF ausente en verificación 403. Cookies __Host- seguras con ruta raíz. HSTS, CSP y nosniff presentes. Estudiante recibió 403 en rectoría y control. Acceso temporal de automatización revocado. | Validar límites, origen de IP y proxies entre instancias. La prueba funcional no mide aislamiento bajo carga. |
| PostgreSQL | RC | 25 migraciones, aula 0001 a 0007. Conexión directa de enrolamiento con TLS verify-full. Preview usa certifi y verify-full. | Falta comprobar por separado el tramo interno del pool gestionado. La consulta pg_stat_ssl desde el conector no acreditó TLS de extremo a extremo. No existe base de producción preparada. |
| Restauración | Anterior a RC | Clonación y escritura aislada de Neon documentadas en RC_MASTERCLASS.md. | Sin restauración nueva con este SHA y sus claves. No heredar certificación del ensayo anterior. |
| Capacidad | RC | Un alumno y un administrador en sesiones independientes. [Métricas de funciones](evidence/mc31-observability.json). | Sin aforo certificado. Vercel exige Enterprise y autorización previa para carga. No se ejecutaron escalones de concurrencia en el proveedor. |
| Ensayo sostenido | RC | [30 minutos locales](evidence/mc31-local-30min.json), 15 estudiantes y un instructor. | No se ejecutaron 60 ni 180 minutos. La carga local no califica a Vercel. |
| Laboratorios | RC | 4 decisiones SOC, 5 de riesgo y 6 de IA. Comparación, filtros, fuentes, pausa, 409 al guardar durante la pausa, reapertura y persistencia. Borrador recuperado tras recargar por navegador. | Android físico y revisión docente final del contenido. El texto libre requiere juicio docente. |
| Evaluación | RC | 15 avances, tres laboratorios completos y nota 3/3 verificados en base y CSV del caso ficticio. | Acordar recuperación por interrupción. |
| Rectoría | RC | Alta bloqueada y reabierta, aviso publicado y retirado, pausa, evaluación, asistencia, exportación, lectura, cierre y reapertura. Enlace ausente impidió abrir sala. | Verificar enlace oficial y suplente. La última conexión no acredita presencia. |
| Meet | RC | Tres sustituciones ficticias de URL y avisos en cliente Django aislado. Sin conexiones a Meet. [Dos modalidades](MC31_OPERACION.md). | Cuenta personal, tres salas aún sin crear. Probar invitados, admisión, pantalla, audio y moderación. |
| Privacidad | RC | Registro de menores restringido. [Borrador MC-2026-v1](MC31_PRIVACIDAD.md). | Responsable y canal institucional, conservación, revisión y aprobación de dirección. |
| Certificados | RC | Emisión sintética sobre asistencia confirmada verificada en Neon. | No distribuir. Aprobar texto, proceso de revocación y emisión posterior. |
| Navegadores | RC | Chrome y Edge en Windows con ventana móvil. [Firefox Linux](https://github.com/alessxndrx-web/aads-events/actions/runs/49905943394) ejecutó ensayo.py sobre el SHA y árbol fijados. | Firefox local excedió 45 s. Teléfono y red móvil reales pendientes. |
| Contingencia | RC | [Cuaderno](CLASE_SIN_CONEXION.html) en Chrome sin red a 360 px oscuro y 1366 px claro. Las 15 pistas y navegación funcionaron sin peticiones externas. [Guía del instructor](INSTRUCTOR_RUNBOOK.md) revisada. | Ensayar con equipo físico, suplente e invitaciones externas. |

## Interpretación de las mediciones

Vercel Observability entre las 21:07 y 21:12 UTC del 16 de diciembre agrupó 146 invocaciones en el mismo despliegue. Tiempo de respuesta de función p50 54 ms, p95 311 ms y p99 398 ms. CPU activa 4 510 ms, pico 324 MB y duración 0,00607744 GB-h. La serie incluye rechazos intencionales, entre ellos el 503 del transporte desactivado. El recorrido conjunto de 92 solicitudes verificó los estados esperados y midió del lado del cliente 165, 421 y 724 ms respectivamente. No sumar los dos recuentos. No se obtuvo clasificación fiable de arranques en frío ni máximo de conexiones en Vercel.

Waitress local y PostgreSQL efímero durante 1 803,7 s reales. 8 101 operaciones instrumentadas, cero errores registrados, 225 guardados, 15 notas persistidas, 3 recuperaciones de sesión, 1 455 consultas de estado y 589 de control. Login p95 1 394,7 ms, guardado 88,5 ms, consulta de estado 55,2 ms. Pico de 6 conexiones, 2 activas, 485,8 MB, 39,89 segundos de CPU. Usuarios preparados localmente. Las pausas del ensayo sostenido usan ORM y las sesiones se ejercitaron en un servidor local. Esta cifra no incluye alta simultánea, SMTP, red móvil ni una videollamada.

Los diez avisos anteriores de unload coinciden con RelatedObjectLookups.js, línea 215 de Django, que intenta cerrar ventanas secundarias relacionadas al abandonar la página. No se modificó la política del navegador. Comprobar manualmente ventanas secundarias antes de habilitar operaciones con relaciones. Las acciones de registro, exportación y emisión ensayadas funcionaron.

## Decisión y vías de recuperación

Seguir [publicación y reversión](MC31_PUBLICACION.md). La variable MFA_KEY de Preview se rotó con cero factores y cero miembros de personal antes de enrolar al administrador temporal. La cuenta de ensayo quedó inactiva y sin privilegios. Se mantuvieron datos sintéticos, sin borrar registros. El candidato se dejó en fase activa de ensayo con altas privadas, sin sala ni evaluación abiertas. Nunca promover la base de staging.

La preparación académica puede continuar mediante [operación y contingencia](MC31_OPERACION.md). No se concede autorización para abrir el servicio, crear reuniones, ampliar el plan ni publicar datos.
