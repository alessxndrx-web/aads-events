from django.shortcuts import render


def csrf_failure(request, reason=''):
    target = '/?alta' if request.path == '/' and 'alta' in request.GET else '/?acceso'
    if request.path.startswith('/rectoria/'):
        target = '/rectoria/login/'
    elif request.path in ('/recuperar/', '/factor/'):
        target = request.path
    return render(request, 'incidente.html', dict(code=403, target=target,
        explanation='No pudimos verificar este formulario. Volvé a abrirlo en esta pestaña y comprobá que las cookies estén permitidas.'), status=403)
