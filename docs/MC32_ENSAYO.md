# AADS · Ensayo personal en la PC de Alessandro

1. Abrí Ensayo-AADS.cmd en la carpeta recovered de la PC preparada. La ventana debe permanecer abierta. Elegí dos claves temporales distintas de 14 caracteres o más. Se ingresan sin eco. Sin grabar pantalla, agregá la clave temporal a tu autenticador como AADS Local, TOTP de seis dígitos cada 30 segundos. Pulsá Enter. No usés contraseñas de otras cuentas.
2. En ventana normal entrá a http://127.0.0.1:8876/?acceso con estudiante@example.invalid y tu primera clave. Abrí Campus y Recorrido.
3. Abrí SOC, Vulnerabilidades e IA. En cada paso seleccioná una decisión, citá una ficha, justificá en 12 a 500 caracteres y validá. Esperá la confirmación. Son 4, 5 y 6 pasos.
4. Recargá una respuesta sin enviar y verificá el borrador. Volvé al recorrido para comprobar el avance guardado.
5. En una ventana privada distinta entrá a http://127.0.0.1:8876/rectoria/ con usuario rector, segunda clave y código móvil. Abrí http://127.0.0.1:8876/control/.
6. Pausá una actividad y volvé a abrirla. Mirá el efecto desde la ventana del alumno. No confundás inicios recientes con asistencia.
7. En Rectoría → Evento editá aviso, instrucciones y, solo cuando exista, el enlace oficial. Guardá, abrí la sala desde Control y verificá el enlace como alumno. Cerrá antes de sustituirlo. Sin URL la sala permanece cerrada.
8. Habilitá evaluación y volvé al estudiante. Con 15/15, enviá las tres respuestas y comprobá la nota. El envío es único.
9. En Inscripciones abrí la ficha, marcá asistencia y guardá. Seleccioná únicamente esa fila para exportar el CSV. Revisá nota y laboratorios completos. Practicá la emisión solo con este alumno ficticio.
10. Cerrá las dos sesiones, terminá con Ctrl+C y eliminá AADS Local del autenticador. Cada arranque comienza de cero. No se emiten correos. No publiques este servidor ni cambies su interfaz de escucha.

La simulación usa SQLite temporal y dos identidades ficticias. No crea cuentas definitivas. El teléfono sirve aquí como autenticador. Para probar la interfaz Android hace falta abrir desde el teléfono la Preview protegida con una cuenta de Vercel autorizada y una identidad de ensayo AADS vigente. Si falta una de ellas, registrar el paso pendiente. Comprobar rotación, teclado, reconexión y guardado. No enviar capturas con códigos o datos personales.
