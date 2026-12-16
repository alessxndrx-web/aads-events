# Ensayo de la Masterclass · 20 diciembre de 2026

Candidato dddbc18. Referencia 22a3ea7 reproducida con 3 pruebas y Chrome. En la revisión inicial 9 pruebas detectaron la diferencia entre redirección y denegación en control. Se corrigió y la suite final de 11 casos pasó en ambos motores. Se usaron pruebas separadas, no un evento público de extremo a extremo.

|Escenario|Resultado|Método|
|---|---|---|
|1. Alta nueva|Aprobado local|Formulario de navegador y test_registro. Se rechaza alta sin declaración y se conserva una cuenta ante duplicado.|
|2. Reingreso|Aprobado local|Cierre y acceso con contraseña en Chrome y Edge.|
|3. Teléfono|Parcial|Vista de 360 px en escritorio. Sin equipo Android físico.|
|4. Corte|Parcial|Sin conexión un segundo y recarga después de volver. No demuestra supervivencia de envíos en vuelo.|
|5. Reanudación|Aprobado local|LAB-001 completado tras reingreso. Recuperación de paso intermedio después de restaurar SQLite.|
|6. Rector habilita|Aprobado en integración|test_pausa_y_reapertura cambia publicación desde el formulario administrativo y comprueba estado de alumno independiente.|
|7. Exportación|Aprobado en integración|CSV con correo sintético y columnas de resultados.|
|8. Alumno intenta abrir rectoría|Aprobado|Respuesta 403 en control y listado privado.|
|9. Actividad caída|Parcial|Pausa controlada de 001 y acceso a 005. Sin simulación de fallo del servidor de base de datos.|
|10. Recuperación|Parcial|Backup y restauración SQLite en otra ruta más reanudación. Pendiente recuperación administrada.|

## Evidencia técnica

- python manage.py test. 11/11 SQLite y 11/11 PostgreSQL 19 temporal. Migraciones sin diferencias pendientes. Ensayo de recuperación de contraseña en memoria. No hubo certificados reales.
- ensayo.py sobre 936da37. Chrome y Edge a 360, 768 y 1440 px sin desborde horizontal de la ficha completada. Foco y Enter, demora de 400 ms en estáticos, filtrado y retorno. El filtro y el orden esperan al script. Firefox de Playwright agotó el tiempo de arranque de 35 segundos. La versión posterior marca fallos de navegador con código de salida.
- Ver PRODUCTION_READINESS para riesgos y responsables, PERFORMANCE_REPORT para medidas y CONTINGENCY_PLAN para operación alternativa.
