# Revisión defensiva · dddbc18

## Controles comprobados

Las pruebas en SQLite y PostgreSQL 19 usan únicamente identidades sintéticas. Incluyen CSRF, duplicados, edad declarada, permisos, aislamiento de avance, revocación, recuperación por correo en memoria, enlace de Meet rechazado fuera del formato admitido, evaluación de un envío y exportación autorizada. Corrección en 936da37 de la redirección de /control/ a denegación 403 para participantes. No se efectuaron pruebas en servicios externos.

Sesiones Django en servidor, expiración de cuatro horas, cierre por POST y recuperación por enlace de 30 minutos. Una suspensión desde rectoría elimina sesiones del alumno y el middleware verifica el estado. El servidor evalúa según el paso almacenado y realiza actualización condicional dentro de una transacción. Los textos se renderizan escapados con plantillas. ORM de Django, sin SQL generado con entradas del participante. No se habilitó CORS. CSP restringida al origen. El código de verificación devuelve estado y número sin nombre. Cualquier persona con el código puede consultar el estado.

Inspección del inventario de archivos rastreados y búsqueda de patrones de credenciales antes de exportar. No se incluyeron .env, bases, registros ni Core. Es una revisión acotada. No se completó auditoría de avisos de dependencias. El chequeo Django de despliegue con variables sintéticas produjo W005 y W021. No extender HSTS a subdominios ni precargar hasta validar propiedad y HTTPS de todos los destinos.

## Bloqueos

- P0. Antes de usar datos reales verificar titularidad del correo, entrega de SMTP, MFA para personal, cabeceras del proxy y límites por cliente. El límite por IP vive por proceso y puede agrupar usuarios detrás del mismo proxy. Definir política para redes compartidas. La exportación solo se autoriza a superusuarios y debe custodiarse.
- P0. Aprobar aviso, atención a menores, conservación de intentos y consentimiento. La declaración de 13 años no equivale a autorización del tutor. Actualmente Confirmada significa alta en base, no validación del buzón.
- P0. Validar restauración PostgreSQL, acceso restringido de staging y revisión de dependencias antes de abrir.
- P1. Revisar trazas de correo y endpoints de recuperación para excluir datos personales. Distribuir funciones de rectoría con privilegios mínimos. Validar que la plantilla de participación y la elegibilidad sean las autorizadas.
