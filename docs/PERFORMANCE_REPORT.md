# Rendimiento de Events · 15/12/2026

Base 22a3ea7 reproducida en Waitress con 10, 25, 50, 100 y 200 GET a la portada. Cero errores y p95 de 52, 118, 361, 402 y 865 ms respectivamente. Es una operación diferente del flujo autenticado.

Prueba de 1.1 con la lógica de 7814477, antes de los ajustes finales de control y exportación. Cliente Django en proceso, PostgreSQL 19 desechable, usuarios distintos y hasta ocho flujos concurrentes. Incluye coste de hash normal en registro y login, sesiones y consultas. Una consulta administrativa por cada diez índices desde el primero. Cada tanda conserva datos de las anteriores. El script de carga se registró en 936da37. Una sola pasada en equipo compartido, con otros ensayos en curso y reducción temporal de prioridad. No mide TLS ni red y no representa 200 sesiones simultáneas.

Percentiles en milisegundos. Errores por estado HTTP inesperado o excepción. RSS del proceso Python al cierre de cada tanda y CPU acumulada en segundos, sin incluir el servidor PostgreSQL. No se midieron picos ni bloqueos internos de la base.

## 10 participantes

20.67 s de reloj, RSS 69 MB, CPU acumulada 44.73 s. Base acumulada con 10 inscripciones y 10 intentos.

|Operación|Solicitudes|Errores|Tasa|p50|p95|p99|
|---|---|---|---|---|---|---|
|alta|10|0|0.00%|7632|8069|8069|
|guardar|10|0|0.00%|61|192|192|
|lab|10|0|0.00%|71|122|122|
|login|10|0|0.00%|6704|6905|6905|
|portal|10|0|0.00%|816|1234|1234|
|rectoria|1|0|0.00%|189|189|189|
|ruta|10|0|0.00%|78|254|254|

## 25 participantes

44.35 s de reloj, RSS 72 MB, CPU acumulada 154.62 s. Base acumulada con 35 inscripciones y 35 intentos.

|Operación|Solicitudes|Errores|Tasa|p50|p95|p99|
|---|---|---|---|---|---|---|
|alta|25|0|0.00%|6611|6991|7058|
|guardar|25|0|0.00%|33|97|104|
|lab|25|0|0.00%|24|60|67|
|login|25|0|0.00%|5985|6522|6523|
|portal|25|0|0.00%|239|537|556|
|rectoria|3|0|0.00%|25|27|27|
|ruta|25|0|0.00%|41|70|86|

## 50 participantes

93.86 s de reloj, RSS 76 MB, CPU acumulada 373.86 s. Base acumulada con 85 inscripciones y 85 intentos.

|Operación|Solicitudes|Errores|Tasa|p50|p95|p99|
|---|---|---|---|---|---|---|
|alta|50|0|0.00%|6906|10055|10115|
|guardar|50|0|0.00%|28|64|77|
|lab|50|0|0.00%|24|50|73|
|login|50|0|0.00%|6707|8081|8320|
|portal|50|0|0.00%|212|515|687|
|rectoria|5|0|0.00%|27|35|35|
|ruta|50|0|0.00%|43|139|456|

## 100 participantes

215.5 s de reloj, RSS 77 MB, CPU acumulada 803.16 s. Base acumulada con 185 inscripciones y 185 intentos.

|Operación|Solicitudes|Errores|Tasa|p50|p95|p99|
|---|---|---|---|---|---|---|
|alta|100|0|0.00%|6288|14678|35229|
|guardar|100|0|0.00%|31|67|213|
|lab|100|0|0.00%|26|66|122|
|login|100|0|0.00%|6322|31374|46324|
|portal|100|0|0.00%|290|685|773|
|rectoria|10|0|0.00%|36|57|57|
|ruta|100|0|0.00%|45|127|191|

## 200 participantes

448.26 s de reloj, RSS 78 MB, CPU acumulada 1681.72 s. Base acumulada con 385 inscripciones y 385 intentos.

|Operación|Solicitudes|Errores|Tasa|p50|p95|p99|
|---|---|---|---|---|---|---|
|alta|200|0|0.00%|6774|32269|36159|
|guardar|200|0|0.00%|31|170|551|
|lab|200|0|0.00%|27|105|252|
|login|200|0|0.00%|7131|12526|15023|
|portal|200|0|0.00%|122|443|1127|
|rectoria|20|0|0.00%|29|52|89|
|ruta|200|0|0.00%|45|92|165|

## Decisión

NO-GO de capacidad. El acceso y el alta sufrieron latencias elevadas. Preinscribir antes del evento y repetir en staging con conexión real, verificando colas, CPU, pool, entrega de correo, polling y respuestas simultáneas. No reducir la protección de contraseñas para acelerar las pruebas.
