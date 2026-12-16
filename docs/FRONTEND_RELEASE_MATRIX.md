# Matriz funcional · Events

La columna de evidencia identifica los archivos de la galería. El sufijo es el ancho en píxeles. Las comprobaciones visuales usan fixtures aisladas. El flujo interactivo de ensayo.py usa login real y una base temporal distinta.

| Referencia 2.1 | Ruta y plantilla | Estado y diferencia | Evidencia | PR |
|---|---|---|---|---|
| portal | / · portal | Hero y dos muestras navegables. Cuatro áreas híbridas informativas, sin matrícula | portal | #4 |
| admission, auth | /?alta y /?acceso · index | Registro adulto, alta confirmada por correo. Sin carné Core | alta, auth | #3 #5 #11 |
| identidad | /verificar/, /recuperar/ · verificar, clave | Enlace y recuperación local. Falta SMTP | verify, reset | #3 #5 |
| campus | / · campus | Estado por usuario y versión, continuidad y avisos | campus | #5 |
| learning-path, module-view | /?ruta · roadmap | Módulos desplegables por laboratorio en una ruta. Sin grafo ni expediente Core | roadmap | #6 |
| learning-player, cyberlab | /?lab=LAB-001 y LAB-003 · room | Monitor por intervalo, comparación de activos, cita estable y corrección | soc, risk | #6 #11 |
| ailab | /?lab=LAB-005 · room | Contraste de afirmaciones sintéticas. Sin notebook externo | ai | #6 #11 |
| instructor | /control/ · resumen | Superusuario con segundo factor. Último inicio de sesión no equivale a asistencia | control | #7 #10 |
| admin, admin-academic | /rectoria/ y modelos · admin/base_site | Listados y acciones de Django. No replica CRM simulado | admin, lista, sala | #7 #11 |
| admin-security | /factor/ · factor | TOTP y reserva probados. Falta segundo administrador operativo | ensayo.py | #8 #10 |
| assessments | /?evaluacion · exam | Requisitos, un envío, resultado persistido | exam | #7 #11 |
| credentials, verify-cert | /?certificado y /validar/<uuid>/ · diploma, validar | Participación, impresión y revocación. Validación por enlace sin nombre público | diploma, cert | #7 |

Pendiente de revisión manual completa: zoom, lector de pantalla, contraste por estado, toque en equipo real, impresión física, Safari, navegación íntegra de personal, sala activa con Meet real y equivalencia de las pantallas administrativas. Los cambios se contrastaron con 1.4, no con el frontend 2.1 ausente de Gemini.
