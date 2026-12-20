from django.contrib import admin
from django.urls import path
from django.views.generic import RedirectView
from aula.views import inicio, salir, guia
urlpatterns=[path('favicon.ico',RedirectView.as_view(url='/static/mark.svg')),path('rectoria/',admin.site.urls),path('',inicio),path('salir/',salir),path('guia/',guia)]

from django.contrib.auth import views as auth
from aula.transactional import ConfirmarClave,Recuperacion,worker,cron
from aula.views import examen,vivo,verificar
urlpatterns+=[
 path('estado/',vivo),path('evaluar/',examen),path('validar/<uuid:codigo>/',verificar),
 path('interno/correos/',worker),path('interno/cron/',cron),
 path('recuperar/',auth.PasswordResetView.as_view(form_class=Recuperacion,template_name='clave.html',email_template_name='correo.txt',success_url='/enviado/')),
 path('enviado/',auth.PasswordResetDoneView.as_view(template_name='clave.html')),
 path('clave/<uidb64>/<token>/',ConfirmarClave.as_view(template_name='clave.html',success_url='/'),name='password_reset_confirm')]

from aula.admin import resumen,operar
urlpatterns.append(path("control/operar/",admin.site.admin_view(operar)))
urlpatterns.append(path('control/',admin.site.admin_view(resumen)))
from aula.seguridad import segundo,verificar,reenviar
urlpatterns += [path('factor/',segundo),path('verificar/',verificar),path('reenviar/',reenviar)]
from aula import mc
urlpatterns += [path('progreso/<str:code>/',mc.guardar),path('pulso/',mc.pulso)]

from aula.materiales import descargar
urlpatterns += [path('material/<int:pk>/',descargar),path('control/pdf/<int:pk>/',admin.site.admin_view(descargar),{'privado':True})]

from aula.docencia import panel
urlpatterns += [path('control/curso/',admin.site.admin_view(panel)),path('control/curso/<int:pk>/',admin.site.admin_view(panel))]

from aula.views import alta_manual,renovar,prealta_lote
urlpatterns += [path('control/estudiante/',admin.site.admin_view(alta_manual)),path('renovar/',renovar),path('control/estudiantes/',admin.site.admin_view(prealta_lote))]
