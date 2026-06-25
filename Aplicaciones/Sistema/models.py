import uuid
from django.db import models
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

class Usuario(AbstractUser):
    cedula = models.CharField(max_length=13, unique=True, null=True, blank=True)
    telefono = models.CharField(max_length=15, null=True, blank=True)
    
    TIPO_USUARIO_CHOICES = (
        ('SUPER_ADMIN', 'Super Administrador'),
        ('PERSONAL_LOCAL', 'Personal Local / Interno'),
        ('CLIENTE', 'Cliente'),
    )
    tipo_usuario = models.CharField(
        max_length=20,
        choices=TIPO_USUARIO_CHOICES,
        default='CLIENTE'
    )

    class Meta:
        verbose_name = "Usuario del Sistema"
        verbose_name_plural = "Usuarios del Sistema"

    def __str__(self):
        return f"{self.username} ({self.get_tipo_usuario_display()})"

class PersonalProfile(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, primary_key=True, related_name='personal_profile')
    
    SUBTIPO_PERSONAL_CHOICES = (
        ('BODEGUERO', 'Bodeguero / Despachador'),
        ('CHOFER', 'Chofer / Transportista'),
    )
    subtipo_personal = models.CharField(
        max_length=20,
        choices=SUBTIPO_PERSONAL_CHOICES,
        default='BODEGUERO'
    )

    class Meta:
        verbose_name = "Perfil de Personal Local"
        verbose_name_plural = "Perfiles de Personal Local"

    def __str__(self):
        return f"Perfil de {self.get_subtipo_personal_display()} - {self.usuario.username}"


class ClienteProfile(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, primary_key=True, related_name='cliente_profile')
    provincia = models.CharField(max_length=50, null=True, blank=True)
    ciudad = models.CharField(max_length=50, null=True, blank=True)
    direccion = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        verbose_name = "Perfil de Cliente"
        verbose_name_plural = "Perfiles de Clientes"

    def __str__(self):
        return f"Perfil de Cliente - {self.usuario.username}"
    
class TipoProducto(models.Model):
    id_tipo_TPR = models.UUIDField(primary_key=True)
    nombre_tipo_TPR = models.CharField(max_length=100)

    def __str__(self):
        return self.nombre_tipo_TPR

class Producto(models.Model):
    id_producto_PRO = models.UUIDField(primary_key=True)
    tipo_producto_PRO = models.ForeignKey(
        TipoProducto,
        on_delete=models.CASCADE
    )
    nombre_PRO = models.CharField(max_length=150)
    descripcion_PRO = models.TextField()
    imagen_PRO = models.ImageField(
        upload_to='productos/'
    )
    precio_alquiler_PRO = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    stock_total_PRO = models.IntegerField()
    disponible_PRO = models.BooleanField(default=True)
    def __str__(self):
        return self.tipo_producto_PRO

class ImagenProducto(models.Model):
    id_imagen_IMG = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    producto_IMG = models.ForeignKey(
        Producto, 
        on_delete=models.CASCADE, 
        related_name='imagenes_adicionales' 
    )
    imagen_adicional_IMG = models.ImageField(upload_to='productos/galeria/')

    def __str__(self):
        return f"Imagen adicional de {self.producto_IMG.nombre_PRO}"
class Reserva(models.Model):
    ESTADOS_RESERVA = [
        ('PENDIENTE', 'Pendiente de Pago / Comprobante'),
        ('PAGO_REVISAR', 'Comprobante Subido - Esperando Aprobación'),
        ('CONFIRMADA', 'Confirmada / Enviada a Bodega'),
        ('FINALIZADA', 'Finalizada Sin Novedades'),
        ('CON_NOVEDAD', 'Finalizada Con Artículos Dañados'),
        ('CANCELADA', 'Cancelada'),
    ]

    id_reserva_RES = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario_RES = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reservas')
    fecha_creacion_RES = models.DateTimeField(auto_now_add=True)
    fecha_evento_RES = models.DateField(verbose_name="Fecha del Evento")
    estado_RES = models.CharField(max_length=20, choices=ESTADOS_RESERVA, default='PENDIENTE') 
    total_RES = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    comprobante_pago = models.ImageField(upload_to='comprobantes/', null=True, blank=True)

    def __str__(self):
        return f"Reserva {str(self.id_reserva_RES)[:8]}... - {self.usuario_RES.username} ({self.get_estado_RES_display()})"

class DetalleReserva(models.Model):
    id_detalle_DET = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reserva_DET = models.ForeignKey(Reserva, on_delete=models.CASCADE, related_name='detalles')
    producto_DET = models.ForeignKey(Producto, on_delete=models.CASCADE)
    amount_DET = models.IntegerField(default=1, name='cantidad_DET')
    precio_unitario_DET = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.cantidad_DET}x {self.producto_DET.nombre_PRO} en Reserva {str(self.reserva_DET.id_reserva_RES)[:8]}..."

class ControlLogistica(models.Model):
    ESTADOS_LOGISTICA = [
        ('POR_DESPACHAR', 'En Bodega - Por Preparar Mobiliario'),
        ('EN_TRANSITO', 'En Ruta - Viajando al Evento'),
        ('ENTREGADO_EVENTO', 'Entregado y Montado en el Evento'),
        ('RETIRADO_EVENTO', 'Retirado del Evento - En Camino de Regreso'),
        ('REINTEGRO_REVISAR', 'En Bodega - En Conteo e Inspección'),
        ('CONCLUIDO', 'Proceso de Logística Terminado'),
    ]

    id_logistica = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reserva = models.OneToOneField(Reserva, on_delete=models.CASCADE, related_name='logistica')
    
    bodeguero_despacho = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='despachos_realizados')
    chofer_asignado = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='viajes_asignados')
    bodeguero_recepcion = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='recepciones_realizadas')
    
    estado_logistica = models.CharField(max_length=25, choices=ESTADOS_LOGISTICA, default='POR_DESPACHAR')
    
    fecha_despacho_bodega = models.DateTimeField(null=True, blank=True)
    fecha_entrega_evento = models.DateTimeField(null=True, blank=True)
    fecha_retorno_bodega = models.DateTimeField(null=True, blank=True)
    
    observaciones_finales = models.TextField(null=True, blank=True, help_text="Comentarios generales sobre el retorno")

    def __str__(self):
        return f"Logística Reserva #{str(self.reserva.id_reserva_RES)[:8]} - {self.get_estado_logistica_display()}"

class NovedadDevolucion(models.Model):
    id_novedad = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    logistica = models.ForeignKey(ControlLogistica, on_delete=models.CASCADE, related_name='novedades_productos')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    
    cantidad_enviada = models.IntegerField()
    cantidad_devuelta_sana = models.IntegerField()
    cantidad_danada = models.IntegerField(default=0) 
    
    def __str__(self):
        return f"Control {self.producto.nombre_PRO} en Logística #{str(self.logistica.id_logistica)[:8]} - Rotos: {self.cantidad_danada}"