# Rectoría · Domingo 20 de diciembre de 2026

**Managua, 14:00 a 17:00.** Grupo previsto de 40. Los contactos externos todavía requieren alta y activación. Un registro pendiente o cancelado también consume cupo.

## Alta personal antes de publicar

1. Desde una consola de PowerShell nueva y privada, en la carpeta operacion17, ejecutar `powershell.exe -NoProfile -File ./ops/rector.ps1`. No usar pantalla compartida, grabación ni transcripción.
2. Escribir ALTA, elegir usuario y proporcionar localmente la contraseña de aads_owner y la MFA_KEY de producción dos veces. La clave debe ser la misma que usará el servidor. Si no está disponible, detenerse antes de crear la cuenta. No enviar claves por chat.
3. Introducir el correo institucional y una contraseña única cuando Django lo solicite. Registrar manualmente el secreto en la aplicación autenticadora como TOTP SHA1, seis dígitos y 30 segundos. Guardar las ocho reservas fuera de línea y cerrar la consola.
4. Cuando esté autorizado el servidor cerrado, entrar por /rectoria/ con usuario y contraseña, completar /factor/ y abrir /control/. Confirmar que el mismo código ya usado no se acepta. Si la consola se corta tras crear el usuario, detenerse y comprobar el estado de Factor antes de recuperar el acceso. No duplicar el usuario.

## Antes de la sesión

- Confirmar que los 40 participantes tienen acceso. Verificar activación y recuperación con una cuenta de prueba autorizada. Comprobar PDF y sala con un perfil de estudiante. Confirmar anfitrión y duración de Meet de tres horas. Guardar una copia local de los cuatro PDF de alumno y una copia separada de los documentos privados.
- En /control/ configurar enlace, aviso e instrucciones. En Materiales de estudio, verificar versión, visibilidad y publicación. Para corregir un PDF usar la ficha más reciente. Los anteriores quedan archivados. Mantener los documentos docentes en su área privada.
- Habilitar la fase de clase. En /control/curso/ abrir Módulos. Mantener los futuros bloqueados o pausados. Usar este panel para la edición 2.0. Las notas sobre tres y laboratorios antiguos pertenecen a la edición previa.
- La sesión de Rectoría dura una hora tras el segundo factor. Tener el autenticador a mano y renovar el acceso con antelación. Guardar cada valoración antes de salir.

## Guion de control

| Hora | Acción |
|---|---|
| 14:00 | Abrir Meet y habilitar ET. Confirmar que llegan respuestas. |
| 14:10 | Habilitar I. Revisar el filtro de apoyo. |
| 14:30 | Habilitar II. Pedir una justificación por caso. |
| 15:10 | Habilitar III. Revisar progreso antes del receso. |
| 15:30 | Pausa de diez minutos. Renovar sesión si corresponde. |
| 15:40 | Habilitar V. Revisar las conclusiones. |
| 16:00 | Habilitar IV. Contrastar los resúmenes simulados. |
| 16:25 | Habilitar D. Verificar los cinco campos y guardar valoración individual. |
| 16:45 | Habilitar EV y comprobar el estado general de evaluación. Dar cinco minutos para seis preguntas. |
| 16:50–17:00 | Revisar entregas, responder dudas y cerrar sala. Elegir lectura o cierre sin material según autorización. |

El panel se actualiza cada 15 segundos. Abrir el nombre para revisar intentos y entregas. Dos errores en una actividad activan el filtro de apoyo. La última actividad y el resultado sobre seis no acreditan asistencia. No emitir constancias sin criterios aprobados.

## Contingencia

- Si se corta la conexión, mantener la pestaña y esperar «Borrador guardado». Si hay conflicto de versión, copiar el texto localmente y recargar antes de continuar. Confirmar la entrega en el panel antes de repetirla.
- Ante demoras grupales, pausar el módulo y escalonar la reanudación en cuatro grupos de diez. Si persisten, compartir la guía de alumno en pantalla y continuar la discusión. Reservar el envío individual hasta restablecer el servicio. No compartir claves ni respuestas privadas.
- Si falla Meet, informar por el canal acordado y usar el horario y el manual para práctica individual. Si falla el correo, conservar los pendientes, revisar la cola y evitar envíos masivos repetidos. No compartir contraseñas ni activar cuentas sin verificar.
- Si se pierde el acceso de Rectoría, entrar con una reserva personal. Si no funciona, continuar con el material local sin cambiar permisos. Registrar hora, módulo y entregas pendientes, sin copiar datos sensibles.

## Cierre aprobado por Rectoría · 19 de diciembre

Configurar Evento → Cupo en 40 y reservar las primeras plazas para el grupo confirmado. El techo del servidor debe permitir la ampliación prevista. Un enlace reenviado no garantiza reserva por identidad. Revisar activaciones antes de ampliar. No abrir automáticamente. Hacer controles nominales separados a las 14:10 y 16:25 en un registro privado. Marcar asistencia solo al verificar ambos. La acción de emisión exige además cuenta confirmada y desafío entregado. Usar la exportación CSV con puntos_sobre_6. Ante errores de emisión detener el lote, revisar el identificador y revocar únicamente constancias incorrectas.

Si cae Neon o falla EV, suspender envíos, conservar las pestañas y extender manualmente el bloque al restablecer el servicio. Si no se recupera, reprogramar la entrega sin penalizar. Si Meet tiene límite de una hora, preparar cuatro enlaces privados y rotar a las 14:45, 15:30 y 16:15 desde Evento. Si la plataforma también falla, comunicar el cambio por el canal privado del grupo. En la pausa de 15:30 reanudar a las 15:40. Ante error de PDF, usar el paquete del estudiante y nunca la carpeta docente.
