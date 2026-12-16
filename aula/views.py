from django import forms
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
from django.contrib.auth.password_validation import validate_password
from .models import Inscripcion,Intento,Resultado,Certificado
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

class Alta(forms.ModelForm):
    franja=forms.ChoiceField(label='Edad',choices=[('','Seleccioná'),('adulto','18 años o más'),('menor','13 a 17 años')])
    def clean_franja(self):
        if self.cleaned_data['franja']!='adulto':
            raise forms.ValidationError('La inscripción de menores queda pendiente de autorización institucional.')
        return 'adulto'

    edad=forms.BooleanField(label='Confirmo que tengo al menos 13 años.')
    acepto=forms.BooleanField(label='Acepto las condiciones de participación y privacidad MC-2026-v1.')
    clave=forms.CharField(widget=forms.PasswordInput,label='Contraseña (mínimo 10 caracteres)',min_length=10,validators=[validate_password])
    class Meta:
        model=Inscripcion
        fields=['nombre','correo','pais','experiencia','franja','publicidad']
        labels={'nombre':'Nombre completo','publicidad':'Quiero recibir información de futuros cursos (opcional)'}
    def clean_correo(self):
        value=self.cleaned_data['correo'].lower()
        if len(value)>150 or User.objects.filter(username__iexact=value).exists():
            raise forms.ValidationError('Revisá el correo o recuperá el acceso.')
        return value
    def registrar(self):
        obj=self.save(commit=False)
        obj.usuario=User(username=obj.correo,email=obj.correo)
        obj.usuario.set_password(self.cleaned_data['clave'])
        obj.estado='Pendiente'
        with transaction.atomic():
            obj.usuario.save()
            obj.save()
        return obj.usuario

class Acceso(AuthenticationForm):
    username=forms.EmailField(label='Correo electrónico')
    def clean_username(self): return self.cleaned_data['username'].lower()

def estado():
    e=Evento.objects.get(pk=1)
    return dict(sala=e.sala,aviso=e.aviso,instrucciones=e.instrucciones,meet=e.meet if e.sala else '',evaluacion=e.evaluacion,labs=list(Laboratorio.objects.filter(publicado=True).order_by('codigo').values_list('codigo',flat=True)))

@login_required(login_url='/')
def vivo(request):
    return JsonResponse(estado())

def guia(request):
    texto='AADS · Simulación sin conexión. Anotá código, decisión y evidencia.\n'
    for k,c in CASOS.items():
        texto+='\n'+k+' · '+c['titulo']+'\n'+'\n'.join(c['datos'])+'\n'
        for q,ops,*_ in c['preguntas']:
            texto+=q+'\n'+' / '.join(ops)+'\n'
    return HttpResponse(texto,content_type='text/plain; charset=utf-8',headers={'Content-Disposition':'attachment; filename=AADS.txt'})

@require_POST
def salir(request):
    logout(request)
    return redirect('/')

def inicio(request):
    evento=Evento.objects.get(pk=1)
    if not request.user.is_authenticated:
        alta='alta' in request.GET and evento.abierto
        form=Alta(request.POST or None) if alta else Acceso(request,request.POST or None)
        if form.is_valid():
            try: usuario=form.registrar() if alta else form.get_user()
            except IntegrityError: form.add_error('correo','Revisá tu correo o recuperá el acceso.')
            else:
                if alta:
                    from .seguridad import enviar
                    enviar(request,usuario.inscripcion)
                    messages.info(request,'Inscripción recibida. Revisá el correo para confirmar o solicitá un reenvío.')
                    return redirect('/')
                if usuario.is_staff or not Inscripcion.objects.filter(usuario=usuario,estado='Confirmada').exists():
                    return HttpResponse('Usá una cuenta de participante activa.',status=403)
                login(request,usuario)

                return redirect('/')
        return render(request,'index.html',dict(form=form,evento=evento,alta=alta))
    if request.user.is_staff: return redirect('/rectoria/')
    registro=get_object_or_404(Inscripcion,usuario=request.user,estado='Confirmada')
    ruta=[]
    for lab in Laboratorio.objects.filter(publicado=True,codigo__in=CASOS).order_by('codigo'):
        c=CASOS[lab.codigo]
        a=Avance.objects.filter(alumno=request.user,laboratorio=lab,version=c['version']).first()
        ruta.append(dict(lab=lab,c=c,paso=a.paso if a else 0,total=len(c['preguntas'])))
    codigo=request.GET.get('lab','')
    actual=next((i for i in ruta if i['lab'].codigo==codigo),None)
    if codigo and not actual:
        messages.warning(request,'Actividad pausada. Elegí otra ficha.')
        return redirect('/')
    pregunta=None
    if actual and actual['paso']<actual['total']:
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
            a,_=Avance.objects.get_or_create(alumno=request.user,laboratorio=actual['lab'],version=actual['c']['version'])
            if not Avance.objects.filter(pk=a.pk,paso=actual['paso']).update(paso=F('paso')+int(ok),intentos=F('intentos')+1,actualizado=now()):
                return HttpResponse(status=409)
            Intento.objects.create(avance=a,paso=actual['paso'],opcion=int(opcion),evidencia=int(evidencia),razon=razon,acierto=ok)
        messages.info(request,'Correcto. '+pregunta[4] if ok else 'Revisá tu decisión. '+pregunta[3])
        return redirect('/?lab='+codigo)
    return render(request,'index.html',dict(estado=estado(),registro=registro,resultado=Resultado.objects.filter(alumno=request.user).first(),evento=evento,ruta=ruta,actual=actual,pregunta=pregunta))

@login_required(login_url='/')
@require_POST
@transaction.atomic
def examen(request):
    get_object_or_404(Inscripcion,usuario=request.user,estado='Confirmada')
    if not Evento.objects.filter(pk=1,evaluacion=True).exists():return HttpResponse(status=403)
    for k,c in CASOS.items():
        if not Avance.objects.filter(alumno=request.user,laboratorio__codigo=k,version=c['version'],paso=len(c['preguntas'])).exists():
            messages.warning(request,'Completá las tres fichas primero.')
            return redirect('/')
    respuestas=[request.POST.get(x) for x in ('a','b','c')]
    if any(x not in ('0','1') for x in respuestas):return HttpResponse(status=400)
    Resultado.objects.get_or_create(alumno=request.user,defaults={'puntos':sum(x==y for x,y in zip(respuestas,'101'))})
    return redirect('/')

def verificar(request,codigo):
    c=get_object_or_404(Certificado,verificacion=codigo)
    return HttpResponse('Revocado' if c.revocado else 'Participación vigente · AADS · 20/12/2026 · '+str(c.pk),content_type='text/plain')
