from collections import Counter,defaultdict
from datetime import timedelta
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render,redirect,get_object_or_404
from django.utils.timezone import now
from django.http import HttpResponse
from django.contrib import admin
from .models import Inscripcion,Evento,Modulo,Cuaderno,Intento
from .programa import UNITS,VERSION,CAMPUS_ORDER,CAMPUS_TOTAL

def panel(request,pk=None):
    if not settings.MC20 or not request.user.is_superuser:raise PermissionDenied
    if request.method=='POST':
        with transaction.atomic():
            e=Evento.objects.select_for_update().get(pk=1)
            if pk:
                b=get_object_or_404(Cuaderno.objects.select_for_update(),avance__alumno__inscripcion__pk=pk,
                    avance__version=VERSION,avance__laboratorio__modulo__codigo='D',enviado__isnull=False)
                b.valoracion=request.POST.get('review','').strip()[:2000]
                b.save(update_fields=['valoracion'])
                action='Revisión del desafío '+str(b.pk)
            else:
                m=get_object_or_404(Modulo.objects.select_for_update(),codigo=request.POST.get('module'))
                action=request.POST.get('state')
                if action not in ('activo','pausado','finalizado') or e.fase!='activo':
                    return HttpResponse('Primero habilitá la fase de clase.',status=409)
                m.estado=action
                m.save()
                if m.codigo=='EV':
                    e.evaluacion=action=='activo'
                    e.save(update_fields=['evaluacion'])
                action=m.codigo+' · '+action
            admin.site._registry[Evento].log_change(request,e,action)
        return redirect(request.path)
    q=request.GET
    people=Inscripcion.objects.select_related('usuario').order_by('nombre')
    books=Cuaderno.objects.filter(avance__version=VERSION,avance__laboratorio__modulo__codigo__in=CAMPUS_ORDER).select_related('avance__laboratorio__modulo').order_by('-actualizado')
    attempts=Intento.objects.filter(avance__version=VERSION,avance__laboratorio__modulo__codigo__in=CAMPUS_ORDER).order_by('-fecha')
    if pk:
        people=people.filter(pk=pk)
        books=books.filter(avance__alumno__inscripcion__pk=pk)
        attempts=attempts.filter(avance__alumno__inscripcion__pk=pk)
    else:
        books=books.defer('borrador','orden','entrega','valoracion')
        attempts=attempts.only('avance_id','paso','acierto')
    by_user=defaultdict(list)
    by_book=defaultdict(list)
    for b in books:
        b.code=b.avance.laboratorio.modulo.codigo
        steps=UNITS[b.code][2]
        b.step=steps[b.avance.paso] if b.avance.paso<len(steps) else None
        by_user[b.avance.alumno_id].append(b)
    for x in attempts:by_book[x.avance_id].append(x)
    rows=[]
    recent=0
    cutoff=now()-timedelta(minutes=15)
    for p in people:
        group=by_user[p.usuario_id]
        latest=group[0] if group else None
        last=max(filter(None,[p.usuario.last_login,latest.actualizado if latest else None]),default=None)
        active=bool(last and last>=cutoff)
        recent+=int(active)
        done=sum(b.avance.paso for b in group)
        subset=[b for b in group if not q.get('m') or b.code==q['m']]
        answers=[x for b in subset for x in by_book[b.avance_id]]
        hits=sum(x.acierto for x in answers)
        errors=len(answers)-hits
        support=any(v>=2 for v in Counter(x.paso for x in answers if not x.acierto).values())
        if q.get('m') and not subset:continue
        if q.get('state') and p.estado!=q['state']:continue
        if q.get('support') and not support:continue
        if q.get('active') and not active:continue
        if q.get('progress') and q['progress']!=('fin' if done==CAMPUS_TOTAL else 'curso' if done else 'inicio'):continue
        if sum(b.avance.intentos for b in subset)<int(q['min'] if q.get('min') in ['1','2','3','5','10'] else 0):continue
        rows.append(dict(person=p,last=last,current=latest,done=done,books=group,support=support,
            hits=hits,errors=errors,attempts=sum(b.avance.intentos for b in subset),counts=sorted(Counter(x.paso for x in answers).items()),
            answers=answers if pk else [],hints=sum(len(b.pistas) for b in subset)))
    modules={m.codigo:m for m in Modulo.objects.all()}
    return render(request,'filas.html' if 'fragment' in q else 'docencia.html',dict(
        rows=rows,pk=pk,total_steps=CAMPUS_TOTAL,total=len(people),recent=recent,modules=[modules[c] for c in CAMPUS_ORDER if c in modules],
        states=Inscripcion._meta.get_field('estado').choices,event=Evento.objects.get(pk=1)))
