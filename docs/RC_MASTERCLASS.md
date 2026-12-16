# Masterclass Edition 1.0 · evidencia de ensayo del 16 de diciembre

No abrir inscripciones reales ni publicar. El PR de lanzamiento acumula #1–12 por ascendencia, #14–18 para infraestructura, correo, prácticas, controles y operación, #19–21 para validación, integridad y CI, y el cierre de contingencia. Evitar integrar dos veces. Requiere revisión humana y autorización de producción. No mezclar con otros proyectos.

## Verificación

- Preview restringida de Vercel, código de aplicación 5014d7fe. Acceso anónimo redirigido al SSO. Acceso de automatización temporal revocado. Portada, alta, acceso, CSS y login administrativo 200. Control y estado sin sesión redirigen. CSP, HSTS y nosniff presentes. Tras un error 500 por raíces TLS se mantuvo verify-full y se añadió certifi.
- En la revisión anterior a35676fe se probaron alta y recuperación en HTTPS, enlaces consumidos, sesión, guía y denegación de control a alumno. Dos entregas asistidas a un único destinatario por Gmail. Sin SMTP ni prueba de entregabilidad masiva. No registrar enlaces ni claves. El cambio posterior retira automáticamente resets consumidos pendientes. Las dos plantillas requieren un ensayo final con transporte automático.
- PostgreSQL 19 local, 46 pruebas aprobadas. Chrome y Edge completaron ensayo en ventana móvil antes del último ajuste de pausa. Firefox no arrancó en 45 s. Android físico, Safari, red móvil, desconexión real y revisión de avisos unload siguen pendientes. No cambiar permisos del navegador para silenciarlos.
- Neon aislado, rama de recuperación desde una copia previa al correo real. Se cargaron cinco inscripciones ficticias adicionales, tres avances, intentos, resultado, certificado activo y revocado, MFA cifrado y cola. Nueva rama hija con datos del proveedor verificada mediante Django, TLS verify-full, UTF8, UUID, relaciones, 25 migraciones, Fernet y TOTP de ensayo, cola y escritura posterior de usuario e inscripción con PK nuevas. La rama original de prueba conserva seis inscripciones. Esto demuestra clonación y recuperación en Neon, sin acreditar copia externa, PITR histórico, pérdida de región ni recuperación de llaves reales.

## Capacidad

Archivos benchmarks/mc16*.json. Waitress local y PostgreSQL efímero. Serie 1, 5, 10, 25, 50 y 100 estudiantes en a35676fe, un guardado por estudiante. Sin errores tras corregir el bloqueo de stderr del arnés. El intento previo a 25 tuvo 28 fallos agrupados como transporte o servidor. En 100, 1100 solicitudes, p95 de login 2858 ms. No equivale a 100 asistentes verificados en Vercel.

Ensayo inicial 181 s con frecuencia excesiva de consulta, 61 respuestas 429, conflictos contados entonces como éxitos y 13 de 15 evaluaciones. Otra ejecución superpuesta sobre un puerto compartido resultó inválida con 51 fallos. Tras aislar puerto, comprobar el paso visible, distinguir conflictos y consultar estado a intervalos similares al cliente, 110,9 s con 15 estudiantes y un instructor en 5014d7fe, 730 operaciones medidas, 15 evaluaciones persistidas, tres recuperaciones de sesión, cero errores. Pausa ejercida por ORM. Las métricas cubren las operaciones instrumentadas. Faltan prueba prolongada de tres horas, carga distribuida en infraestructura autorizada y aforo operativo. Sin prueba de 200.

## Continuidad

Usar INSTRUCTOR_RUNBOOK.md y distribuir por vía privada el cuaderno CLASE_SIN_CONEXION.html antes de la sesión. Regenerar con python scripts/guia.py. Chrome sin red abrió las 15 pistas y los enlaces internos a 360 px oscuro y 1366 px claro sin desbordamiento. No se ensayó una clase completa con asistentes externos. Faltan confirmar salas, anfitriones y duración, revisar privacidad, probar MFA del personal en staging, autorizar certificados y comprobar envío automático antes de decidir una apertura.
