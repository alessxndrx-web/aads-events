def caso(titulo,area,objetivo,datos,*preguntas):
    return dict(titulo=titulo, categoria=area, objetivo=objetivo, datos=datos,
        preguntas=preguntas, version=1, minutos=15, nivel='Inicial', requisitos=[],
        acceso='Texto, teclado y vista móvil en una columna', recurso='Guía sin conexión',
        criterio='Resolver cada decisión en orden. Se permiten reintentos.')

CASOS = {
'LAB-001': caso('Security Operations Center','Operaciones','Ordená los hechos y distinguí observaciones de hipótesis.',
['09:01 · Aula 7 informa que su pantalla quedó en blanco.',
 '09:02 · Monitor web registra 12 respuestas 503 de 20 solicitudes.',
 '09:04 · Operaciones confirma mantenimiento de la aplicación desde las 09:00.',
 '09:06 · El monitor registra 20 respuestas 200 de 20 solicitudes.'],
('¿Qué proporción de solicitudes falló a las 09:02?', ['12 %','60 %','40 %'],1,'Usá el total del mismo intervalo.','12 dividido entre 20 equivale al 60 %.'),
('¿Qué anotás en el informe?', ['Ataque confirmado','Interrupción coincidente con mantenimiento, causa por confirmar','Pérdida de datos'],1,'Separá coincidencia y causalidad.','Los registros muestran indisponibilidad temporal. Para atribuirla hace falta corroborar el cambio.')),
'LAB-003': caso('Prioridad de correcciones','Gestión de riesgo','Planificá la corrección de avisos ya evaluados por el proveedor.',
['Aviso A · Alta · Servicio de matrículas en uso. Corrección aprobada y copia verificada.',
 'Aviso B · Media · Equipo retirado y desconectado. Revisión programada.',
 'Política del ejercicio · Priorizar impacto actual y exigir validación posterior.'],
('¿Qué trabajo va primero?', ['Aplicar A en la ventana autorizada','Atender B y aplazar A','Cerrar ambos avisos'],0,'Compará el efecto en la matrícula de hoy.','A afecta un servicio activo y dispone de una corrección aprobada. B conserva su revisión.'),
('¿Qué permite cerrar A?', ['Descargar el paquete','Avisar al equipo','Registrar versión corregida y prueba funcional satisfactoria'],2,'Diferenciá preparar y verificar.','La versión y la prueba documentan tanto el cambio como la continuidad del servicio.')),
'LAB-005': caso('AI Security Analyst','Inteligencia artificial','Contrastá un resumen generado con las fuentes disponibles.',
['Fuente 1 · Soporte recibió tres reportes de lentitud.',
 'Fuente 2 · El servicio se recuperó a las 10:15. No hay datos sobre la causa.',
 'Resumen de IA simulado · “Tres cuentas sufrieron robo de datos. El incidente terminó a las 10:15”.'],
('¿Qué afirmación carece de evidencia?', ['Hubo tres reportes','Ocurrió robo de datos','El servicio se recuperó'],1,'Leé qué se reportó exactamente.','Un reporte de lentitud no demuestra pérdida de información.'),
('¿Qué resumen aprobás?', ['Tres reportes de lentitud. Servicio recuperado a las 10:15. Causa pendiente.','Tres víctimas confirmadas','Sin incidentes'],0,'Conservá hechos, horario e incertidumbre.','El resumen distingue recuperación del servicio y cierre de la investigación.'))
}

CASOS['LAB-005']['datos']+=['Revisión · «La causa pudo ser mantenimiento» es una hipótesis sin confirmación.']
CASOS['LAB-005']['preguntas']+=(
 ('¿Cómo tratás la hipótesis de mantenimiento?', ['Como causa verificada','Como posibilidad sin confirmar','Como imposibilidad'],1,'Buscá un parte de mantenimiento.','No hay registro que la confirme ni descarte.'),
 ('¿Qué significa «terminó» en el resumen?', ['Es ambiguo','Investigación cerrada','Datos restaurados'],0,'Separá servicio e investigación.','La recuperación está documentada. El cierre de la investigación no.'))
for k,fuentes in {'LAB-001':[(1,),(1,2)],'LAB-003':[(0,2),(2,)],'LAB-005':[(0,1),(0,1),(1,3),(1,2)]}.items():
    CASOS[k].update(version=2,fuentes=fuentes)
