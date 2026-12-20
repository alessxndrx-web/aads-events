# Dictamen operativo · 18 diciembre 2026 · Managua

Candidato congelado 73e105b528d433c7aa70d8ed49e3bf4993a4020b, PR 46. Apto para ensayo privado. Publicación pendiente. Esta revisión añade procedimientos y pruebas de operación, sin cambios al frontend ni a los simuladores.

## Evidencia

- Nueva Preview privada dpl_3gG4GanygsF6DmvoCbndLycV3qdq en estado READY con el mismo SHA. Siete PDF de 894855 bytes en total. Huella SHA-256 de la concatenación de sus hashes hexadecimales por id antes y después del despliegue 1343c0ef897261ddfe9a2ff9e450ff295dedb5ea3c3742eb55f7c0dd3cae72bc.
- Chrome local, ocho bloques a 320, 390, 768 y 1440 píxeles, temas claro y oscuro, guardado tras desconexión y envío. Sin errores del ensayo. Falta comprobación física en Android e iOS.
- SQLite, 55 pruebas aprobadas y 13 exclusivas de PostgreSQL omitidas. Comprobar ambos motores en CI. Activación, cola, reintentos, caducidad, recuperación y limpieza probados con correo simulado. Entrega a buzón real pendiente.
- PostgreSQL 19 desechable, migración desde 0007, sesión con segundo factor, tablas, secuencias y panel de Rectoría bajo rol restringido. Producción consultada en modo lectura con 0007, sello presente, preparación, cero usuarios, factores y altas.

| Sesiones | Solicitudes de alumnos | p95 | Máximo | Consultas docentes durante la prueba |
|---:|---:|---:|---:|---:|
|32|1408|1,141 s|8,140 s|8|
|40|1760|1,250 s|12,109 s|9|
|50|2200|5,203 s|13,922 s|2|

Todas finalizaron sin fallos de validación. scripts/ensayo20.py usa clientes Django autenticados, 44 solicitudes por usuario, borrador y envío de 14 actividades, seis aciertos finales y verificación de autor por intento. Las cohortes de 32 y 50 compartieron base sucesivamente. La de 40 usó base nueva. La cifra de 40 corresponde al grupo informado por Rectoría, pendiente de incorporación. No se midieron red, SMTP, inicio simultáneo, descarga masiva, capacidad de Vercel o Neon ni tres horas sostenidas. Repetir con tráfico representativo en entorno autorizado antes de certificar disponibilidad.

## Cambio controlado pendiente de autorización

1. Confirmar respaldo recuperable y restauración aislada, ventana sin tráfico, sello vigente, host y propietario de la base dedicada. No volver a ejecutar seal.sql sobre producción. No copiar la base de staging.
2. Usar el perfil de mantenimiento del propietario desde consola privada con correo cerrado. Examinar `python manage.py migrate aula 0009_cupo --plan`. Detenerse si hay operaciones distintas de 0008 y 0009. Aplicar `python manage.py migrate aula 0009_cupo` únicamente tras autorización.
3. Aplicar ops/mc20.sql con parada ante error como propietario. La transacción verifica base, cierre, sello presente, migración y ausencia de alumnos y módulos previos. Crea ocho módulos bloqueados y asigna permisos de ejecución. Confirmar ocho bloqueados, tres casos heredados sin publicar y cero alumnos. No repetir la instalación.
4. Confirmar rector con MFA, variables de producción y AADS_MC20=1. El límite AADS_ADMISSION_LIMIT debe cubrir los 40 registros incluyendo pendientes y cancelados. Su valor por defecto en producción es cero. No habilitar altas ni correo antes de las respectivas aprobaciones. Subir desde Rectoría únicamente materiales validados. Confirmar acceso y descarga autorizada con el rol real.
5. Verificar remitente, activación y recuperación en buzón autorizado, capacidad y horario del Meet, privacidad y condiciones, restricciones de menores y decisión sobre asistencia y constancias. Requerir aprobación expresa para publicar.
6. Si falla una verificación mantener cierre, pausar módulos y volver a la versión anterior compatible conservando tablas y entregas. Si falla la transacción SQL después de migrar, 0008 y 0009 quedan aplicadas. Corregir la causa antes de reintentar. No revertir tablas con datos. Si se requiere recuperar el respaldo, hacerlo primero en destino aislado.

Ver RECTORIA20.md para operación y contingencia.
