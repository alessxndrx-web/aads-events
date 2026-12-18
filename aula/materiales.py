from io import BytesIO
from django import forms
from django.conf import settings
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from django.utils.html import format_html
from .models import Material, Evento

LIMIT=2*1024**2
QUOTA=32*1024**2

def validar(raw):
    from pypdf import PdfReader
    if len(raw)>LIMIT or not raw.startswith(b'%PDF-') or not raw.rstrip().endswith(b'%%EOF'):
        raise forms.ValidationError('PDF no válido o mayor de 2 MiB.')
    try:
        pdf=PdfReader(BytesIO(raw),strict=True)
        if pdf.is_encrypted or not 1<=len(pdf.pages)<=150:
            raise ValueError()
        forbidden={'/OpenAction','/AA','/JS','/JavaScript','/Launch','/EmbeddedFiles','/RichMedia','/XFA','/AcroForm','/EF'}
        from pypdf.generic import IndirectObject
        stack=[pdf.root_object]
        seen=set()
        while stack:
            node=stack.pop()
            if isinstance(node,IndirectObject):
                key=(node.idnum,node.generation)
                if key in seen:continue
                seen.add(key)
                if len(seen)>20000:raise ValueError()
                node=node.get_object()
            if isinstance(node,dict):
                blocked=forbidden.intersection(node)
                dest=node.get('/OpenAction')
                if isinstance(dest,list) and len(dest)==5 and dest[1]=='/XYZ':
                    blocked.discard('/OpenAction')
                if blocked or str(node.get('/S','')) in forbidden:raise ValueError()
                stack.extend(node.values())
            elif isinstance(node,list):stack.extend(node)
    except Exception as exc:
        raise forms.ValidationError('Se requiere un PDF legible, sin cifrado, acciones activas ni adjuntos.') from exc
    return raw

def publicados():
    return Material.objects.filter(estado='publicado',publico='alumno').defer('pdf').select_related('modulo')

def descargar(request,pk,privado=False):
    if not settings.MC20:raise Http404
    if privado:
        if not request.user.is_superuser:raise PermissionDenied
        qs=Material.objects.all()
    else:
        if not getattr(request,'_inscripcion',None) or not Evento.objects.filter(pk=1,fase__in=['activo','lectura']).exists():
            raise Http404
        qs=publicados()
    doc=get_object_or_404(qs,pk=pk)
    res=HttpResponse(bytes(doc.pdf),content_type='application/pdf')
    res['Content-Disposition']=f'attachment; filename="AADS-{pk}-v{doc.version}.pdf"'
    res['X-Content-Type-Options']='nosniff'
    return res

class Ficha(forms.ModelForm):
    archivo=forms.FileField(required=False,help_text='PDF de hasta 2 MiB. Reemplazar conserva la versión previa en el archivo.')
    class Meta:
        model=Material
        fields=['titulo','descripcion','categoria','orden','modulo','publico','estado']

    def clean(self):
        values=super().clean()
        # ModelAdmin wraps POST in an atomic transaction.
        Evento.objects.select_for_update().get(pk=1)
        old=self.instance
        if old.pk and Material.objects.filter(grupo=old.grupo,version__gt=old.version).exists():
            raise forms.ValidationError('Editá la última versión.')
        file=values.get('archivo')
        if not file and not old.pk:raise forms.ValidationError('Seleccioná un PDF.')
        if old.pk and old.publico=='docente' and values.get('publico')=='alumno':
            raise forms.ValidationError('El expediente docente es privado. Creá una ficha estudiantil independiente.')
        if file:
            used=Material.objects.aggregate(total=Sum('tamano'))['total'] or 0
            if used+file.size>QUOTA:raise forms.ValidationError('Cuota de 32 MiB agotada.')
            self.raw=validar(file.read(LIMIT+1))
        return values

@admin.register(Material)
class Biblioteca(admin.ModelAdmin):
    form=Ficha
    list_display=('titulo','version','modulo','publico','estado','orden','tamano','autor','actualizado','descarga')
    list_filter=('publico','estado','modulo')
    readonly_fields=('autor','tipo','tamano','version','actualizado','publicado','descarga')
    def get_queryset(self,request):return super().get_queryset(request).defer('pdf')
    def has_module_permission(self,request):return settings.MC20 and request.user.is_superuser
    def has_change_permission(self,request,obj=None):return self.has_module_permission(request)
    has_view_permission=has_change_permission
    def has_add_permission(self,request):return self.has_module_permission(request)
    def has_delete_permission(self,request,obj=None):return False
    def descarga(self,obj):
        if obj.pk:return format_html('<a href="/control/pdf/{}/">PDF v{}</a>',obj.pk,obj.version)
        return '—'
    def save_model(self,request,obj,form,change):
        if hasattr(form,'raw'):
            if change:
                Material.objects.filter(pk=obj.pk).update(estado='archivo',actualizado=now())
                obj.pk=None
                obj.version+=1
                obj.publicado=None
            obj.pdf=form.raw
            obj.tamano=len(form.raw)
        obj.autor=request.user
        if obj.estado=='publicado' and not obj.publicado:obj.publicado=now()
        obj.save()
