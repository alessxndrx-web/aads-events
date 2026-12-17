import base64,hashlib,secrets,time,uuid
from datetime import timedelta
import pyotp
from cryptography.fernet import Fernet,InvalidToken
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.models import LogEntry,CHANGE
from django.core import signing
from django.core.cache import cache
from django.core.mail import send_mail
from django.db import connection,transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import redirect,render
from django.utils.crypto import salted_hmac
from django.utils.timezone import now
from django.views.decorators.http import require_POST,require_http_methods
from .models import CorreoSaliente,Factor,Inscripcion,Limite

OUTBOX_TTL_SECONDS=1800
OUTBOX_STALE_CLAIM_SECONDS=120
OUTBOX_BASE_BACKOFF_SECONDS=30
OUTBOX_MAX_BACKOFF_SECONDS=600

def llave():
    return Fernet(settings.MFA_KEY if settings.LIVE else base64.urlsafe_b64encode(hashlib.sha256(settings.SECRET_KEY.encode()).digest()))

def digest(valor):
    return salted_hmac('events-v2',str(valor),algorithm='sha256').hexdigest()

def reserva(code):
    # Enrolamiento separado de las claves de sesión y de firma de enlaces.
    if settings.LIVE:
        return salted_hmac('aads-recovery-v1',code,secret=settings.MFA_KEY,algorithm='sha256').hexdigest()
    return digest(code)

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
        Factor.objects.create(usuario=u,secreto=llave().encrypt(seed.encode()),reservas=list(map(reserva,codes)))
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
                valido=None
                try:
                    totp=pyotp.TOTP(llave().decrypt(bytes(f.secreto)).decode())
                    valido=next((x for x in [slot,slot-1,slot+1] if x>f.ultimo and secrets.compare_digest(totp.at(x*30).encode(),code.encode())),None)
                except InvalidToken:
                    auditar(u,'Error de descifrado MFA')
                recovery=reserva(code)
                match_reserva=next((x for x in f.reservas if secrets.compare_digest(x,recovery)),None)
                if valido is not None or match_reserva is not None:
                    if valido is not None:f.ultimo=valido
                    else:f.reservas.remove(match_reserva)
                    f.save(update_fields=['ultimo','reservas'])
                    request.session.cycle_key()
                    request.session['factor']=str(f.version)
                    request.session.set_expiry(3600)
                    auditar(u,'TOTP válido' if valido is not None else 'Reserva consumida')
                    return redirect('/rectoria/')
            auditar(u,'Segundo factor rechazado')
            messages.error(request,'Código inválido, usado o sin configurar.')
    return render(request,'factor.html')

def _recuperar_trabajos_atorados():
    corte=now()-timedelta(seconds=OUTBOX_STALE_CLAIM_SECONDS)
    return CorreoSaliente.objects.filter(estado='Enviando',actualizado__lte=corte).update(estado='Pendiente',actualizado=now())

def _ejecutar_trabajo_reclamado(job_id):
    ahora=now()
    with transaction.atomic():
        qs=CorreoSaliente.objects.select_for_update().select_related('inscripcion')
        job=qs.filter(pk=job_id).first()
        if not job or job.estado!='Pendiente' or (job.siguiente_intento>ahora and job.expira_en>ahora):
            return 'ignorado'
        if job.expira_en<=ahora:
            job.cuerpo=''
            job.estado='Expirado'
            job.ultimo_error='Ventana de 30 minutos vencida antes del envío.'
            job.save(update_fields=['estado','ultimo_error','actualizado','cuerpo'])
            Inscripcion.objects.filter(pk=job.inscripcion_id,nonce=job.nonce,estado='Pendiente').update(envio='Expirado')
            return 'expirado'
        target='Confirmada' if job.tipo=='clave' else 'Pendiente'
        if job.inscripcion.estado!=target or job.inscripcion.nonce!=job.nonce:
            job.estado='Obsoleto'
            job.cuerpo=''
            job.save(update_fields=['estado','actualizado','cuerpo'])
            return 'obsoleto'
        if settings.STAGING and job.destinatario!=settings.TEST_MAILBOX:
            return 'ignorado'
        if job.intentos>=job.max_intentos:
            job.estado='Fallido'
            job.ultimo_error='Límite de intentos tras interrupción'
            job.cuerpo=''
            job.save(update_fields=['estado','ultimo_error','cuerpo','actualizado'])
            if job.tipo=='alta':
                Inscripcion.objects.filter(pk=job.inscripcion_id,nonce=job.nonce).update(envio='Error de envío')
            return 'fallido'
        job.estado='Enviando'
        job.intentos+=1
        job.save(update_fields=['estado','intentos','actualizado'])
        claim=job.actualizado
        asunto,cuerpo,destinatario,ins_id,nonce=job.asunto,job.cuerpo,job.destinatario,job.inscripcion_id,job.nonce

    err=''
    try:
        ok=bool(send_mail(asunto,cuerpo,settings.DEFAULT_FROM_EMAIL,[destinatario]))
        if not ok:
            err='El transporte devolvió 0 mensajes aceptados.'
    except Exception as exc:
        ok=False
        err=type(exc).__name__

    ahora2=now()
    with transaction.atomic():
        job=CorreoSaliente.objects.select_for_update().select_related('inscripcion').filter(pk=job_id).first()
        if not job or job.estado!='Enviando' or job.actualizado!=claim:
            return 'ignorado'
        if ok:
            job.estado='Aceptado'
            job.cuerpo=''
            job.ultimo_error=''
            job.save(update_fields=['estado','intentos','ultimo_error','actualizado','cuerpo'])
            Inscripcion.objects.filter(pk=ins_id,nonce=nonce,estado='Pendiente').update(envio='Aceptado por transporte')
            return 'aceptado'
        job.ultimo_error=err
        backoff=min(OUTBOX_BASE_BACKOFF_SECONDS*(2**(job.intentos-1)),OUTBOX_MAX_BACKOFF_SECONDS)
        prox=ahora2+timedelta(seconds=backoff)
        if job.intentos>=job.max_intentos or prox>=job.expira_en:
            job.estado='Fallido'
            job.cuerpo=''
        else:
            job.estado='Pendiente'
            job.siguiente_intento=prox
        job.save(update_fields=['estado','intentos','ultimo_error','siguiente_intento','actualizado','cuerpo'])
        Inscripcion.objects.filter(pk=ins_id,nonce=nonce,estado='Pendiente').update(envio='Error de envío')
        return 'fallido' if job.estado=='Fallido' else 'reintento'

def procesar_outbox(limite_lote=50):
    limite_lote=max(0,min(50,limite_lote))
    _recuperar_trabajos_atorados()
    ahora=now()
    resumen={'aceptado':0,'reintento':0,'fallido':0,'obsoleto':0,'expirado':0}
    # Cada entrega reclama su propia fila. No reservar lotes durante la espera SMTP.
    jobs=CorreoSaliente.objects.filter(estado='Pendiente').filter(
        Q(siguiente_intento__lte=ahora) | Q(expira_en__lte=ahora))
    if settings.STAGING:
        jobs=jobs.filter(Q(destinatario=settings.TEST_MAILBOX) | Q(expira_en__lte=ahora))
    ids=list(jobs.order_by('siguiente_intento','pk').values_list('pk',flat=True)[:limite_lote])
    for jid in ids:
        st=_ejecutar_trabajo_reclamado(jid)
        if st in resumen:
            resumen[st]+=1
    return resumen

def enviar(request,r,*,dispatch=True):
    ahora=now()
    nonce=uuid.uuid4()
    with transaction.atomic():
        ins=Inscripcion.objects.select_for_update().filter(pk=r.pk,estado='Pendiente').first()
        if not ins:
            return None
        ins.nonce=nonce
        ins.envio='En cola'
        ins.save(update_fields=['nonce','envio'])
        CorreoSaliente.objects.filter(inscripcion=ins,estado__in=['Pendiente','Enviando']).update(estado='Obsoleto',cuerpo='',actualizado=ahora)
        token=signing.dumps([ins.pk,str(nonce)],salt='alta')
        url=request.build_absolute_uri('/verificar/')+'#'+token
        job=CorreoSaliente.objects.create(
            idempotencia=nonce,
            inscripcion=ins,
            nonce=nonce,
            destinatario=ins.correo,
            asunto='Confirmá tu inscripción AADS',
            cuerpo='Enlace de un solo uso por 30 minutos. Si no pediste esta inscripción, ignorá este mensaje. '+url,
            estado='Pendiente',
            max_intentos=int(getattr(settings,'EMAIL_OUTBOX_MAX_RETRIES',5)),
            siguiente_intento=ahora,
            expira_en=ahora+timedelta(seconds=OUTBOX_TTL_SECONDS),
        )
    if dispatch and getattr(settings,'EMAIL_DISPATCH_MODE','sync')=='sync':
        _ejecutar_trabajo_reclamado(job.pk)
    return job

@require_POST
def reenviar(request):
    r=Inscripcion.objects.filter(correo=request.POST.get('correo','').strip().lower(),estado='Pendiente').first()
    if r:enviar(request,r)
    messages.info(request,'Si hay una solicitud pendiente, recibirás otro enlace.')
    return redirect('/')

@require_http_methods(['GET','POST'])
def verificar(request):
    if request.method=='GET':return render(request,'verificar.html')
    try:
        pk,n=signing.loads(request.POST.get('token',''),salt='alta',max_age=1800)
    except signing.BadSignature:return HttpResponse('Enlace inválido o vencido.',status=400)
    from django.contrib.auth.forms import SetPasswordForm
    ins=Inscripcion.objects.select_related('usuario').filter(pk=pk,estado='Pendiente',nonce=n,usuario__is_staff=False,usuario__is_superuser=False).first()
    if not ins:
        return HttpResponse('Enlace utilizado o reemplazado.',status=400)
    form=SetPasswordForm(ins.usuario,request.POST)
    if not form.is_valid():
        return render(request,'verificar.html',{'form':form,'token':request.POST['token']},status=400)
    # Argon2 fuera de la transacción. Sólo el ganador del cambio de nonce guarda.
    user=form.save(commit=False)
    with transaction.atomic():
        updated=Inscripcion.objects.filter(pk=pk,estado='Pendiente',nonce=n).update(verificado=now(),estado='Confirmada',nonce=uuid.uuid4())
        if not updated:
            return HttpResponse('Enlace utilizado o reemplazado.',status=400)
        user.save(update_fields=['password'])
        CorreoSaliente.objects.filter(inscripcion_id=pk,estado__in=['Pendiente','Enviando']).update(estado='Obsoleto',cuerpo='',actualizado=now())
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


def limpiar_limites(antiguedad_segundos=3600):
    ahora=int(time.time())
    corte_60=(ahora-antiguedad_segundos)//60
    corte_900=(ahora-max(antiguedad_segundos,1800))//900
    eliminados,_=Limite.objects.filter(
        Q(periodo__lt=corte_900)|Q(periodo__gt=10_000_000,periodo__lt=corte_60)
    ).delete()
    return eliminados


def cupo_estado(cuenta):
    # Bloques de cinco consultas por instancia. El presupuesto compartido
    # concede como máximo seis bloques por identidad y minuto.
    period=int(time.time())//60
    key=f'poll:{period}:{digest(cuenta)}'
    if cache.add(key,1,timeout=65):
        number=1
    else:
        try:
            number=cache.incr(key)
        except ValueError:
            return False
    slot=(number-1)//5
    marker=f'{key}:{slot}'
    if (number-1)%5==0 and limite(('poll-block',cuenta),6,60):
        cache.set(marker,True,timeout=65)
    return bool(cache.get(marker))
