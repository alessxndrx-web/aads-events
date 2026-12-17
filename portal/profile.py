import re
from django.core.exceptions import ImproperlyConfigured
from django.core.validators import validate_email


def require(ok, label):
    if not ok:
        raise ImproperlyConfigured('Configuración rechazada · '+label)


def validate(env):
    approved=env.get('AADS_VERCEL_PRODUCTION_HOST','')
    mode=env.get('AADS_ENV','development')
    require(mode in ('development','staging','production'), 'entorno')
    if 'VERCEL' in env or 'VERCEL_ENV' in env:
        require(env.get('VERCEL')=='1' and (mode,env.get('VERCEL_ENV')) in
                [('staging','preview'),('production','production')], 'destino Vercel')
    if mode!='production':
        require(not approved and not env.get('AADS_PRODUCTION_AUTH') and
                env.get('PGDATABASE')!='aads_events_prod' and env.get('PGUSER')!='aads_runtime', 'mezcla')
        return mode
    host=env.get('AADS_HOST','')
    if host.endswith('.vercel.app') or approved:
        require(approved==host and (
                    (env.get('DJANGO_SETTINGS_MODULE')=='portal.maintenance' and 'VERCEL' not in env)
                    or (host==env.get('VERCEL_PROJECT_PRODUCTION_URL') and env.get('VERCEL_ENV')=='production'))
                and re.fullmatch(r'[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\.vercel\.app',host)
                and not any(x in host for x in ('-git-', 'preview','staging')), 'alias de producción')
    require(host!='vercel.app' and re.fullmatch(r'(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}',host)
            and not host.endswith(('.invalid','.local','.test','.localhost'))
            and 'staging' not in host, 'dominio')
    require(env.get('AADS_PRODUCTION_AUTH')=='release@'+host, 'autorización')
    require(not any(env.get(k) for k in ('AADS_TEST_MAILBOX','AADS_EPHEMERAL_BENCH','AADS_TRUSTED_PROXIES','AADS_EMAIL_DISPATCH_MODE')), 'ensayo o proxy')
    maintenance=env.get('DJANGO_SETTINGS_MODULE')=='portal.maintenance'
    require(not maintenance or 'VERCEL' not in env, 'mantenimiento')
    require(env.get('PGDATABASE')=='aads_events_prod' and env.get('PGUSER')==('aads_owner' if maintenance else 'aads_runtime')
            and env.get('PGPORT','5432')=='5432' and
            re.fullmatch(r'ep-[a-z0-9-]+\.[a-z0-9.-]+\.neon\.tech',env.get('PGHOST',''))
            and env['PGHOST'].split('.')[0].endswith('-pooler') != maintenance
            and not env['PGHOST'].startswith('ep-nameless-dream-aq3d5mlq-'), 'PostgreSQL')
    keys=['AADS_SECRET','MFA_KEY','AADS_WORKER_SECRET','CRON_SECRET','AADS_DB_SEAL','PGPASSWORD']
    mail=env.get('AADS_MAIL')
    require(mail in ('closed','smtp'), 'correo')
    if mail=='smtp':
        require(all(env.get(k,'').strip() for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM')), 'SMTP')
        validate_email(env['SMTP_FROM'])
        keys.append('SMTP_PASSWORD')
    else:
        require(not any(env.get(k) for k in ('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM')), 'SMTP desactivado')
    require(all(len(env.get(k,'').strip()) >= (16 if k in ('PGPASSWORD','SMTP_PASSWORD') else 32)
                for k in keys) and len({env[k] for k in keys})==len(keys), 'secretos')
    return mode
