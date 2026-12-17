# AADS · Operación privada del 20 de diciembre

**Estado al 17 de diciembre de 2026, Managua.** El titular aprobó únicamente el nombre aads-events-production.vercel.app. No autoriza publicar, abrir inscripciones, enviar mensajes, modificar DNS ni crear reuniones. No establecer AADS_PRODUCTION_AUTH en Vercel. Esta hoja actualiza RC_OPERACION y MC32_APERTURA para el candidato 4f729641d52ab4c9f4a6596bb3d806d7d2f98c0e, PR #34. El cambio posterior contiene una prueba, utilidades de consola y documentación. No cambia la aplicación web.

## Alta del titular en Windows

1. Usar el checkout privado revisado de rc/masterclass-final, en la carpeta operacion17. Trabajar en PowerShell sin compartir pantalla, historial de portapapeles ni grabación. Preparar un entorno virtual Python 3.12 en una carpeta privada. Ejecutar desde la raíz del checkout.

```powershell
python -m venv ..\venv-rector
..\venv-rector\Scripts\python.exe -m pip install -r requirements.txt
..\venv-rector\Scripts\python.exe scripts\alta_rector.py
```

2. Antes del alta, en Neon seleccionar aads-events-production, main, Roles y restablecer exclusivamente la contraseña de aads_owner para custodiarla personalmente en un gestor seguro. Usar 32 caracteres aleatorios o más. No cambiar aads_runtime ni neondb_owner. En Vercel, proyecto aads-events-production, Settings → Environment Variables → Production, localizar MFA_KEY y guardar una copia cifrada privada. Esta clave de cifrado es distinta del secreto personal TOTP. Si no se puede recuperar, detenerse. No usar una clave de Preview.
3. El asistente exige una terminal interactiva y una base cerrada sin cuentas. Escribir ALTA, elegir usuario propio, introducir los dos secretos mediante entradas ocultas y crear una contraseña personal distinta. El script usa el endpoint directo con TLS verificado. Las claves temporales de consola solo sirven para los comandos locales. No se escribe ningún .env ni se cambia el despliegue. Conservar el identificador personal. Registrar la semilla TOTP SHA1, 6 dígitos, 30 segundos, en el teléfono con hora automática. Guardar ocho códigos de reserva cifrados fuera del teléfono. Cerrar la terminal.
4. Si se interrumpe después de crear el usuario, mantener todo cerrado. No repetir el alta ni crear otro administrador. Comprobar usuario y factor en consola privada. Si falta el factor, terminar con python manage.py factor NOMBRE bajo portal.maintenance según RC_OPERACION. Si se pierde una llave existente, inventariar factores antes de cualquier rotación. No se autorizó rotar MFA_KEY.
5. Una vez autorizado y disponible el acceso privado al despliegue definitivo, entrar en /rectoria/ con usuario y contraseña y completar /factor/. Cerrar sesión, comprobar que no se admite repetir el mismo código y consumir una única reserva de prueba. Guardar las siete restantes. Comprobar /control/. No usar una cuenta de ensayo como titular.

## Ensayo para computadora y Android

En Preview protegida, iniciar sesión en Vercel con acceso al equipo. El alta productiva no concede acceso a Preview. Para una práctica con dos perfiles usar la preparación de staging indicada en RC_OPERACION, con cuenta distinta y buzón de ensayo autorizado cuando se habilite el transporte. Nunca insertar datos de prueba en producción. Sin transporte, limitarse a una cuenta de prueba previamente confirmada. Si Android carece de acceso a Preview usar la guía offline y dejar pendiente el recorrido conectado. No desactivar la protección.

- PC, rector. Abrir /rectoria/ y /control/ en pestañas separadas. Probar un aviso y comprobarlo en Android. Cambiar a En curso antes de abrir sala. El cambio de fase cierra sala y evaluación. Publicar, pausar y reabrir la actividad. Revisar Avances por alumno y laboratorio. En Inscripciones conservar el estado Confirmada al marcar asistencia, guardar y exportar CSV a una ubicación privada. Emitir únicamente a asistentes autorizados. Revisar Resultados y Certificados. Finalizar en lectura o cerrar sin material según decisión institucional.
- Android, alumno. En Chrome, abrir el portal en una sesión distinta. En ensayo de alta autorizado usar un adulto de prueba, activar desde su correo, establecer contraseña y volver a iniciar sesión. Abrir campus y /?ruta. Verificar aviso, enlace de sala y guía. Resolver LAB-001, LAB-003 y LAB-005. Guardar una decisión, volver al campus y confirmar que persiste. Probar pausa y reanudación, recargar tras recuperar la conexión y completar 15 decisiones. Abrir /?evaluacion cuando se habilite. Al emitir, consultar /?certificado y comprobar que identifica una participación. No compartir códigos, enlaces de activación ni capturas privadas.
- Si falla la sala, cerrar su acceso y conservar el trabajo. Si falla el guardado, cerrar nuevas altas, pausar la actividad, anotar hora y paso sin datos personales y continuar con CLASE_SIN_CONEXION.html. No borrar cuentas ni avances.

## Reuniones en Nicaragua · domingo 20

Tras autorización, crear tres eventos independientes de Calendar en America/Managua con Google Meet y anfitrión confirmado, de 14:00 a 14:50, 15:00 a 15:50 y 16:00 a 16:50. Verificar sala de espera, moderación, audio y acceso externo. No enviar invitaciones sin permiso. Guardar los tres enlaces en privado. Solo hay un enlace activo en el sistema.

| Hora | Operación |
|---|---|
| 14:00 | En Control activar la fase. En Rectoría → Evento 1 guardar el primer enlace y el aviso «Bloque 1/3 · Fundamentos y SOC · LAB-001». Abrir sala y publicar LAB-001. |
| 14:50 | Cerrar sala. Avisar «Guardá tu ejercicio. Volvé al campus a las 15:00». Reemplazar el enlace con la sala cerrada. |
| 15:00 | Avisar «Bloque 2/3 · Vulnerabilidades · LAB-003». Abrir sala y publicar LAB-003. |
| 15:50 | Cerrar sala. Avisar «Pausa. Volvé a las 16:00». Guardar el tercer enlace. |
| 16:00 | Avisar «Bloque 3/3 · Inteligencia artificial · LAB-005». Abrir sala y publicar LAB-005. Habilitar evaluación tras las prácticas. |
| 16:50–17:00 | Cerrar sala y evaluación al finalizar. Registrar asistencia, revisar resultados y cerrar el evento. Usar el campus para el cierre si terminó la videollamada. |

Verificar en el campus del alumno el aviso y el destino del botón antes de cada bloque. El aviso identifica el bloque, la hora impresa en el campus es la de inicio general. La consulta periódica de estado requiere pestaña visible. Si hay una respuesta sin guardar, conservarla y actualizar el recorrido manualmente. Cerrar el enlace en AADS no expulsa de Meet. Finalizar la llamada como anfitrión.

## Correo y cupos

Mantener AADS_MAIL=closed, sin SMTP y con AADS_ADMISSION_LIMIT=0. Para un piloto autorizado con Gmail dedicado, activar verificación en dos pasos y generar una contraseña de aplicación si la cuenta lo admite. En Production guardar SMTP_HOST=smtp.gmail.com, SMTP_USER y SMTP_FROM iguales al buzón autorizado, SMTP_PASSWORD sensible sin espacios de agrupación. Solo con autorización cambiar AADS_MAIL a smtp. Django usa STARTTLS 587 y outbox. Nunca usar la contraseña normal. Sincronizar la configuración antes de redesplegar.

Comprobar que el plan Vercel permite el cron por minuto de vercel.json. Si es Hobby, no desplegar esa programación. Preparar un trabajador autorizado que invoque POST /interno/correos/ con Bearer AADS_WORKER_SECRET y adaptar el manifiesto antes de publicar. El cron GET /interno/cron/ usa CRON_SECRET. No poner secretos en URLs. Lotes de tres, hasta cinco intentos con espera creciente y caducidad. Probar entrega real, spam, reenvío, enlace consumido, recuperación, rechazo y drenaje antes de abrir. Con transporte cerrado el trabajador responde 503.

Solo al autorizar apertura, desplegar límite 5 y comprobar altas, pendientes, latencias, errores y cola. Ampliar a 10 totales tras revisión. Cada registro histórico consume una plaza. Ante saturación cerrar inscripciones en Control sin cambiar la fase. No afecta por sí solo al progreso. Sin capacidad Vercel acreditada.

## Evidencia y reversión

- Neon Free en AWS us-east-1, PostgreSQL 18, historial configurado 21600 s. Base aads_events_prod desde template0 UTF8. Conexión directa del propietario y agrupada de aads_runtime verificadas con TLS verify-full. 25 migraciones y sello. Cero usuarios, factores, altas, mensajes y laboratorios publicados. Fase preparación. Rol sin privilegios de creación, sin membresías ni escritura del sello o de is_staff. Django local con perfil productivo y base real rechazó arrancar sin rector con MFA. No se ejecutó la aplicación pública.
- Rama restore-closed-20261217, LSN 0/20DA950. Sello coincidente, lectura, actualización sin cambio y reversión comprobadas. Es una copia de la base cerrada. No demuestra recuperación de participantes, pérdida regional ni recuperación histórica con llaves reales.
- 60 pruebas PostgreSQL locales aprobadas. Tras generar estáticos y corregir el envío del estado Confirmada en el formulario de prueba, test_sesion_completa_mc32 cubre el recorrido con correo en memoria, avisos y bloqueo sin enlace. No prueba videollamadas reales. La concurrencia se probó solo en PostgreSQL desechable. No hay prueba Android física. Las pruebas locales compartieron CPU con el ensayo prolongado, con clústeres y puertos diferentes.
- Conservar sin sumar el parcial de 87 minutos y el de 118 minutos con 13.857 solicitudes, cero errores, 135 decisiones y 481,8 MB de pico. La ejecución 02 parte del árbol 94f035280f539c4fb874953caa2847bdae13f996 del candidato. Exigir archivo final y contrastar duración, percentiles por operación, errores, 225 decisiones, 15 evaluaciones, sesiones, CPU, memoria, conexiones y cola antes de certificar.
- Mantener la Preview privada https://aads-events-staging-ou3oe8nbp-alessandros-projects-ec113cf8.vercel.app/ sin promover. Para revertir el cambio de utilidades usar git revert del commit en la rama acumulativa y repetir CI. Ante incidentes de infraestructura conservar el cierre, detener escrituras y verificar una nueva rama aislada. Nunca eliminar la base o usar staging para recuperar producción.
- Pendientes institucionales agrupados por el titular. Responsable, domicilio publicable, contacto, condiciones, finalidad, destinatarios, conservación, privacidad, menores, asistencia, criterios y firma de constancias. Mantener menores restringidos y certificación real suspendida hasta resolverlos.
