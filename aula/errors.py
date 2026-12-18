from django.shortcuts import render


def csrf_failure(request, reason=''):
    target = '/?alta' if request.path == '/' and 'alta' in request.GET else '/?acceso'
    if request.path.startswith('/rectoria/'):
        target = '/rectoria/login/'
    elif request.path in ('/recuperar/', '/factor/'):
        target = request.path
    response = render(request, 'incidente.html', dict(code=403, target=target,
        explanation='No pudimos verificar este formulario. Volvé a abrirlo en esta pestaña y comprobá que las cookies estén permitidas.'), status=403)

    response.csrf_page = True
    return response


def explain(response):
    import logging
    import secrets
    from django.template.loader import render_to_string
    messages = {
        400: ('Revisá los datos', 'La solicitud está incompleta o el enlace ya venció. Volvé al inicio para solicitar otro.'),
        403: ('Acceso restringido', 'Verificá que tu sesión siga activa y que tengas permiso para acceder.'),
        404: ('Página no encontrada', 'Revisá la dirección o buscá la actividad desde el campus.'),
        429: ('Demasiados intentos', 'Esperá unos minutos antes de volver a intentarlo.'),
        500: ('No se completó la solicitud', 'Conservá tu respuesta y comprobá el progreso antes de enviarla de nuevo.'),
        503: ('Servicio en pausa', 'Usá la guía sin conexión si ya la descargaste. Volvé a intentarlo más tarde.'),
    }
    code = response.status_code
    title, explanation = messages[code]
    incident = secrets.token_hex(6) if code >= 500 else ''
    if incident:
        logging.getLogger('django.request').error('AADS %s %s', code, incident)
    response.content = render_to_string('incidente.html', dict(code=code, heading=title,
        explanation=explanation, incident=incident, target='/?acceso'))
    response['Content-Length'] = str(len(response.content))
