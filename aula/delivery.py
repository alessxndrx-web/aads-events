from django.core.mail.backends.base import BaseEmailBackend


class RestrictedBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        raise RuntimeError('Transporte externo no habilitado en ensayo')
