from django.db import models
from django.contrib.auth.models import User
from django.core.validators import RegexValidator

class Evento(models.Model):
    cupo=models.PositiveIntegerField(null=True,blank=True,help_text='Vacío usa el límite del servidor. Cero detiene nuevas altas. No permite exceder el límite configurado.')
    fase=models.CharField(max_length=12,default='activo',choices=[
        ('preparacion','Preparación · sin prácticas'),('activo','En curso'),
        ('lectura','Finalizado · solo lectura'),('cerrado','Finalizado · sin material')])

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
    alias=models.CharField('nombre de usuario',max_length=40,null=True,blank=True,unique=True)
    carnet=models.CharField('carné',max_length=40,null=True,blank=True,unique=True)
    telefono=models.CharField('número de teléfono',max_length=24,blank=True,db_default='')
    temporal=models.BooleanField(default=False,editable=False,db_default=False)
    usuario=models.OneToOneField(User,on_delete=models.PROTECT)
    codigo=models.UUIDField(default=uuid.uuid4,unique=True,editable=False)
    nombre=models.CharField(max_length=120)
    correo=models.EmailField(unique=True,null=True,blank=True)
    pais=models.CharField(max_length=64,db_index=True)
    experiencia=models.CharField(max_length=15,choices=[(x,x) for x in ('Inicial','Intermedia','Avanzada')])
    publicidad=models.BooleanField(default=False)
    condiciones=models.CharField(default='MC-2026-v1',max_length=40)
    fecha=models.DateTimeField(auto_now_add=True)
    estado=models.CharField(choices=[(x,x) for x in ('Pendiente','Confirmada','Suspendida','Cancelada')],default='Confirmada',max_length=16,db_index=True)
    verificado=models.DateTimeField(null=True,blank=True)
    envio=models.CharField(default='Recibida',max_length=30)
    nonce=models.UUIDField(default=uuid.uuid4,editable=False)
    franja=models.CharField(max_length=12,default='sin_dato')
    asistencia=models.BooleanField(default=False)
    def __str__(self): return str(self.codigo)

class Intento(models.Model):
    avance=models.ForeignKey(Avance,on_delete=models.PROTECT)
    paso=models.PositiveIntegerField()
    opcion=models.PositiveIntegerField()
    evidencia=models.PositiveIntegerField()
    razon=models.CharField(max_length=500)
    revisada=models.BooleanField(default=False)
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


class Factor(models.Model):
    usuario=models.OneToOneField(User,on_delete=models.CASCADE)
    secreto=models.BinaryField()
    reservas=models.JSONField(default=list)
    ultimo=models.BigIntegerField(default=-1)
    version=models.UUIDField(default=uuid.uuid4)

class Limite(models.Model):
    clave=models.CharField(max_length=64,primary_key=True)
    cuenta=models.PositiveIntegerField(default=0)
    periodo=models.BigIntegerField(default=0,db_index=True)

class Solicitud(models.Model):
    registro=models.ForeignKey(Inscripcion,on_delete=models.PROTECT)
    tipo=models.CharField(max_length=20,choices=[(x,x) for x in ('Acceso','Rectificación','Eliminación')])
    fecha=models.DateTimeField(auto_now_add=True)
    resuelta=models.BooleanField(default=False)

class CorreoSaliente(models.Model):
    ESTADOS=[(x,x) for x in ('Pendiente','Enviando','Aceptado','Obsoleto','Fallido','Expirado')]
    tipo=models.CharField(max_length=12,choices=[('alta','Alta'),('clave','Recuperación')],default='alta')
    idempotencia=models.UUIDField(unique=True,editable=False)
    inscripcion=models.ForeignKey(Inscripcion,on_delete=models.CASCADE,related_name='correos_salientes')
    nonce=models.UUIDField(db_index=True)
    destinatario=models.EmailField()
    asunto=models.CharField(max_length=200)
    cuerpo=models.TextField()
    estado=models.CharField(max_length=16,choices=ESTADOS,default='Pendiente',db_index=True)
    intentos=models.PositiveSmallIntegerField(default=0)
    max_intentos=models.PositiveSmallIntegerField(default=5)
    siguiente_intento=models.DateTimeField(db_index=True)
    expira_en=models.DateTimeField(db_index=True)
    creado=models.DateTimeField(auto_now_add=True)
    actualizado=models.DateTimeField(auto_now=True)
    ultimo_error=models.CharField(max_length=300,blank=True)
    class Meta:
        indexes=[models.Index(fields=['estado','siguiente_intento'])]


class Modulo(models.Model):
    codigo = models.CharField(max_length=4, unique=True)
    laboratorio = models.OneToOneField(Laboratorio,on_delete=models.PROTECT)
    estado = models.CharField(max_length=12,default='bloqueado')

    def __str__(self):
        from .programa import UNITS
        return UNITS[self.codigo][0]


class Cuaderno(models.Model):
    avance = models.OneToOneField(Avance,on_delete=models.PROTECT)
    orden = models.JSONField(default=dict)
    borrador = models.JSONField(default=dict)
    pistas = models.JSONField(default=list)
    revision = models.PositiveIntegerField(default=0)
    entrega = models.JSONField(default=dict)
    enviado = models.DateTimeField(null=True)
    puntos = models.PositiveSmallIntegerField(null=True)
    valoracion = models.TextField(blank=True)
    actualizado = models.DateTimeField(auto_now=True)


class Material(models.Model):
    grupo = models.UUIDField(default=uuid.uuid4,editable=False)
    titulo = models.CharField(max_length=120)
    descripcion = models.CharField(max_length=500)
    categoria = models.CharField(max_length=48)
    modulo = models.ForeignKey(Modulo,null=True,blank=True,on_delete=models.PROTECT)
    orden = models.PositiveIntegerField(default=0)
    publico = models.CharField(max_length=12,choices=[('alumno','Inscritos'),('docente','Instructor')])
    estado = models.CharField(max_length=12,default='borrador',choices=[('borrador','Borrador'),('publicado','Publicado'),('archivo','Archivado')])
    autor = models.ForeignKey(User,null=True,on_delete=models.PROTECT)
    version = models.PositiveIntegerField(default=1)
    pdf = models.BinaryField()
    tipo = models.CharField(default='application/pdf',max_length=24,editable=False)
    tamano = models.PositiveIntegerField()
    publicado = models.DateTimeField(null=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['orden','titulo']
        unique_together = [('grupo','version')]
        verbose_name = 'material de estudio'
        verbose_name_plural = 'Materiales de estudio'
