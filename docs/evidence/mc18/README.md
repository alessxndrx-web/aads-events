# AADS · Verificación del candidato de interfaz

Comparativas en JPG con recortes equivalentes del HTML 2.1, e837b2a y el nuevo frontend. La referencia usa los perfiles de demostración del propio HTML. Las vistas Django locales usan registros sintéticos. Las tres imágenes de CSRF proceden de Chrome sobre Preview protegida antes y después de corregir la política.

## Hallazgo reproducido

El 17 de diciembre, Chrome recibió no-referrer, cookie __Host-aads-csrf Secure Lax y formulario con token en la Preview anterior. El POST llegó con Origin null y sin Referer. Django registró Origin checking failed en Vercel. Al sustituir la política solo en el navegador respondió 302. La revisión A establece same-origin para que el formulario HTTPS conserve su origen y no filtre referencias entre dominios. No amplía la confianza a otros hosts. La política de caché sigue en private, no-store. En Preview A, 302 en sesiones independientes, tras navegación y recarga. Al borrar cookies devuelve 403 con recuperación.

## Reproducción local

Desde la raíz instalar requirements-test.txt y preparar AADS_SECRET temporal sin variables de despliegue ni PostgreSQL. Ejecutar python manage.py collectstatic --noinput y python scripts/visual_mc.py chrome ../capturas. Sustituir chrome por msedge o firefox para los otros motores. Para las pruebas de servidor ejecutar python manage.py test con base PostgreSQL desechable.

- PostgreSQL local 61/61. Incluye registro, activación, recuperación, concurrencia, permisos, 15 decisiones, evaluación, asistencia y constancia.
- Chrome en Windows, anchos CSS 320, 360, 390, 414, 768, 1024, 1280, 1440 y 1920. Edge en 390 y 1440. Ambos completaron navegación, teclado y Escape, apertura del catálogo, prueba de porcentaje, alta pendiente, login, borrador, guardado tras recarga, rectoría con TOTP y pausa/reanudación. Servidor local Waitress con SQLite efímero. La primera prueba con wsgiref rechazó recursos concurrentes de administración. Tras cambiar el servidor de ensayo no se reprodujo.
- Se corrigió la tabla móvil de inscripciones y se comprobaron geometría, foco, etiquetas, árbol accesible del menú, tema oscuro, movimiento reducido y zoom CSS al 200 %. El zoom CSS no equivale a una comprobación manual de todas las opciones de ampliación del navegador. Las respuestas 400, 403, 404, 429, 500 y 503 se forzaron solo dentro del proceso de pruebas para comprobar su representación.
- Quedan pendientes Firefox por espera de arranque agotada, Android físico, lectores de pantalla y auditoría completa de contraste. Chrome y Edge notificaron la restricción de unload del administrador. No se relajaron permisos. No se certifica WCAG ni capacidad de Vercel.
- Inscripciones reales, correo automático, publicación, reuniones y matrícula oficial pendientes de autorización. La creación del rector definitivo sigue reservada al titular. La ejecución prolongada 02 terminó sin informe, último registro a 1920,24 s, 3828 solicitudes, 60 decisiones y cero errores. No se conoce la causa ni se suman corridas.

## Reversión

Conservar el despliegue anterior privado y e837b2a. Si solo falla la presentación, conservar la revisión A con la corrección CSRF y revertir las posteriores en orden inverso. Sin cambios de esquema ni promociones.
