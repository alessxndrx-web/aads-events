"""Regenerar con python scripts/guia.py desde la raíz."""
import sys
from html import escape
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from aula.catalogo import CASOS


def lista(items):
    return '<ol>' + ''.join(f'<li>{escape(s)}</li>' for s in items) + '</ol>'


def generar():
    html = """<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AADS · Cuaderno de campo</title>
<style>
:root{color-scheme:light dark;--ink:#142334;--paper:#faf9f5;--accent:#a33118}
@media(prefers-color-scheme:dark){:root{--ink:#f6f3eb;--paper:#101923;--accent:#ff976d}}
body{background:var(--paper);color:var(--ink);font:1.04rem/1.55 system-ui;margin:auto;padding:5vw;max-width:44rem}
header,section{border-top:4px solid;padding:1.5rem 0}small,a,summary{color:var(--accent);font:bold 1rem monospace}
h1,h2{font-size:clamp(2rem,6vw,3.5rem);line-height:1.05;letter-spacing:-.045em}
nav a,summary{display:block;padding:1rem 0;cursor:pointer}li{padding:.24rem}article ol{list-style:upper-alpha}
article{border-top:1px solid;padding-bottom:1rem;break-inside:avoid}
@media print{body{background:white;color:black;font-size:11pt}nav,details,a{display:none}section{break-before:page}}
</style><header id="inicio"><small>AADS / MASTERCLASS · 20 DIC 2026</small>
<h1>Cuaderno de campo</h1>14–17 h · Managua · Alessandro Barrios
<p>Guardá este archivo antes de la clase. Podés abrirlo sin internet o imprimirlo. Trabajá únicamente con las fichas ficticias.</p>
<p>Por cada decisión anotá código, número, letra, fuente y una frase que explique tu elección. No incluyás datos personales. Este archivo no transmite ni guarda respuestas.</p>
<nav>"""
    for key, c in CASOS.items():
        html += f'<a href="#{key}">{key} · {escape(c["titulo"])}</a>'
    html += '<a href="#cierre">Asistencia y recuperación</a></nav></header>'
    for key, c in CASOS.items():
        html += f"""<section id="{key}"><small>{key} / {c['minutos']} MIN</small>
<h2>{escape(c['titulo'])}</h2><p>{escape(c['objetivo'])}</p>
<p>{escape(c['glosario'])}</p><h3>Fuentes</h3>{lista(c['datos'])}"""
        for i, (q, ops, _, pista, _) in enumerate(c['preguntas'], 1):
            html += f"""<article><h3>{i}. {escape(q)}</h3>{lista(ops)}
<details><summary>Pista</summary>{escape(pista)}</details></article>"""
        html += f"""<h3>Para profundizar</h3>{escape(c['extra'])}
<p><a href="#inicio">Volver al índice</a></p></section>"""
    return html + """<section id="cierre"><small>CONTINUIDAD ACADÉMICA</small>
<h2>Si se corta la sesión</h2>
<p>Seguí con la ficha actual. Para regresar a la videollamada usá la invitación privada del instructor. Si tampoco funciona Meet, conservá las respuestas y la última hora de conexión.</p>
<p>En cada bloque, confirmá asistencia mediante tu código de inscripción por el canal privado acordado. Si falla, solicitá revisión al volver. No publiques documentos ni correos en el chat colectivo.</p>
<h3>Autoevaluación</h3><ol><li>¿Qué respalda atribuir una causa?</li><li>¿Qué evidencia permite cerrar una corrección?</li><li>¿Cómo comunicarías una afirmación de IA sin verificar?</li></ol>
<p>Cuando se restablezca el aula, revisá el último paso guardado, completá los pendientes y solicitá la evaluación al instructor si ya cerró. Esta práctica no emite certificados. La academia revisará la participación y los resultados antes de cualquier emisión posterior.</p></section></html>"""


if __name__ == '__main__':
    (root / 'docs/CLASE_SIN_CONEXION.html').write_bytes(generar().encode())
