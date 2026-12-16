def caso(titulo,area,objetivo,datos,*preguntas):
    return dict(titulo=titulo, categoria=area, objetivo=objetivo, datos=datos,
        preguntas=preguntas, version=1, minutos=15, nivel='Inicial', requisitos=[],
        acceso='Texto, teclado y vista móvil en una columna', recurso='Guía sin conexión',
        criterio='Resolver cada decisión en orden. Se permiten reintentos.')

CASOS = {
'LAB-001': caso('SOC Investigation Workspace','Operaciones','Ordená los hechos y distinguí observaciones de hipótesis.',
['09:01 · Aula 7 informa que su pantalla quedó en blanco.',
 '09:02 · Monitor web registra 12 respuestas 503 de 20 solicitudes.',
 '09:04 · Operaciones confirma mantenimiento de la aplicación desde las 09:00.',
 '09:06 · El monitor registra 20 respuestas 200 de 20 solicitudes.'],
('¿Qué proporción de solicitudes falló a las 09:02?', ['12 %','60 %','40 %'],1,'Usá el total del mismo intervalo.','12 dividido entre 20 equivale al 60 %.'),
('¿Qué anotás en el informe?', ['Ataque confirmado','Interrupción coincidente con mantenimiento, causa por confirmar','Pérdida de datos'],1,'Separá coincidencia y causalidad.','Los registros muestran indisponibilidad temporal. Para atribuirla hace falta corroborar el cambio.')),
'LAB-003': caso('Vulnerability Assessment Studio','Gestión de riesgo','Planificá la corrección de avisos ya evaluados por el proveedor.',
['Aviso A · Alta · Servicio de matrículas en uso. Corrección aprobada y copia verificada.',
 'Aviso B · Media · Equipo retirado y desconectado. Revisión programada.',
 'Política del ejercicio · Priorizar impacto actual y exigir validación posterior.'],
('¿Qué trabajo va primero?', ['Aplicar A en la ventana autorizada','Atender B y aplazar A','Cerrar ambos avisos'],0,'Compará el efecto en la matrícula de hoy.','A afecta un servicio activo y dispone de una corrección aprobada. B conserva su revisión.'),
('¿Qué permite cerrar A?', ['Descargar el paquete','Avisar al equipo','Registrar versión corregida y prueba funcional satisfactoria'],2,'Diferenciá preparar y verificar.','La versión y la prueba documentan tanto el cambio como la continuidad del servicio.')),
'LAB-005': caso('AI Security Investigation','Inteligencia artificial','Contrastá un resumen generado con las fuentes disponibles.',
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

# Extensión por apéndice. Los índices de respuestas y evidencias previas se conservan.
soc=CASOS['LAB-001']
soc['datos'] += [
    '09:07 · Regla de alerta del SOC. Se activa si al menos la mitad del lote devuelve 503.',
    '09:08 · Soporte confirma acceso desde Aula 7. No se consultó a las otras aulas.',
]
soc['preguntas'] += (
    ('Al aplicar retrospectivamente la regla de las 09:07 a los dos lotes, ¿cuál dispara la alerta? Citá la regla.',
     ['Solo 09:02','Ambos','Ninguno'],0,'Compará cada fracción con el umbral de la regla.',
     '12/20 supera el umbral del 50 %. En el lote de las 09:06 hubo 20 éxitos de 20.'),
    ('¿Qué conclusión permite el reporte de soporte de las 09:08?',
     ['Se recuperó toda la institución','Se comprobó el acceso en Aula 7','Se confirmó la causa del incidente'],1,
     'Identificá a quién consultó soporte.','La comprobación tiene alcance local. Para generalizar hacen falta más observaciones.'),
)
soc['fuentes'] += [(4,),(5,)]
risk=CASOS['LAB-003']
risk['datos'] += [
    'Inventario A · Portal de matrícula · En uso · Aviso del proveedor con CVSS v3.1 base 8,1 (alta).',
    'Inventario B · Equipo retirado · Sin conexión · CVSS v3.1 base 6,5 (media).',
    'Ficha A · Debilidad de validación de entradas, CWE-20. El boletín ficticio no proporciona identificador CVE.',
    'Acta A · Cambio instalado. Falta registrar versión final y resultado de la prueba de matrícula.',
]
risk['preguntas'] += (
    ('Según la ficha de debilidad de A, ¿qué identificador se puede consignar?',
     ['Un CVE inventado','CWE-20 como clase de debilidad','8,1 como número CVE'],1,
     'Separá la categoría de la referencia de un caso particular.',
     'CWE clasifica debilidades. El boletín no proporciona un CVE. No se debe deducir uno del puntaje.'),
    ('¿Qué indica el 8,1 en el inventario A?',
     ['81 % de probabilidad de incidente','Pérdida de 8,1 horas','Severidad técnica alta según la escala indicada'],2,
     'Buscá el tipo de escala en el inventario.','El puntaje base no determina la probabilidad ni el coste del incidente.'),
    ('¿Qué estado debe recibir A según el acta más reciente?',
     ['Instalado, pendiente de validación','Cerrado','Sin corrección instalada'],0,
     'Verificá qué quedó documentado.','La instalación no acredita el funcionamiento. Registrá la versión y probá el flujo de matrícula.'),
)
risk['fuentes'] += [(5,),(3,),(6,)]
ai=CASOS['LAB-005']
ai['datos'] += [
    'Segunda respuesta de IA · «La lentitud continuó hasta las 11:00». No adjunta fuente.',
    'Bitácora humana · Entre 10:15 y 11:00 se registró servicio normal en todas las muestras de un minuto.',
]
ai['preguntas'] += (
    ('¿Qué dato contradice directamente la segunda respuesta de IA sobre lentitud continua?',
     ['La hipótesis de mantenimiento','Las muestras normales entre 10:15 y 11:00','La cantidad de reportes'],1,
     'Citá una medición del mismo intervalo.','Las muestras contradicen la continuidad. No descartan interrupciones entre mediciones.'),
    ('Informe final. Citá la fuente que establece la hora de recuperación y el límite causal. Incluí en tu justificación qué debe revisar una persona.',
     ['Mantenimiento confirmado y datos robados','Servicio recuperado a las 10:15, causa sin verificar. Solicitar bitácora de cambios.','Cerrar sin revisión'],1,
     'Revisá la fuente 2 y separá lo medido de lo inferido.',
     'La revisión humana debe contrastar cambios y telemetría. La causa sigue abierta.'),
)
ai['fuentes'] += [(5,),(1,)]
for lab,minutes,glossary,task,solution in [
    (soc,18,'SOC coordina el análisis de incidentes. Una alerta es una señal para investigar. Un lote es un conjunto de observaciones del mismo intervalo.',
     'Compará los dos lotes y calculá el cambio en puntos porcentuales. ¿Podés precisar el instante exacto de recuperación?',
     'Del 60 % al 0 % hay 60 puntos porcentuales de descenso. No conocemos cada instante entre las muestras.'),
    (risk,22,'CVE identifica una vulnerabilidad divulgada. CWE clasifica un tipo de debilidad. CVSS describe severidad. La prioridad combina exposición, impacto y capacidad de recuperación.',
     'Si B vuelve a prestar un servicio crítico, ¿qué revisarías antes de mantener la prioridad?',
     'Reevaluá exposición, dependencia del servicio, impacto, disponibilidad de una solución y plan de reversión. El puntaje solo no decide.'),
    (ai,22,'Una hipótesis necesita verificación. Una contradicción requiere evidencia incompatible. La ausencia de datos obliga a declarar incertidumbre.',
     'Reescribí el informe en tres líneas. Incluí hechos, incertidumbre y responsable de la siguiente comprobación.',
     'Soporte recibió tres reportes. El servicio se recuperó a las 10:15 y la causa sigue sin determinarse. Operaciones comparará la bitácora con las mediciones.'),
]:
    lab.update(minutos=minutes,glosario=glossary,extra=task,modelo=solution)
