import ipaddress
from django.conf import settings
from django.http import HttpResponse
from django.contrib.auth import logout

class Proteccion:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        # SecurityMiddleware runs next. Never pass a client-supplied scheme.
        if getattr(settings,'SECURE_PROXY_SSL_HEADER',None):
            meta=request.META
            proto=meta.pop('HTTP_X_FORWARDED_PROTO','')
            try:
                trusted=_es_proxy_confiable(ipaddress.ip_address(meta.get('REMOTE_ADDR','')))
            except ValueError:
                trusted=False
            if (settings.VERCEL or trusted) and proto in ('https','http'):
                meta['HTTP_X_FORWARDED_PROTO']=proto
        response=self.get_response(request)
        if (response.status_code in (400, 403, 404, 429, 500, 503)
                and not request.path.startswith(('/static/', '/interno/'))
                and not response.streaming and 'text/html' in response.get('Content-Type', '')
                and not getattr(response, 'csrf_page', False)):
            from .errors import explain
            explain(response)
        if not request.path.startswith('/static/'):
            response['Cache-Control']='private, no-store'
        response['Content-Security-Policy']="default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; img-src 'self' data:"
        return response


def _es_proxy_confiable(ip_obj):
    nets=getattr(settings,'TRUSTED_PROXY_NETS',())
    return any(ip_obj in net for net in nets)


def _cliente_ip(r):
    raw_remote=(r.META.get('REMOTE_ADDR','') or '').strip()
    try:
        remote_ip=ipaddress.ip_address(raw_remote)
    except ValueError:
        return 'invalid'
    if settings.VERCEL:
        # Managed runtime only. Require one address set by the Vercel edge.
        value=r.META.get('HTTP_X_VERCEL_FORWARDED_FOR','').strip()
        try:
            return str(ipaddress.ip_address(value)) if '%' not in value else str(remote_ip)
        except ValueError:
            return str(remote_ip)
    if not _es_proxy_confiable(remote_ip):
        return str(remote_ip)
    xff=(r.META.get('HTTP_X_FORWARDED_FOR','') or '').strip()
    if not xff:
        return str(remote_ip)
    parsed=[]
    for part in xff.split(','):
        token=part.strip()
        if not token or '%' in token:
            return str(remote_ip)
        try:
            parsed.append(ipaddress.ip_address(token))
        except ValueError:
            return str(remote_ip)
    hops=max(1,int(getattr(settings,'TRUSTED_PROXY_HOPS',1)))
    idx=len(parsed)-hops
    if idx<0 or not all(_es_proxy_confiable(ip) for ip in parsed[idx+1:]):
        return str(remote_ip)
    return str(parsed[idx])


def _operacion_y_clave(r,ip):
    path=r.path
    if path=='/estado/':
        cuenta=str(r.user.pk) if r.user.is_authenticated else ip
        return 'estado',cuenta
    if path=='/' and 'alta' in r.GET:
        cuenta=r.POST.get('correo','').strip().lower() or ip
        return 'alta',cuenta
    if path=='/':
        if r.user.is_authenticated:
            return 'aula',str(r.user.pk)
        cuenta=r.POST.get('username','').strip().lower() or ip
        return 'login',cuenta
    if path=='/verificar/':
        token=r.POST.get('token','').strip()
        return 'verificar',('tok',token) if token else ip
    if path.startswith('/clave/'):
        segs=path.strip('/').split('/')
        uid=segs[1] if len(segs)>1 else ip
        return 'clave',uid
    if path=='/rectoria/login/':
        cuenta=r.POST.get('username','').strip().lower() or ip
        return 'rectoria_login',cuenta
    if path in ('/salir/','/rectoria/logout/'):
        return 'salir',str(r.user.pk) if r.user.is_authenticated else ip
    if path.startswith('/rectoria/'):
        return 'rectoria_admin',str(r.user.pk) if r.user.is_authenticated else ip
    if path.startswith('/control/'):
        return 'control',str(r.user.pk) if r.user.is_authenticated else ip
    op=path.strip('/').split('/')[0] or 'otro'
    if r.user.is_authenticated:
        return op,str(r.user.pk)
    cuenta=next((r.POST.get(x,'').strip().lower() for x in ['username','correo','email'] if r.POST.get(x)),ip)
    return op,cuenta


class Control:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,r):
        from .seguridad import limite,limite_memoria,Factor
        from django.shortcuts import redirect
        if settings.MAIL_CLOSED and (r.path.startswith(('/recuperar/','/verificar/','/reenviar/','/clave/')) or
                                     (r.path=='/' and 'alta' in r.GET)):
            return HttpResponse('Admisión y correo temporalmente cerrados.',status=503)
        staff=r.user.is_authenticated and r.user.is_staff
        if staff and r.path in ('/estado/','/evaluar/'):
            return HttpResponse(status=403)
        if r.path=='/estado/':
            ip=_cliente_ip(r)
            cuenta=str(r.user.pk) if r.user.is_authenticated else ip
            if settings.LIVE:
                from .seguridad import cupo_estado
                allowed=cupo_estado(cuenta)
            else:
                allowed=limite_memoria(('estado',cuenta),30,60)
            if not allowed:
                return HttpResponse('Demasiados intentos. Esperá antes de reintentar.',status=429)
        elif r.method=='POST':
            ip=_cliente_ip(r)
            op,cuenta=_operacion_y_clave(r,ip)
            ventana=900 if op=='reenviar' else 60
            cap_cuenta={
                'alta':5,
                'login':10,
                'verificar':6,
                'clave':6,
                'factor':6,
                'reenviar':3,
                'recuperar':4,
                'evaluar':8,
                'salir':30,
                'rectoria_login':8,
                'rectoria_admin':120 if staff else 8,
                'control':60 if staff else 8,
                'aula':60,
            }.get(op,40 if r.user.is_authenticated else 10)
            cap_ip={
                'alta':120,
                'login':200,
                'verificar':300,
                'clave':120,
                'reenviar':60,
                'recuperar':60,
                'rectoria_login':30,
                'salir':300,
            }.get(op,600)
            if not limite((op,cuenta),cap_cuenta,ventana) or (not r.user.is_authenticated and not limite(('red',op,ip),cap_ip,60)):
                return HttpResponse('Demasiados intentos. Esperá antes de reintentar.',status=429)
        if staff and r.path.startswith(('/rectoria/','/control/')) and r.path!='/rectoria/logout/':
            f=Factor.objects.filter(usuario=r.user).values_list('version',flat=True).first()
            if not f or str(f)!=r.session.get('factor'):return redirect('/factor/')
        if r.user.is_authenticated and not r.user.is_staff:
            from .models import Inscripcion
            inscripcion=Inscripcion.objects.filter(usuario=r.user,estado='Confirmada').first()
            if not inscripcion:
                logout(r)
                return HttpResponse('Cuenta sin inscripción activa.',status=403)
            if (inscripcion.temporal or (inscripcion.correo is None and (inscripcion.franja!='adulto' or inscripcion.condiciones!='MC-2026-v1'))) and r.path not in ('/renovar/','/salir/') and not r.path.startswith('/static/'):
                return redirect('/renovar/')
            r._inscripcion=inscripcion
        if r.path.startswith(('/rectoria/','/control/')) and r.user.is_authenticated and not r.user.is_staff:
            return HttpResponse(status=403)
        return self.get_response(r)
