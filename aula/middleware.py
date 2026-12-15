class Proteccion:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        response=self.get_response(request)
        response['Cache-Control']='private, no-store'
        response['Content-Security-Policy']="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; img-src 'self' data:"
        return response


from django.core.cache import cache
from django.http import HttpResponse
from django.contrib.auth import logout

class Control:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,r):
        if r.method=='POST' and r.path in ('/rectoria/login/','/recuperar/'):
            key=r.path+r.META['REMOTE_ADDR']
            cache.add(key,0,300)
            if cache.incr(key)>8:return HttpResponse('Reintentá en cinco minutos.',status=429)
        if r.user.is_authenticated and not r.user.is_staff:
            from .models import Inscripcion
            if not Inscripcion.objects.filter(usuario=r.user,estado='Confirmada').exists():
                logout(r)
                return HttpResponse('Cuenta sin inscripción activa.',status=403)
        if r.path.startswith(('/rectoria/','/control/')) and r.user.is_authenticated and not r.user.is_staff:
            return HttpResponse(status=403)
        return self.get_response(r)

