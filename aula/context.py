from django.conf import settings


def environment(request):
    return {'staging': settings.STAGING}
