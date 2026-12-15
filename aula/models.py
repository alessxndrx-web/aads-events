from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator

class Evento(models.Model):
    sala = models.BooleanField(default=True)
    aviso = models.CharField(max_length=400,blank=True)
    instrucciones = models.TextField(blank=True)
    evaluacion = models.BooleanField(default=False)
    meet = models.URLField(blank=True, validators=[RegexValidator(r'^https://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}$')])
    abierto = models.BooleanField(default=True, verbose_name="Inscripciones abiertas")
    def __str__(self): return "Masterclass · 20 dic"

class Laboratorio(models.Model):
    codigo = models.CharField(max_length=20, unique=True)
    publicado = models.BooleanField(default=True)
    def __str__(self): return self.codigo

class Avance(models.Model):
    alumno = models.ForeignKey(User,on_delete=models.CASCADE)
    laboratorio = models.ForeignKey(Laboratorio,on_delete=models.PROTECT)
    version = models.PositiveIntegerField()
    paso = models.PositiveIntegerField(default=0)
    intentos = models.PositiveIntegerField(default=0)
    actualizado = models.DateTimeField(auto_now=True)
    class Meta:
        unique_together = ('alumno','laboratorio','version')

import uuid
class Inscripcion(models.Model):
    usuario=models.OneToOneField(User,on_delete=models.PROTECT)
    codigo=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    nombre=models.CharField(max_length=120)
    correo=models.EmailField(unique=True)
    pais=models.CharField(max_length=64,db_index=True)
    experiencia=models.CharField(max_length=15,choices=[(x,x) for x in ('Inicial','Intermedia','Avanzada')])
    publicidad=models.BooleanField(default=False)
    condiciones=models.CharField(default='MC-2026-v1',max_length=40)
    fecha=models.DateTimeField(auto_now_add=True)
    estado=models.CharField(choices=[(x,x) for x in ('Confirmada','Suspendida','Cancelada')],default='Confirmada',max_length=16,db_index=True)
    asistencia=models.BooleanField(default=False)
    def __str__(self): return str(self.codigo)

class Intento(models.Model):
    avance=models.ForeignKey(Avance,on_delete=models.PROTECT)
    paso=models.PositiveIntegerField()
    opcion=models.PositiveIntegerField()
    evidencia=models.PositiveIntegerField()
    razon=models.CharField(max_length=500)
    acierto=models.BooleanField()
    fecha=models.DateTimeField(auto_now_add=True)

class Resultado(models.Model):
    alumno=models.OneToOneField(User,on_delete=models.PROTECT)
    puntos=models.PositiveIntegerField()
    fecha=models.DateTimeField(auto_now_add=True)

class Incidencia(models.Model):
    detalle=models.TextField()
    cerrada=models.BooleanField(default=False)
    fecha=models.DateTimeField(auto_now_add=True)

class Certificado(models.Model):
    registro=models.OneToOneField(Inscripcion,on_delete=models.PROTECT)
    verificacion=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    nombre=models.CharField(max_length=120,editable=False)
    emitido=models.DateTimeField(auto_now_add=True)
    revocado=models.BooleanField(default=False)
