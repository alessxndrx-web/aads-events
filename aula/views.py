from django import forms
from django.conf import settings
from django.utils.timezone import now
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login, logout
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from django.db import IntegrityError
from django.db.models import F
from django.http import HttpResponse
from .models import Evento,Laboratorio,Avance
from .catalogo import CASOS

from django.db import transaction
from django.contrib.auth.models import User
from .models import Inscripcion,Intento,Resultado,Certificado
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

class SinCupo(Exception):
    pass


class Alta(forms.ModelForm):
    correo=forms.EmailField(required=True,label='Correo electrónico')
    alias=forms.RegexField(r'^[a-zA-Z0-9][a-zA-Z0-9_.-]{2,39}$',required=False,label='Nombre de usuario',help_text='Opcional. De 3 a 40 letras, números, puntos, guiones o guiones bajos.')
    carnet=forms.RegexField(r'^[a-zA-Z0-9][a-zA-Z0-9-]{2,39}$',required=False,label='Carné AADS',help_text='Opcional. Usá tu código AADS, nunca tu cédula.')
    telefono=forms.RegexField(r'^\+?[0-9][0-9 ()-]{5,21}[0-9]$',required=False,label='Número de teléfono (opcional)')

    def clean_alias(self):return self.cleaned_data['alias'].lower() or None
    def clean_carnet(self):return self.cleaned_data['carnet'].lower() or None

    def libres(self):
        ids=[x for x in (self.cleaned_data.get('alias'),self.cleaned_data.get('carnet')) if x]
        from django.db.models import Q
        return len(set(ids))==len(ids) and not Inscripcion.objects.filter(Q(alias__in=ids)|Q(carnet__in=ids)).exists()

    def clean(self):
        values=super().clean()
        if not self.libres():raise forms.ValidationError('El usuario o el carné ya está en uso. Si tenés cuenta, iniciá sesión.')
        return values

    franja=forms.ChoiceField(label='Edad',choices=[('','Seleccioná'),('adulto','18 años o más'),('menor','13 a 17 años')])
    def clean_franja(self):
        if self.cleaned_data['franja']!='adulto':
            raise forms.ValidationError('La inscripción de menores queda pendiente de autorización institucional.')
        return 'adulto'

    edad=forms.BooleanField(label='Confirmo que tengo al menos 18 años.')
    acepto=forms.BooleanField(label='Acepto las condiciones de participación y privacidad MC-2026-v1.')
    class Meta:
        model=Inscripcion
        fields=['nombre','alias','correo','carnet','telefono','pais','experiencia','franja','publicidad']
        labels={'nombre':'Nombre completo','publicidad':'Quiero recibir información de futuros cursos (opcional)'}
    def clean_correo(self):
        value=self.cleaned_data['correo'].lower()
        from django.conf import settings
        if settings.PRODUCTION and value.endswith(('.invalid','.test','.localhost')):
            raise forms.ValidationError('Usá un correo real.')
        if settings.STAGING and not value.endswith('@example.invalid') and value!=settings.TEST_MAILBOX:
            raise forms.ValidationError('Solo direcciones sintéticas @example.invalid en esta vista previa.')
        if len(value)>150 or User.objects.filter(username__iexact=value).exists():
            raise forms.ValidationError('Revisá el correo o recuperá el acceso.')
        return value
    @transaction.atomic
    def registrar(self,request):
        evento=Evento.objects.select_for_update().filter(pk=1,abierto=True,fase__in=["activo","preparacion"]).first()
        if settings.MAIL_CLOSED or not evento:
            raise IntegrityError("Registro cerrado")
        # Todas las altas toman primero el bloqueo del único evento.
        # Reservar incluso suspendidas y canceladas evita exceder al reactivar.
        limite=settings.ADMISSION_LIMIT if evento.cupo is None else min(evento.cupo,settings.ADMISSION_LIMIT)
        if Inscripcion.objects.count()>=limite:
            raise SinCupo
        if not self.libres():raise IntegrityError('Identificador ocupado')
        obj=self.save(commit=False)
        obj.usuario=User(username=obj.correo,email=obj.correo)
        obj.usuario.set_unusable_password()
        obj.estado='Pendiente'
        with transaction.atomic():
            obj.usuario.save()
            obj.save()
        from .seguridad import enviar
        return enviar(request,obj,dispatch=False)

class Acceso(AuthenticationForm):
    username=forms.CharField(label='Usuario, correo o carné',max_length=150)
    def clean_username(self):
        value=self.cleaned_data['username'].lower()
        if '@' in value:return value
        from django.db.models import Q
        return Inscripcion.objects.filter(Q(alias=value)|Q(carnet=value)).values_list('usuario__username',flat=True).first() or value


def disponibilidad(e):
    if settings.MAIL_CLOSED:
        e.abierto=False
    if not e.meet:
        e.sala=False
    if e.fase!='activo':
        e.sala=e.evaluacion=False
    if e.fase in ('lectura','cerrado'):
        e.abierto=False
    return e


def estado(evento=None,labs=None):
    e=evento or Evento.objects.get(pk=1)
    codigos=[lab.codigo for lab in labs] if labs is not None else list(Laboratorio.objects.filter(publicado=True).order_by('codigo').values_list('codigo',flat=True))
    disponibilidad(e)
    if e.fase not in ('activo','lectura'):
        codigos=[]
    return dict(fase=e.fase,sala=e.sala,aviso=e.aviso,instrucciones=e.instrucciones,meet=e.meet if e.sala else '',evaluacion=e.evaluacion,labs=codigos)

@login_required(login_url='/')
def vivo(request):
    return JsonResponse(estado())

@login_required(login_url='/?acceso')
def guia(request):
    if request.user.is_staff:
        from .models import Factor
        if not request.user.is_superuser or not Factor.objects.filter(usuario=request.user,version=request.session.get('factor')).exists():
            return HttpResponse(status=403)
    elif not Evento.objects.filter(pk=1,fase__in=['activo','lectura']).exists():
        return HttpResponse(status=403)
    disponibles=set(Laboratorio.objects.filter(publicado=True).values_list('codigo',flat=True))
    texto='AADS · Simulación sin conexión. Anotá código, decisión y evidencia.\n'
    for k,c in CASOS.items():
        if k not in disponibles:continue
        texto+='\n'+k+' · '+c['titulo']+'\n'+c['objetivo']+'\n'+c['glosario']+'\n'+'\n'.join(c['datos'])+'\n'
        for q,ops,*_ in c['preguntas']:
            texto+=q+'\n'+' / '.join(ops)+'\n'
    return HttpResponse(texto,content_type='text/plain; charset=utf-8',headers={'Content-Disposition':'attachment; filename=AADS.txt'})

@require_POST
def salir(request):
    logout(request)
    return redirect('/')

def inicio(request):
    evento=disponibilidad(Evento.objects.get(pk=1))
    if not request.user.is_authenticated:
        alta='alta' in request.GET and evento.abierto
        form=Alta(request.POST or None) if alta else Acceso(request,request.POST or None)
        if form.is_valid():
            try: usuario=form.registrar(request) if alta else form.get_user()
            except SinCupo: form.add_error(None,'Se alcanzó el límite de inscripciones.')
            except IntegrityError: form.add_error('correo','Revisá tu correo o recuperá el acceso.')
            else:
                if alta:
                    if settings.EMAIL_DISPATCH_MODE=='sync':
                        from .seguridad import _ejecutar_trabajo_reclamado
                        _ejecutar_trabajo_reclamado(usuario.pk)
                    messages.info(request,'Inscripción recibida. Revisá el correo para confirmar o solicitá un reenvío.')
                    return redirect('/')
                if usuario.is_staff or not Inscripcion.objects.filter(usuario=usuario,estado='Confirmada').exists():
                    return HttpResponse('Usá una cuenta de participante activa.',status=403)
                login(request,usuario)

                return redirect('/')
        return render(request,'index.html',dict(form=form,evento=evento,alta=alta))
    if request.user.is_staff: return redirect('/rectoria/')
    registro=getattr(request,'_inscripcion',None) or get_object_or_404(Inscripcion,usuario=request.user,estado='Confirmada')
    if settings.MC20 and 'certificado' not in request.GET and 'lab' not in request.GET:
        from .mc import campus
        return campus(request,evento,registro)
    labs=list(Laboratorio.objects.order_by('codigo'))
    labs_publicados=[lab for lab in labs if lab.publicado and evento.fase in ('activo','lectura')]
    requeridos=[(lab,CASOS[lab.codigo]) for lab in labs if lab.codigo in CASOS]
    avances={(a.laboratorio_id,a.version):a.paso for a in Avance.objects.filter(alumno=request.user)}
    etapas = [dict(lab=lab, titulo=c['titulo'], objetivo=c['objetivo'],
                   paso=avances.get((lab.pk,c['version']),0), total=len(c['preguntas']),
                   publicada=lab in labs_publicados) for lab,c in requeridos]
    ruta=[]
    for lab in labs_publicados:
        c=CASOS.get(lab.codigo)
        if not c:continue
        ruta.append(dict(lab=lab,c=c,paso=avances.get((lab.pk,c['version']),0),total=len(c['preguntas'])))
    codigo=request.GET.get('lab','')
    actual=next((i for i in ruta if i['lab'].codigo==codigo),None)
    if codigo and not actual:
        if request.method=='POST':
            return HttpResponse('Actividad pausada. No se guardó la respuesta. Volvé atrás y reintentá cuando se reanude.',status=409)
        messages.warning(request,'Actividad pausada. Elegí otra ficha.')
        return redirect('/')
    pregunta=None
    if evento.fase=="activo" and actual and actual['paso']<actual['total']:
        pregunta=actual['c']['preguntas'][actual['paso']]
    if request.method=='POST':
        if not pregunta or request.POST.get('paso')!=str(actual['paso']): return HttpResponse(status=409)
        opcion=request.POST.get('opcion')
        if opcion not in map(str,range(len(pregunta[1]))): return HttpResponse(status=400)
        evidencia=request.POST.get('fuente','')
        razon=request.POST.get('razon','').strip()
        if evidencia not in map(str,range(len(actual['c']['datos']))) or not 12<=len(razon)<=500:
            return HttpResponse('Elegí una fuente y justificá tu conclusión en 12 a 500 caracteres.',status=400)
        ok=int(opcion)==pregunta[2] and int(evidencia) in actual['c']['fuentes'][actual['paso']]
        with transaction.atomic():
            # La pausa y la suspensión se serializan con la escritura.
            if not Evento.objects.select_for_update().filter(pk=1,fase='activo').first():
                return HttpResponse('La práctica no está activa.',status=409)
            if not Laboratorio.objects.select_for_update().filter(pk=actual['lab'].pk,publicado=True).first():
                return HttpResponse('Actividad pausada. Conservá tu respuesta.',status=409)
            if not Inscripcion.objects.select_for_update().filter(usuario=request.user,estado='Confirmada').first():
                return HttpResponse(status=403)
            a,_=Avance.objects.get_or_create(alumno=request.user,laboratorio=actual['lab'],version=actual['c']['version'])
            if not Avance.objects.filter(pk=a.pk,paso=actual['paso']).update(paso=F('paso')+int(ok),intentos=F('intentos')+1,actualizado=now()):
                return HttpResponse(status=409)
            Intento.objects.create(avance=a,paso=actual['paso'],opcion=int(opcion),evidencia=int(evidencia),razon=razon,acierto=ok)
        messages.info(request,'Correcto. '+pregunta[4] if ok else 'Revisá tu decisión. '+pregunta[3])
        return redirect('/?lab='+codigo)
    return render(request,'index.html',dict(elegible=all(
        avances.get((lab.pk,c['version']),0)>=len(c['preguntas'])
        for lab,c in requeridos
    ) and len(requeridos)==len(CASOS),siguiente=next((i for i in ruta if i['paso']<i['total']),None),etapas=etapas,hechos=sum(i['paso'] for i in etapas),pasos=sum(i['total'] for i in etapas),estado=estado(evento=evento,labs=labs_publicados),registro=registro,resultado=Resultado.objects.filter(alumno=request.user).first(),evento=evento,ruta=ruta,actual=actual,pregunta=pregunta))

@login_required(login_url='/')
@require_POST
@transaction.atomic
def examen(request):
    if settings.MC20:return HttpResponse(status=403)
    if not getattr(request,'_inscripcion',None):
        get_object_or_404(Inscripcion,usuario=request.user,estado='Confirmada')
    if not Evento.objects.select_for_update().filter(pk=1,evaluacion=True,fase='activo').first():
        return HttpResponse(status=403)
    if not Inscripcion.objects.select_for_update().filter(usuario=request.user,estado='Confirmada').first():
        return HttpResponse(status=403)
    completos={(a.laboratorio.codigo,a.version):a.paso for a in Avance.objects.filter(alumno=request.user).select_related('laboratorio')}
    for k,c in CASOS.items():
        if completos.get((k,c['version']),0)<len(c['preguntas']):
            messages.warning(request,'Completá las tres fichas primero.')
            return redirect('/')
    respuestas=[request.POST.get(x) for x in ('a','b','c')]
    if any(x not in ('0','1') for x in respuestas):return HttpResponse(status=400)
    Resultado.objects.get_or_create(alumno=request.user,defaults={'puntos':sum(x==y for x,y in zip(respuestas,'101'))})
    return redirect('/')

def verificar(request,codigo):
    c=get_object_or_404(Certificado,verificacion=codigo)
    return render(request,'validar.html',{'certificado':c})


from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.views.decorators.debug import sensitive_post_parameters
from django.core.exceptions import PermissionDenied

class Manual(Alta):
    clave=forms.CharField(label='Contraseña temporal',min_length=12,max_length=128,widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))
    repetir=forms.CharField(label='Repetir contraseña',widget=forms.PasswordInput(attrs={'autocomplete':'new-password'}))
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.fields['alias'].required=True
        self.fields['carnet'].required=True
        self.fields['edad'].label='Comprobé que la persona tiene al menos 18 años.'
        self.fields['acepto'].label='Verifiqué su correo e identidad y cuento con su aceptación de las condiciones y privacidad.'
        self.fields.pop('publicidad')
    def clean(self):
        values=super().clean()
        if values.get('clave')!=values.get('repetir'):self.add_error('repetir','Las contraseñas no coinciden.')
        if values.get('clave'):validate_password(values['clave'],User(username=values.get('alias',''),email=values.get('correo','')))
        return values

@sensitive_post_parameters()
def alta_manual(request):
    if not request.user.is_superuser:raise PermissionDenied
    form=Manual(request.POST or None)
    if request.method=='POST' and form.is_valid():
        obj=form.save(commit=False)
        user=User(username=obj.correo,email=obj.correo)
        user.set_password(form.cleaned_data['clave'])
        try:
            with transaction.atomic():
                e=Evento.objects.select_for_update().get(pk=1)
                cap=min(e.cupo,settings.ADMISSION_LIMIT) if e.cupo is not None else settings.ADMISSION_LIMIT
                if e.fase not in ('preparacion','activo') or Inscripcion.objects.count()>=cap:
                    raise SinCupo
                if not form.libres():raise IntegrityError
                user.save()
                obj.usuario=user
                obj.estado='Confirmada'
                obj.temporal=True
                obj.verificado=now()
                obj.envio='Alta manual'
                obj.save()
                from django.contrib import admin
                admin.site._registry[Inscripcion].log_addition(request,obj,'Alta manual con cambio obligatorio de clave')
        except SinCupo:form.add_error(None,'Sin cupo o evento finalizado.')
        except IntegrityError:form.add_error(None,'Usuario, correo o carné ocupado.')
        else:
            messages.success(request,'Cuenta creada. Entregá la clave temporal por un canal privado. No se envió correo.')
            return redirect('/rectoria/aula/inscripcion/')
    return render(request,'credenciales.html',dict(form=form,manual=True))

class RenovarProvisional(SetPasswordForm):
    edad=forms.BooleanField(label='Confirmo que tengo al menos 18 años.')
    acepto=forms.BooleanField(label='Acepto las condiciones de participación y privacidad MC-2026-v1.')


@sensitive_post_parameters()
def renovar(request):
    ins=getattr(request,'_inscripcion',None)
    if not ins or not ins.temporal:return redirect('/')
    provisional=ins.correo is None
    form=(RenovarProvisional if provisional else SetPasswordForm)(request.user,request.POST or None)
    if request.method=='POST' and form.is_valid():
        if request.user.check_password(form.cleaned_data['new_password1']):
            form.add_error('new_password1','Elegí una contraseña diferente de la temporal.')
        else:
            with transaction.atomic():
                values={'temporal':False}
                if provisional:
                    values.update(franja='adulto',condiciones='MC-2026-v1')
                if not Inscripcion.objects.filter(pk=ins.pk,temporal=True,estado='Confirmada').update(**values):
                    return HttpResponse(status=409)
                # El rol de ejecución solo puede modificar campos de credenciales.
                user=form.save(commit=False)
                user.save(update_fields=['password'])
            update_session_auth_hash(request,user)
            return redirect('/')
    return render(request,'credenciales.html',dict(form=form,provisional=provisional))


class PrealtaLote(forms.Form):
    nombres=forms.CharField(label='Nombres completos, uno por línea',max_length=5000,
        widget=forms.Textarea(attrs={'rows':14,'required':True}))
    def clean_nombres(self):
        names=[n.strip() for n in self.cleaned_data['nombres'].splitlines() if n.strip()]
        if not 1<=len(names)<=40 or any(len(n)>120 or not any(ch.isalpha() for ch in n) for n in names):
            raise forms.ValidationError('Ingresá entre 1 y 40 nombres válidos (máximo 120 caracteres).')
        if len({n.casefold() for n in names})!=len(names):
            raise forms.ValidationError('La lista contiene nombres repetidos.')
        return names


@sensitive_post_parameters()
def prealta_lote(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    form=PrealtaLote(request.POST or None)
    if request.method=='POST' and form.is_valid():
        import secrets
        from django.contrib import admin
        from django.db.models import Q
        from django.utils.text import slugify
        names=form.cleaned_data['nombres']
        lines=['AADS — ACCESOS PROVISIONALES — SOLO RECTORÍA',
            'https://aads-events-production.vercel.app/?acceso',
            'Entregá a cada participante solo su usuario y clave. No compartas el listado completo.',
            'Primer acceso: confirmación de edad, aceptación de condiciones y cambio obligatorio de clave.',
            'Correo pendiente de verificación; no hay recuperación por correo todavía.','']
        try:
            with transaction.atomic():
                e=Evento.objects.select_for_update().get(pk=1)
                cap=min(e.cupo,settings.ADMISSION_LIMIT) if e.cupo is not None else settings.ADMISSION_LIMIT
                if e.fase not in ('preparacion','activo') or Inscripcion.objects.count()+len(names)>cap:
                    raise SinCupo
                if any(Inscripcion.objects.filter(nombre__iexact=n).exists() for n in names):
                    raise IntegrityError('Nombre ya matriculado')
                for name in names:
                    parts=slugify(name).split('-')
                    base='.'.join([parts[0],parts[-1]]) if len(parts)>1 else parts[0] if parts else 'alumno'
                    base=(base or 'alumno')[:32]
                    alias=base
                    idx=1
                    while User.objects.filter(username__iexact=alias).exists() or Inscripcion.objects.filter(Q(alias=alias)|Q(carnet=alias)).exists():
                        idx+=1
                        alias=f'{base}.{idx}'
                    key=secrets.token_urlsafe(18)
                    user=User.objects.create_user(username=alias,password=key)
                    obj=Inscripcion.objects.create(usuario=user,nombre=name,alias=alias,
                        correo=None,pais='',experiencia='',franja='sin_dato',condiciones='',
                        estado='Confirmada',temporal=True,verificado=None,envio='Prealta sin correo')
                    admin.site._registry[Inscripcion].log_addition(request,obj,'Prealta sin correo; consentimiento y cambio de clave pendientes')
                    lines.extend([name,'Usuario: '+alias,'Contraseña temporal: '+key,''])
        except SinCupo:
            form.add_error(None,'Sin cupo suficiente o evento finalizado. No se creó ninguna cuenta.')
        except IntegrityError:
            form.add_error(None,'Hay un nombre ya matriculado o identificador ocupado. No se creó ninguna cuenta.')
        else:
            return HttpResponse('\n'.join(lines),content_type='text/plain; charset=utf-8',
                headers={'Content-Disposition':'attachment; filename=AADS_Accesos_Provisionales.txt','Cache-Control':'private, no-store'})
    return render(request,'prealta_lote.html',dict(form=form))
