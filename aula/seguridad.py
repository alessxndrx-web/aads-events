import base64,hashlib,secrets,time,uuid
from concurrent.futures import ThreadPoolExecutor
import pyotp
from cryptography.fernet import Fernet
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.models import LogEntry,CHANGE
from django.core import signing
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import connection,connections,transaction
from django.http import HttpResponse
from django.shortcuts import redirect,render
from django.utils.crypto import salted_hmac
from django.utils.timezone import now
from django.views.decorators.http import require_POST
from .models import Factor,Inscripcion,Limite

_MAIL_POOL=ThreadPoolExecutor(max_workers=4,thread_name_prefix='aads-mail')

def llave():
    return Fernet(settings.MFA_KEY if settings.LIVE else base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest()))

def digest(valor):
    return salted_hmac('events-v2',str(valor),algorithm='sha256').hexdigest()

def auditar(u,accion):
    LogEntry.objects.create(user=u,object_repr='MFA',action_flag=CHANGE,change_message=accion)

def configurar(u,revocar=False):
    if not u.is_active or not u.is_staff:raise ValueError('Se requiere personal activo')
    with transaction.atomic():
        Factor.objects.filter(usuario=u).delete()
        auditar(u,'Revocación' if revocar else 'Enrolamiento o rotación')
        if revocar:return
        seed=pyotp.random_base32()
        codes=[secrets.token_hex(10) for _ in range(8)]
        Factor.objects.create(usuario=u,secreto=llave().encrypt(seed.encode()),reservas=list(map(digest,codes)))
    return seed,codes

def segundo(request):
    u=request.user
    if not u.is_authenticated or not u.is_staff:return HttpResponse(status=403)
    if request.method=='POST':
        code=''.join(request.POST.get('codigo','').split())
        with transaction.atomic():
            f=Factor.objects.select_for_update().filter(usuario=u).first()
            if f:
                slot=int(time.time())//30
                totp=pyotp.TOTP(llave().decrypt(bytes(f.secreto)).decode())
                valido=next((x for x in [slot,slot-1,slot+1] if x>f.ultimo and secrets.compare_digest(totp.at(x*30).encode(),code.encode())),None)
                recovery=digest(code)
                match_reserva=next((x for x in f.reservas if secrets.compare_digest(x,recovery)),None)
                if valido is not None or match_reserva is not None:
                    if valido is not None:f.ultimo=valido
                    else:f.reservas.remove(match_reserva)
                    f.save()
                    request.session.cycle_key()
                    request.session['factor']=str(f.version)
                    auditar(u,'TOTP válido' if valido is not None else 'Reserva consumida')
                    return redirect('/rectoria/')
            auditar(u,'Segundo factor rechazado')
            messages.error(request,'Código inválido, usado o sin configurar.')
    return render(request,'factor.html')

def _despachar_correo(pk,nonce,correo,url,cerrar_conexiones=False):
    try:
        try:
            ok=send_mail('Confirmá tu inscripción AADS','Enlace de un solo uso por 30 minutos. Si no pediste esta inscripción, ignorá este mensaje. '+url,settings.DEFAULT_FROM_EMAIL,[correo])
        except Exception:
            ok=False
        Inscripcion.objects.filter(pk=pk,nonce=nonce).update(envio='Aceptado por transporte' if ok else 'Error de envío')
    finally:
        if cerrar_conexiones:
            connections.close_all()

def enviar(request,r):
    nonce=uuid.uuid4()
    if not Inscripcion.objects.filter(pk=r.pk,estado='Pendiente').update(nonce=nonce,envio='En proceso'):return
    token=signing.dumps([r.pk,str(nonce)],salt='alta')
    url=request.build_absolute_uri('/verificar/')+'#'+token
    if getattr(settings,'ASYNC_EMAIL',False):
        _MAIL_POOL.submit(_despachar_correo,r.pk,nonce,r.correo,url,True)
    else:
        _despachar_correo(r.pk,nonce,r.correo,url,False)

@require_POST
def reenviar(request):
    r=Inscripcion.objects.filter(correo=request.POST.get('correo','').strip().lower(),estado='Pendiente').first()
    if r:enviar(request,r)
    messages.info(request,'Si hay una solicitud pendiente, recibirás otro enlace.')
    return redirect('/')

def verificar(request):
    if request.method=='GET':return render(request,'verificar.html')
    try:
        pk,n=signing.loads(request.POST.get('token',''),salt='alta',max_age=1800)
    except signing.BadSignature:return HttpResponse('Enlace inválido o vencido.',status=400)
    if not Inscripcion.objects.filter(pk=pk,estado='Pendiente',nonce=n).update(verificado=now(),estado='Confirmada',nonce=uuid.uuid4()):
        return HttpResponse('Enlace utilizado o reemplazado.',status=400)
    messages.success(request,'Correo verificado e inscripción confirmada. Iniciá sesión.')
    return redirect('/')

def limite(k,maximo,segundos):
    periodo=int(time.time())//segundos
    clave=digest(k)
    with connection.cursor() as cur:
        cur.execute(
            "INSERT INTO aula_limite (clave, cuenta, periodo) VALUES (%s, 1, %s) "
            "ON CONFLICT (clave) DO UPDATE SET "
            "cuenta = CASE "
            "WHEN aula_limite.periodo <> EXCLUDED.periodo THEN 1 "
            "WHEN aula_limite.cuenta <= %s THEN aula_limite.cuenta + 1 "
            "ELSE aula_limite.cuenta END, "
            "periodo = EXCLUDED.periodo "
            "RETURNING cuenta",
            [clave,periodo,maximo],
        )
        cuenta=cur.fetchone()[0]
    return cuenta<=maximo

def limite_memoria(k,maximo,segundos):
    periodo=int(time.time())//segundos
    clave=f'lim:{periodo}:{digest(k)}'
    if cache.add(clave,1,timeout=segundos+5):
        return True
    try:
        cuenta=cache.incr(clave)
    except ValueError:
        cache.set(clave,1,timeout=segundos+5)
        return True
    return cuenta<=maximo
