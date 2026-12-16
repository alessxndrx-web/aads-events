# Despliegue privado · 936da37 y dddbc18

## Decisión

|Opción|Coste orientativo y compatibilidad|Operación|
|---|---|---|
|Render Web Service + Neon|Candidato. Servicio persistente desde USD 7/mes como referencia, base gratuita sujeta a cuotas. Sin contratación.|HTTPS administrado. Usar instancia sin suspensión y ensayar despertar de la base. Capacidad por medir. Restaurar en base separada.|
|Neon|Solo PostgreSQL. El plan gratuito indica 100 CU-h por proyecto/mes.|Validar conexiones, latencia tras inactividad y retención. No aloja Waitress.|
|Vercel|Django mediante Functions. Coste según plan y consumo.|HTTPS y ejecución por invocación, exige adaptar el arranque y externalizar estado. Posible arranque frío.|
|Cloudflare|Workers ofrece plan gratuito, Django requiere adaptar el runtime.|Preferible como capa HTTPS y de acceso. Persistencia separada. Revisar límites por petición.|
|Equipo local|Sin nueva factura de hosting.|Solo ensayo. Sin disponibilidad, TLS ni recuperación contratados.|

Referencias consultadas el 15/12/26. Ver https://render.com/hosting/go para referencia de precio Web Service, https://neon.com/faqs, https://vercel.com/docs/functions/runtimes/python y https://developers.cloudflare.com/workers/languages/python/packages/django/. Confirmar tarifa y recursos del servicio Python antes de contratar.

## Procedimiento sin publicación automática

1. Usar la raíz del repositorio Events, Python 3.12 y staging de acceso restringido. Desactivar despliegues automáticos. Declarar AADS_ENV=production también en staging con secretos exclusivos, AADS_HOST sin protocolo y AADS_SECRET aleatorio persistente de al menos 50 caracteres. Nunca guardar secretos en Git.
2. Proveer PGDATABASE, PGHOST, PGPORT, PGUSER, PGPASSWORD y PGSSLROOTCERT con ruta al certificado CA confiable. Separar credenciales y base por entorno. SMTP_HOST, SMTP_USER, SMTP_PASSWORD y SMTP_FROM para STARTTLS 587. Probar recuperación con un buzón controlado.
3. Compilar con sh build.sh. Respaldar antes de python manage.py migrate --noinput en tarea única. Crear operador por consola con python manage.py createsuperuser. Arrancar con el comando web de Procfile. Restringir origen al proxy que sobrescribe X-Forwarded-Proto. Validar IP cliente y rate limit antes de habilitar tráfico. Proteger rectoría y control mediante MFA. No exponer la consola.
4. Probar HTTPS, cookies, CSRF, estáticos, CSV, reversión, carga autenticada y correo. Verificar desde teléfono físico y red externa autorizada. No usar la base del equipo ni mover datos de Core.
5. Antes de cada cambio usar pg_dump -Fc sobre conexión directa a una copia autorizada y almacenar cifrado en ubicación privada. Ensayar pg_restore --no-owner --exit-on-error en base vacía aislada, revisar conteos, migraciones y recorrido. Ante fallo detener escrituras, conservar copia actual, restaurar en nueva base y fijar versión previa compatible. Evitar revertir migraciones destructivamente. Ensayo gestionado pendiente.
