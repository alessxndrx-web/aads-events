# AADS Events · 1.1

Aplicación Django independiente de Core. Solo para ensayos con datos ficticios mientras siga pendiente la habilitación pública. Usar Python 3.12 y un entorno virtual. Instalar con python -m pip install -r requirements.txt y ejecutar .\iniciar.ps1 desde PowerShell. Abrir http://127.0.0.1:8876. Sin AADS_SECRET persistente cada reinicio invalida las sesiones. No compartir la base SQLite. El correo local solo vive en memoria.

## Estudiante

Elegí Inscribirme gratis, usá nombre ficticio y correo de prueba, indicá país, experiencia y confirmá edad y condiciones. Guardá el identificador de Mi inscripción. Para volver usá el correo y la contraseña. En cada ficha filtrá la evidencia, elegí una decisión, citá una ficha numerada y explicá la relación. La calificación automática valida opción y fuente. La explicación queda para revisión docente. Un envío final al completar los tres laboratorios. La asistencia y la participación se verifican por separado.

## Operación

Ver docs/INSTRUCTOR_RUNBOOK.md y docs/DEPLOYMENT_GUIDE.md. En el monorepo, docs está un nivel arriba. Preparar GUIA_OFFLINE.txt antes del evento. No se incluye información de participantes.

## Verificación

Con AADS_SECRET de prueba ejecutar python manage.py test. Para la prueba de navegador instalar requirements-test.txt y Firefox de Playwright, disponer de Chrome y Edge, migrar y ejecutar collectstatic --noinput y python ensayo.py con SQLite local de pruebas. Crea cuentas sintéticas. carga.py requiere PostgreSQL local desechable, aislado, migrado y vacío en 127.0.0.1 puerto 56591. Solo en máquina de pruebas.
