class Proteccion:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        response=self.get_response(request)
        if not request.path.startswith('/static/'):
            response['Cache-Control']='public, max-age=300' if request.path=='/guia/' and request.method=='GET' else 'private, no-store'
        response['Content-Security-Policy']="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; img-src 'self' data:"
        return response


from django.core.cache import cache
from django.http import HttpResponse
from django.contrib.auth import logout

class Control:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,r):
        from .seguridad import limite,Factor
        from django.shortcuts import redirect
        staff=r.user.is_authenticated and r.user.is_staff
        if r.method=='POST' or r.path=='/estado/':
            cuenta=str(r.user.pk) if r.user.is_authenticated else next((r.POST.get(x,'').strip().lower() for x in ['username','correo','email'] if r.POST.get(x)), '-')
            ip=r.META.get('REMOTE_ADDR','')
            op='alta' if 'alta' in r.GET else r.path.split('/')[1]
            cap={'alta':5,'factor':6,'reenviar':3,'recuperar':4,'evaluar':8,'estado':24,'rectoria':60 if staff else 8}.get(op,40 if r.user.is_authenticated else 10)
            if not limite((op,cuenta),cap,60 if op!='reenviar' else 900) or (not r.user.is_authenticated and not limite(('red',op,ip),600,60)):
                return HttpResponse('Demasiados intentos. Esperá antes de reintentar.',status=429)
        if staff and r.path.startswith(('/rectoria/','/control/')) and r.path!='/rectoria/logout/':
            f=Factor.objects.filter(usuario=r.user).values_list('version',flat=True).first()
            if not f or str(f)!=r.session.get('factor'):return redirect('/factor/')
        if r.user.is_authenticated and not r.user.is_staff:
            from .models import Inscripcion
            if not Inscripcion.objects.filter(usuario=r.user,estado='Confirmada').exists():
                logout(r)
                return HttpResponse('Cuenta sin inscripción activa.',status=403)
        if r.path.startswith(('/rectoria/','/control/')) and r.user.is_authenticated and not r.user.is_staff:
            return HttpResponse(status=403)
        return self.get_response(r)

