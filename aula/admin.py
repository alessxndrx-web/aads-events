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
    w.writerow(fields+['puntos_sobre_3','laboratorios_completos'])
    resultados=dict(Resultado.objects.values_list('alumno_id','puntos'))
    completos={}
    for avance in Avance.objects.select_related('laboratorio'):
        caso=CASOS.get(avance.laboratorio.codigo)
        if caso and avance.version==caso['version'] and avance.paso==len(caso['preguntas']):
            completos[avance.alumno_id]=completos.get(avance.alumno_id,0)+1
    for uid,*row in qs.values_list('usuario_id',*fields):
        row.extend([resultados.get(uid,''),completos.get(uid,0)])
        w.writerow([("'" if str(v).lstrip().startswith(('=','+','-','@')) else '')+str(v) for v in row])
    for obj in qs:modeladmin.log_change(request,obj,'Exportación CSV')
    return res

@admin.action(description='Emitir participación a asistentes confirmados',permissions=['change'])
def emitir(modeladmin,request,qs):
    if not request.user.is_superuser:raise PermissionDenied
    for r in qs.filter(asistencia=True,estado='Confirmada'):
        c,nuevo=Certificado.objects.get_or_create(registro=r,defaults=dict(nombre=r.nombre))
        if nuevo:modeladmin.log_change(request,r,'Participación emitida '+str(c.pk))

@admin.register(Inscripcion)
class Inscripciones(Fijo):
    list_display=('nombre','pais','estado','asistencia','fecha')
    search_fields=('nombre','correo','codigo')
    list_filter=('estado','pais','asistencia')
    readonly_fields=('usuario','nombre','correo','pais','experiencia','publicidad','condiciones','codigo','fecha','verificado','envio','franja')
    actions=[exportar,emitir]
    def get_readonly_fields(self,request,obj=None):
        fields=super().get_readonly_fields(request,obj)
        return fields+('estado',) if obj and not obj.verificado else fields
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

def resumen(request):
    if not request.user.is_superuser:raise PermissionDenied
    qs=Inscripcion.objects.all()
    confirmadas=qs.filter(estado='Confirmada')
    labs=[]
    for k,c in CASOS.items():
        a=Avance.objects.filter(laboratorio__codigo=k,version=c['version'])
        labs.append((k,a.count(),a.filter(paso=len(c['preguntas'])).count()))
    return render(request,'resumen.html',dict(evento=Evento.objects.get(pk=1),total=qs.count(),confirmadas=confirmadas.count(),
        paises=qs.values('pais').annotate(n=Count('pk')).order_by('pais'),labs=labs,
        activos=confirmadas.filter(usuario__last_login__gte=now()-timedelta(minutes=15)).count(),
        asistencia=qs.filter(asistencia=True).count(),elegibles=confirmadas.filter(asistencia=True).count(),
        notas=Resultado.objects.values('puntos').annotate(n=Count('pk')).order_by('puntos'),
        incidentes=Incidencia.objects.filter(cerrada=False).count()))
admin.site.site_url='/control/'
