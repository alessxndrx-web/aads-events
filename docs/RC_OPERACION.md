# Cierre operativo

A. Dominio propio ya controlado y verificado. Usar AADS_HOST con el nombre exacto y AADS_PRODUCTION_AUTH con release@ seguido del mismo nombre. Omitir AADS_VERCEL_PRODUCTION_HOST. Requiere validación DNS y TLS antes de abrir.

B. Sin dominio propio usar únicamente el alias estable del proyecto productivo que Vercel identifica en VERCEL_PROJECT_PRODUCTION_URL. Requiere autorización escrita del nombre exacto, AADS_HOST idéntico, la autorización anterior y AADS_VERCEL_PRODUCTION_HOST idéntico, exclusivamente en Production. Si el proveedor informa otro dominio, detenerse. No copiar variables del proyecto de ensayo ni cambiar su protección. El mantenimiento fuera de Vercel usa portal.maintenance con el mismo alias y autorización, sin variables VERCEL ni servidor HTTP. Ningún hostname ha sido autorizado.

## Ensayo del titular

Usar la URL inmutable del PR acumulativo. Pasar la protección con la cuenta de Vercel del equipo. La sesión de Vercel no concede acceso a AADS. No reutilizar al operador de pruebas. En la comprobación del 16 de diciembre había cero miembros de personal activos.

En una consola privada del titular sobre el checkout verificado, sin grabación, cargar mediante gestor de secretos AADS_ENV=staging, AADS_HOST igual al hostname de Preview, PGHOST directo de la rama de ensayo de super-fire-37459289, PGDATABASE=neondb, PGUSER, PGPASSWORD, AADS_SECRET y MFA_KEY de esa Preview. Sin VERCEL, sin SMTP y sin variables de producción. Si falta la copia privada de MFA_KEY, detenerse. La variable sensible del panel no permite recuperar la clave. Rotarla requiere autorización, inventario de factores y nuevo despliegue. No pegar secretos en chats ni argumentos.

1. Verificar en Neon proyecto, rama, TLS y ausencia de personal activo. Ejecutar python manage.py createsuperuser y elegir un nombre personal nuevo y contraseña exclusiva. Ejecutar inmediatamente python manage.py factor NOMBRE. Ante fallo desactivar la cuenta recién creada desde mantenimiento.
2. Guardar TOTP SHA1 de seis dígitos cada 30 segundos en autenticador personal y ocho reservas fuera de línea. Cerrar la consola. Acceder a /rectoria/ y verificar /factor/. Probar una reserva y verificar que no admite repetición. Para pérdida usar una reserva y rotar con factor. Ante compromiso detener acceso, factor NOMBRE --revocar, changepassword NOMBRE y nuevo factor. Suplente únicamente con aprobación y cuenta independiente.
3. En /control/ comprobar avisos, fase activa, publicación y pausa, sala, evaluación y cierre de inscripciones. En Rectoría editar el evento y la URL privada de Meet. Verificar con estudiante de ensayo la sala actual. Usar bloques 14:00, 15:00 y 16:00 de 50 minutos el 20 de diciembre de 2026 en Nicaragua con el Gmail personal. En Inscripciones marcar asistencia, consultar resultados y emitir solo los certificados autorizados. No usar datos reales en ensayo.
4. Producción exige otro enrolamiento con portal.maintenance como propietario después del sello, siguiendo MC32_APERTURA.md. Nunca copiar personal ni factores de Preview.

## Admisión

AADS_ADMISSION_LIMIT es entero y reserva una plaza por registro histórico, incluso pendiente, suspendido o cancelado. No liberar automáticamente al suspender para evitar reactivaciones por encima del límite. Predeterminado cero en producción y 100 en desarrollo y Preview. Ajustar antes de desplegar, sin reducir por debajo del histórico. Rectoría puede cerrar en /control/ sin redesplegar. El cierre afecta nuevas solicitudes cuando confirma la transacción. Las reservas previas siguen vigentes.

Pendiente espera verificar el correo. Confirmada completó el alta. Admitida requiere confirmación y usuario activo. Asistencia la marca rectoría. Ninguna cifra mide simultaneidad. Solo tras autorización iniciar con 5, observar errores, latencias, sesiones y cola antes de ampliar a 10. Cerrar y pausar ante pérdida de progreso, 5xx o saturación. Seguir MC32_CONTINGENCIA.txt.

A. Mantener AADS_MAIL=closed hasta autorizar SMTP y validar recepción, vencimiento, reenvío, recuperación y consumidor. B. Descartar la invitación manual para esta versión. No existe entrega individual verificada alternativa y el modo cerrado bloquea la activación. No extraer enlaces de la cola ni entregar contraseñas.

## Provisión pendiente

La organización Free administrada por Vercel tenía cuatro proyectos visibles. La cuota pública de Neon no confirma disponibilidad en Marketplace. Desde Storage del equipo seleccionar Neon, proyecto nuevo aads-events-production en AWS us-east-1, solo si indica Free y coste cero sin actualización. No conectar con Preview. Abortar ante coste, plan distinto o cuotas compartidas que afecten a otros proyectos. Anotar límites de cómputo, transferencia, almacenamiento y recuperación antes de confirmar. La retención de seis horas observada pertenece solo a staging.

Crear por SQL roles LOGIN aads_owner y aads_runtime sin SUPERUSER, CREATEDB, CREATEROLE, BYPASSRLS ni pertenencia a neon_superuser, con claves distintas generadas en privado. Crear base vacía aads_events_prod UTF8 propiedad de aads_owner. Usar endpoint directo para migraciones y sello de MC32_APERTURA.md. Aplicar ops/seal.sql actualizado. Comprobar con runtime TLS verify-full, endpoint pooler, SHOW max_connections, pg_stat_activity y permisos efectivos. Probar respaldo y restauración en destino aislado antes de abrir. No hay conexión ni retención de producción medidas. La prueba automatizada usa SET LOCAL ROLE sobre las concesiones del sello en PostgreSQL local. No prueba el login físico en Neon.

## Evidencia

Base privada comprobada 3f7d7f1b09136755db6eaf9151ee6944a19da7b5 en dpl_5HMCZM7D7KiVrKc8v8JbvQfBRopG. Para volver, abrir su URL protegida sin promoverla. El candidato acumulativo es la punta de rc/masterclass-final. Comparar githubCommitSha y SHA-1 de cada archivo src con el contenido Git. Sin migraciones adicionales. Si se requiere revertir producción cerrar tráfico, restaurar solo la versión productiva previamente autorizada y verificar compatibilidad de esquema. Nunca apuntar producción a Preview.

Conservar partial_4e53d7f.json. Nueva ejecución desde raíz Git con ruta nativa Windows y PostgreSQL local desechable según LOAD_CAPACITY.md, salida ../rc_soak_01.json. El archivo hermano .partial.jsonl conserva muestras acumuladas con fsync cada minuto. Usar nombre nuevo por ensayo. Si hay interrupción leer la última línea JSON completa y repetir las tres horas sin sumar períodos separados. No atribuir el ensayo a Vercel.
