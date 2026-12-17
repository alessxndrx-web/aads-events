import os
import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from .models import CorreoSaliente, Inscripcion
from .seguridad import _ejecutar_trabajo_reclamado, procesar_outbox


from django.contrib.auth.views import PasswordResetConfirmView


from django.contrib.auth.forms import SetPasswordForm


class ClaveRestringida(SetPasswordForm):
    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save(update_fields=['password'])
        return user


class ConfirmarClave(PasswordResetConfirmView):
    form_class = ClaveRestringida
    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        CorreoSaliente.objects.filter(
            inscripcion__usuario=self.user, tipo='clave', estado__in=['Pendiente', 'Enviando']
        ).update(estado='Obsoleto', cuerpo='', actualizado=now())
        return response


class Recuperacion(PasswordResetForm):
    def send_mail(self, subject_template_name, email_template_name, context,
                  from_email, to_email, html_email_template_name=None):
        user = context['user']
        if user.is_staff or user.is_superuser:
            return
        with transaction.atomic():
            ins = Inscripcion.objects.select_for_update().filter(
                usuario=user, estado='Confirmada', correo__iexact=to_email
            ).first()
            if not ins:
                return
            CorreoSaliente.objects.filter(
                inscripcion=ins, tipo='clave', estado__in=['Pendiente','Enviando']
            ).update(estado='Obsoleto', cuerpo='', actualizado=now())
            item = CorreoSaliente.objects.create(
                inscripcion=ins, tipo='clave', nonce=ins.nonce,
                idempotencia=uuid.uuid4(), destinatario=ins.correo,
                asunto='Recuperar el acceso a AADS',
                cuerpo=render_to_string(email_template_name, context).strip(),
                siguiente_intento=now(), expira_en=now()+timedelta(
                    seconds=settings.PASSWORD_RESET_TIMEOUT),
                max_intentos=settings.EMAIL_OUTBOX_MAX_RETRIES,
            )
        if settings.EMAIL_DISPATCH_MODE=='sync':
            _ejecutar_trabajo_reclamado(item.pk)


@csrf_exempt
@require_POST
def worker(request):
    return _drain(request, 'AADS_WORKER_SECRET')


@require_GET
def cron(request):
    return _drain(request, 'CRON_SECRET')


def _drain(request, variable):
    key = os.getenv(variable,'')
    auth = request.headers.get('Authorization','')
    if len(key)<32 or not secrets.compare_digest(auth.encode(), ('Bearer '+key).encode()):
        return HttpResponse(status=403)
    if settings.LIVE and settings.EMAIL_BACKEND=='aula.delivery.RestrictedBackend':
        return JsonResponse({'status':'transport-disabled'},status=503)
    result = procesar_outbox(limite_lote=3)
    result['pending'] = CorreoSaliente.objects.filter(estado='Pendiente').count()
    return JsonResponse(result)
