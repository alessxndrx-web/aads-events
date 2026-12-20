from django.contrib import admin
from .models import Evento, Laboratorio, Avance
admin.site.site_header = 'AADS · Rectoría'
class Fijo(admin.ModelAdmin):
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False
admin.site.register(Evento,Fijo)
@admin.register(Laboratorio)
class Labs(Fijo):
    readonly_fields = ('codigo',)
    list_display = ('codigo','publicado')
@admin.register(Avance)
class Resultados(Fijo):
    list_display = ('alumno','laboratorio','paso','intentos','actualizado')
    list_filter = ('laboratorio','paso')
    def has_change_permission(self, request, obj=None): return False


from .models import Inscripcion,Intento,Incidencia,Certificado,Resultado
from .catalogo import CASOS
from django.db.models import Count
from django.http import HttpResponse
from django.db import transaction
from django.shortcuts import redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.shortcuts import render
from django.utils.timezone import now
from datetime import timedelta
from django.contrib.auth.models import User
from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied
import csv

@admin.action(description='Exportar inscripciones CSV',permissions=['view'])
def exportar(modeladmin,request,qs):
    if not request.user.is_superuser:raise PermissionDenied
    res=HttpResponse(content_type='text/csv; charset=utf-8',headers={'Content-Disposition':'attachment; filename=inscripciones.csv'})
    w=csv.writer(res)
    fields=['codigo','nombre','correo','pais','experiencia','estado','fecha','asistencia','publicidad','condiciones']
    from django.conf import settings
    from .models import Cuaderno
    from .programa import VERSION,CAMPUS_ORDER,CAMPUS_TOTAL
    extra=[f'actividades_sobre_{CAMPUS_TOTAL}','desafio','puntos_sobre_6','fecha_evaluacion'] if settings.MC20 else []
    w.writerow(fields+['puntos_sobre_3','laboratorios_completos']+extra)
    resumen20={}
    if settings.MC20:
        for uid,code,paso,enviado,puntos,review in Cuaderno.objects.filter(
            avance__alumno_id__in=qs.values('usuario_id'),avance__version=VERSION,avance__laboratorio__modulo__codigo__in=CAMPUS_ORDER
        ).values_list('avance__alumno_id','avance__laboratorio__modulo__codigo','avance__paso','enviado','puntos','valoracion'):
            stats=resumen20.setdefault(uid,[0,'Sin entrega','',''])
            stats[0]+=paso
            if code=='D' and enviado:stats[1]='Revisado' if review else 'Por revisar'
            if code=='EV' and enviado:stats[2:]=[puntos,enviado.isoformat()]
    resultados=dict(Resultado.objects.values_list('alumno_id','puntos'))
    completos={}
    for avance in Avance.objects.select_related('laboratorio'):
        caso=CASOS.get(avance.laboratorio.codigo)
        if caso and avance.version==caso['version'] and avance.paso==len(caso['preguntas']):
            completos[avance.alumno_id]=completos.get(avance.alumno_id,0)+1
    for uid,*row in qs.values_list('usuario_id',*fields):
        row.extend([resultados.get(uid,''),completos.get(uid,0)])
        if extra:row.extend(resumen20.get(uid,[0,"Sin entrega","",""]))
        w.writerow([("'" if str(v).lstrip().startswith(('=','+','-','@')) else '')+str(v) for v in row])
    for obj in qs:modeladmin.log_change(request,obj,'Exportación CSV')
    return res

@admin.action(description='Emitir participación a asistentes confirmados',permissions=['change'])
def emitir(modeladmin,request,qs):
    if not request.user.is_superuser:raise PermissionDenied
    from django.conf import settings
    eligible=qs.filter(asistencia=True,estado='Confirmada')
    if settings.MC20:
        from .models import Cuaderno
        from .programa import VERSION
        entregas=Cuaderno.objects.filter(avance__version=VERSION,avance__laboratorio__modulo__codigo='D',enviado__isnull=False)
        eligible=eligible.filter(usuario_id__in=entregas.values('avance__alumno_id'))
    for r in eligible:
        c,nuevo=Certificado.objects.get_or_create(registro=r,defaults=dict(nombre=r.nombre))
        if nuevo:modeladmin.log_change(request,r,'Participación emitida '+str(c.pk))

@admin.register(Inscripcion)
class Inscripciones(Fijo):
    list_display=('nombre','alias','carnet','telefono','pais','estado','asistencia','fecha')
    search_fields=('nombre','correo','codigo','alias','carnet','telefono')
    list_filter=('estado','pais','asistencia')
    readonly_fields=('usuario','alias','carnet','telefono','nombre','correo','pais','experiencia','publicidad','condiciones','codigo','fecha','verificado','envio','franja')
    actions=[exportar,emitir]
    def formfield_for_dbfield(self,db_field,request,**kwargs):
        if db_field.name=='asistencia':
            kwargs['help_text']='MC 2.0 · Marcá solo cuando hayas comprobado los dos controles de asistencia.'
        return super().formfield_for_dbfield(db_field,request,**kwargs)
    def get_readonly_fields(self,request,obj=None):
        fields=super().get_readonly_fields(request,obj)
        return fields+('estado',) if obj and obj.correo is not None and not obj.verificado else fields
    def save_model(self,request,obj,form,change):
        super().save_model(request,obj,form,change)
        if obj.estado!='Confirmada':
            for s in Session.objects.filter(expire_date__gt=now()).iterator():
                if s.get_decoded().get('_auth_user_id')==str(obj.usuario_id):s.delete()

@admin.register(Certificado)
class Emisiones(Fijo):
    list_display=('registro','emitido','revocado')
    readonly_fields=('registro','nombre','verificacion','emitido')

class Lectura(Fijo):
    def has_change_permission(self,request,obj=None):return False
admin.site.register(Incidencia)
admin.site.register(Intento,Lectura)
admin.site.register(Resultado,Lectura)

@require_POST
@transaction.atomic
def operar(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    event=Evento.objects.select_for_update().get(pk=1)
    from django.conf import settings
    if settings.MAIL_CLOSED and request.POST.get('accion')=='abrir_abierto':
        return HttpResponse('Correo desactivado',status=409)
    action=request.POST.get('accion')
    target=event
    if action in ('publicar','pausar'):
        code=request.POST.get('codigo')
        if code not in CASOS or event.fase!='activo':
            return HttpResponse(status=409)
        target=Laboratorio.objects.select_for_update().get(codigo=code)
        target.publicado=action=='publicar'
        fields=['publicado']
    elif action in ('lectura','cerrado','preparacion','activo'):
        event.fase=action
        event.evaluacion=False
        event.sala=False
        if action in ('lectura','cerrado'):
            event.abierto=False
        fields=['fase','evaluacion','sala','abierto']
    elif action in ('abrir_sala','cerrar_sala','abrir_evaluacion','cerrar_evaluacion','abrir_abierto','cerrar_abierto'):
        verb,field=action.split('_')
        if verb=='abrir' and event.fase!='activo' and not (field=='abierto' and event.fase=='preparacion'):
            return HttpResponse(status=409)
        if action=='abrir_sala' and not event.meet:
            messages.warning(request,'Configurá el enlace de Meet antes de abrir.')
            return redirect('/control/')
        setattr(event,field,verb=='abrir')
        fields=[field]
    else:
        return HttpResponse(status=400)
    target.save(update_fields=fields)
    admin.site._registry[type(target)].log_change(request,target,action)
    messages.success(request,'Cambio registrado en rectoría.')
    return redirect('/control/')


def resumen(request):
    if not request.user.is_superuser:raise PermissionDenied
    from django.conf import settings
    release={}
    if settings.VERCEL:
        from portal.revision import RELEASE
        release=RELEASE
    qs=Inscripcion.objects.all()
    confirmadas=qs.filter(estado='Confirmada')
    labs=[]
    for k,c in CASOS.items():
        a=Avance.objects.filter(laboratorio__codigo=k,version=c['version'])
        labs.append((k,a.count(),a.filter(paso=len(c['preguntas'])).count()))
    return render(request,'resumen.html',dict(**release,mc20=settings.MC20,actividades=Laboratorio.objects.filter(codigo__in=CASOS).order_by('codigo'),evento=Evento.objects.get(pk=1),total=qs.count(),confirmadas=confirmadas.count(),
        paises=qs.values('pais').annotate(n=Count('pk')).order_by('pais'),labs=labs,
        activos=confirmadas.filter(usuario__last_login__gte=now()-timedelta(minutes=15)).count(),
        asistencia=qs.filter(asistencia=True).count(),elegibles=confirmadas.filter(asistencia=True).count(),
        notas=Resultado.objects.values('puntos').annotate(n=Count('pk')).order_by('puntos'),
        incidentes=Incidencia.objects.filter(cerrada=False).count()))
admin.site.site_url='/control/'

from . import materiales
