# Candidato local Events 1.1 · dddbc18

**NO-GO para público. GO condicional para ensayo privado con datos sintéticos.** Rama feat/events-1.1. No desplegado. Servicios nuevos contratados USD 0.

|Área|Veredicto|Evidencia y condición|
|---|---|---|
|Inscripciones|GO CONDICIONAL|Alta, unicidad y UUID. Falta validar buzón y conciliar inscripciones previas.|
|Autenticación|GO CONDICIONAL|Sesiones, cierre, revocación y recuperación en memoria. SMTP y MFA pendientes.|
|Seguridad|NO-GO|Completar los P0 de SECURITY_REVIEW.|
|Laboratorios|GO CONDICIONAL|Tres versiones 2 con decisiones y fuentes evaluadas. Validar experiencia docente, en especial la justificación libre.|
|Rectoría|GO CONDICIONAL|Pausa, reapertura, CSV, asistencia e incidencias. Requiere operador protegido y enlace real.|
|Persistencia|GO CONDICIONAL|Migraciones y pruebas en dos motores. Restauración comprobada solo en SQLite.|
|Rendimiento|NO-GO|Latencias altas en alta y acceso. Repetir en infraestructura de destino.|
|Infraestructura|NO-GO|Sin staging HTTPS ni integración de correo verificada.|
|Privacidad|NO-GO|Textos provisionales. Sin política definitiva de menores y retención.|
|Certificación|GO CONDICIONAL|Emisión y revocación sintéticas. Falta aprobar texto y criterio de asistencia.|
|Compatibilidad móvil|GO CONDICIONAL|Chrome y Edge de escritorio con anchos reducidos. Android físico y Firefox pendientes.|
|Lanzamiento público|NO-GO|Se requiere cerrar bloqueos y repetir ensayo integral.|

## Decisiones de Alessandro

Facilitar la URL oficial de Meet. Confirmar quién operará rectoría y quién custodiará las listas. Aprobar condiciones, tratamiento de menores, conservación y contacto para derechos de datos. Confirmar procedencia de inscripciones previas y si se importarán. Aprobar criterio y texto de participación. Elegir dominio, remitente, presupuesto e infraestructura y autorizar por separado cualquier contratación o publicación. No enviar contraseñas por chat.

## Trabajo técnico pendiente

Completar verificación de correo y MFA, revisar dependencias, probar proxy, copia y restauración en PostgreSQL administrado, dispositivos físicos y carga concurrente de destino. La integración completa con Core, contenedores y laboratorios superiores se aplazan como P2.
