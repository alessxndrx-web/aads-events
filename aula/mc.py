from .terminal import files, inspected
from random import SystemRandom
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.timezone import now
from django.views.decorators.http import require_POST
from .models import Evento, Modulo, Laboratorio, Avance, Cuaderno, Intento
from .programa import ITEMS, UNITS, VERSION, EXAM, FIELDS, CAMPUS_ORDER, CAMPUS_TOTAL

def instalar():
    for code in UNITS:
        lab,_=Laboratorio.objects.get_or_create(codigo='MC20-'+code,defaults={'publicado':False})
        Modulo.objects.get_or_create(codigo=code,laboratorio=lab)

def shuffle(options):
    return SystemRandom().sample(range(len(options)),len(options))

def orden(steps):
    if steps==[14]:return {qid:shuffle(opts) for qid,_,opts,_ in EXAM}
    return {str(i):shuffle(ITEMS[i]['opciones']) for i in steps if i<13}

def cambios(e):
    return [e.fase,e.aviso,e.instrucciones,e.sala,e.meet,e.evaluacion,
            list(Modulo.objects.order_by('codigo').values_list('codigo','estado'))]

def pulso(request):
    from .views import disponibilidad
    if not settings.MC20 or not getattr(request,'_inscripcion',None):
        raise Http404
    return JsonResponse(cambios(disponibilidad(Evento.objects.get(pk=1))),safe=False)

def abierto(m,e):
    return m.estado=='activo' and e.fase=='activo' and (m.codigo!='EV' or e.evaluacion)

def campus(request,e,registro):
    modules={m.codigo:m for m in Modulo.objects.all()}
    books={b.avance.laboratorio_id:b for b in Cuaderno.objects.select_related('avance').filter(
        avance__alumno=request.user,avance__version=VERSION)}
    route=[]
    for c in CAMPUS_ORDER:
        title,hours,steps,intro=UNITS[c]
        if c not in modules:continue
        m=modules[c]
        b=books.get(m.laboratorio_id)
        route.append(dict(code=c,title=title,hours=hours,total=len(steps),state=m.estado,
                          done=b.avance.paso if b else 0,active=abierto(m,e)))
    code='EV' if 'evaluacion' in request.GET else request.GET.get('m','')
    if code and code not in CAMPUS_ORDER:return redirect('/')
    ctx=dict(total_steps=CAMPUS_TOTAL,registro=registro,evento=e,route=route,code=code,pulse=cambios(e),
             done=sum(row['done'] for row in route))
    if e.fase in ('activo','lectura'):
        from .materiales import publicados
        from django.db.models import Q
        resources=publicados()
        if code:resources=resources.filter(Q(modulo=None)|Q(modulo__codigo=code))
        if 'masterclass' in request.GET and not code:
            docs=list(resources)
            ctx['groups']=[(label,[d for d in docs if (d.modulo.codigo if d.modulo else '') in keys])
                for label,keys in [('Materiales generales',('','ET','D','EV'))]+[('Pilar '+k+' · '+UNITS[k][0],(k,)) for k in CAMPUS_ORDER[:5]]]
    if code and code in modules and e.fase in ('activo','lectura'):
        m=modules[code]
        title,hours,steps,intro=UNITS[code]
        b=books.get(m.laboratorio_id)
        active=abierto(m,e)
        if not b and active:
            a,_=Avance.objects.get_or_create(alumno=request.user,laboratorio=m.laboratorio,version=VERSION)
            b,_=Cuaderno.objects.get_or_create(avance=a,defaults={'orden':orden(steps)})
        pos=CAMPUS_ORDER.index(code)
        ctx.update(title=title,hours=hours,intro=intro,book=b,state=m.estado,active=active,
            nextcode=(*CAMPUS_ORDER,'')[pos+1],objectives=[ITEMS[i]['objetivo'] for i in steps])
        if b:
            ctx.update(history=b.avance.intento_set.order_by('-fecha'),draft=b.borrador)
            if b.avance.paso<len(steps) and active:
                n=steps[b.avance.paso]
                if n==13:ctx['fields']=[(f,b.borrador.get(f,'')) for f in FIELDS]
                if n==14:
                    ctx['exam']=[(qid,text,[(str(j),opts[k]) for j,k in enumerate(b.orden[qid])],
                                  b.borrador.get(qid,'')) for qid,text,opts,_ in EXAM]
                ctx['picker']=[(i,ITEMS[i]['titulo'],ITEMS[i]['pregunta']) for i in steps]
                ctx['tries']=b.avance.intento_set.filter(paso=n).count()
                if 2<=n<=12:ctx.update(disk=files(n),practice=True)
                item=ITEMS[n]
                ctx.update(n=n,question=item['pregunta'],evidence=item['evidencia'],
                    hint=item['pista'] if n in b.pistas else '',topic=item['titulo'],
                    options=[(str(j),item['opciones'][k]) for j,k in enumerate(b.orden.get(str(n),[]))],
                    logs=[('15:41','302','Inicio de sesión'),('15:42','403','Rectoría'),
                          ('15:43','403','Rectoría'),('15:44','403','Rectoría'),('15:45','200','Entrega 1089')],
                    lines=[(('sesión','← identidad validada'),'La identidad procede del servidor.'),
                           (('permitir','si titular = sesión'),'Contrastar el titular antes de devolver datos.'),
                           (('leer','con parámetro vinculado'),'El texto se trata como un valor.'),
                           (('registrar','resultado de la decisión'),'Verificar el control sin guardar datos sensibles.')],
                    claims=['La base fue comprometida','Hay que comprobar la propiedad','Existe un CVE crítico'])
    return render(request,'mc.html',ctx)

def error(reason,status=400):
    return JsonResponse(dict(error=reason),status=status)

@require_POST
@transaction.atomic
def guardar(request,code):
    if code not in CAMPUS_ORDER:raise Http404
    if not settings.MC20 or not getattr(request,'_inscripcion',None):raise Http404
    # Compare-and-swap on the personal notebook under a row lock.
    m=get_object_or_404(Modulo,codigo=code)
    b=get_object_or_404(Cuaderno.objects.select_for_update(of=('self',)).select_related('avance'),
        avance__alumno=request.user,avance__version=VERSION,avance__laboratorio=m.laboratorio)
    m.refresh_from_db()
    if not abierto(m,Evento.objects.get(pk=1)):return error('Actividad en pausa. Conservá la pestaña.',423)
    data=request.POST
    a=b.avance
    steps=UNITS[code][2]
    if data.get('rev')!=str(b.revision) or a.paso>=len(steps):
        return error('Hay una versión más reciente. Recargá para consultarla.',409)
    n=steps[a.paso]
    op=data.get('op')
    if op not in ('draft','send'):return error('Acción desconocida')
    payload={'choice':data.get('choice',''),'reason':data.get('reason','').strip()}
    if len(payload['reason'])>500:return error('Máximo 500 caracteres')
    if n>=13:
        if op=='hint':return error('Sin pista')
        keys=FIELDS if n==13 else [x[0] for x in EXAM]
        answers={k:data.get(k,'').strip() for k in keys}
        if any(len(v)>1000 or (n==14 and v not in ('','0','1','2','3')) for v in answers.values()):
            return error('Respuesta inválida.')
        b.borrador=dict(answers)
        if n==13:b.borrador['audit']=data.get('audit','')[:10000]
        if op=='send':
            if not all(answers.values()):return error('Completá todos los campos.')
            if n==14:
                selected={k:b.orden[k][int(answers[k])] for k in keys}
                b.entrega={k:opts[selected[k]] for k,_,opts,_ in EXAM}
                b.puntos=sum(selected[k]==key for k,_,_,key in EXAM)
            else:b.entrega=answers
            b.enviado=now()
            b.borrador={}
            a.paso=a.intentos=1
            a.save()
        b.revision+=1
        b.save()
        return JsonResponse(dict(rev=b.revision))
    payload['notes']=data.get('notes','')[:600]
    payload['trace']=data.get('trace','')[:1200]
    b.borrador=payload
    if op=='send' and 2<=n<=12 and not inspected(n,payload['trace']):
        return error('Falta consultar la evidencia del ejercicio en la terminal.')
    if op=='send':
        order=b.orden[str(n)]
        if payload['choice'] not in map(str,range(len(order))) or not payload['reason']:
            return error('Elegí una opción y justificá la decisión.')
        selected=order[int(payload['choice'])]
        ok=selected==ITEMS[n]['key']
        Intento.objects.create(avance=a,paso=n,opcion=selected,evidencia=n,razon=payload['reason'],acierto=ok)
        a.intentos+=1
        if ok:
            a.paso+=1
            b.borrador={}
            messages.success(request,'Respuesta correcta. Avance guardado.')
        else:messages.info(request,'Respuesta incorrecta.')
        if a.paso==len(steps):b.enviado=now()
        a.save()
    b.revision+=1
    b.save()
    return JsonResponse(dict(rev=b.revision,following=op=='send' and ok and not b.enviado))
