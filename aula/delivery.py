from django.conf import settings
from django.core.mail.backends.smtp import EmailBackend
from django.core.mail.backends.base import BaseEmailBackend


class PreviewSMTP(EmailBackend):
    def send_messages(self, email_messages):
        batch = list(email_messages)
        if not settings.STAGING or not settings.TEST_MAILBOX or any(
            msg.recipients() != [settings.TEST_MAILBOX] for msg in batch
        ):
            raise PermissionError('Destino fuera del ensayo')
        return super().send_messages(batch)


class RestrictedBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise RuntimeError('Transporte externo no habilitado en ensayo')
