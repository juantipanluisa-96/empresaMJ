from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import user_passes_test
from django.db import IntegrityError
import uuid

from .forms import RegistroClienteForm, PersonalRegistrationForm
from .models import TipoProducto, Producto, ImagenProducto, Usuario

def inicio(request):
    return render(request, 'plantillas/home.html')

def admin_dashboard(request):
    return render(request, 'plantillas/home_admin.html')

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url) 
            
            if user.tipo_usuario == 'SUPER_ADMIN' or user.is_superuser:
                return redirect('admin_panel') 
            
            elif user.tipo_usuario == 'PERSONAL_LOCAL':
                return redirect('panel_local')
            
            else:
                return redirect('H1') 
    else:
        form = AuthenticationForm()
    return render(request, 'login/login.html', {'form': form})
def logout_view(request):
    logout(request)
    return redirect('H1')

def registro_cliente(request):
    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            form.save() 
            return redirect('login')
    else:
        form = RegistroClienteForm()
    return render(request, 'login/registro.html', {'form': form})

def es_administrador(user):
    return user.is_authenticated and (user.is_superuser or user.is_staff or user.tipo_usuario == 'SUPER_ADMIN')

def es_personal_local(user):
    return user.is_authenticated and user.tipo_usuario == 'PERSONAL_LOCAL'

@user_passes_test(es_administrador, login_url='login')
def listado_personal(request):
    personal = Usuario.objects.filter(tipo_usuario='PERSONAL_LOCAL').select_related('personal_profile')
    return render(request, 'plantillas/listado_personal.html', {'personal': personal})

@user_passes_test(es_administrador, login_url='login')
def registrar_personal(request):
    if request.method == 'POST':
        form = PersonalRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('listado_personal') 
    else:
        form = PersonalRegistrationForm()
    
    return render(request, 'plantillas/registrar_personal.html', {
        'form': form,
        'titulo': 'Registrar Personal Local'
    })

@user_passes_test(es_administrador, login_url='login')
def editar_personal(request, pk):
    personal_user = get_object_or_404(Usuario, pk=pk, tipo_usuario='PERSONAL_LOCAL')
    
    if request.method == 'POST':
        form = PersonalRegistrationForm(request.POST, instance=personal_user)
        if form.is_valid():
            form.save()
            return redirect('listado_personal')
    else:
        form = PersonalRegistrationForm(instance=personal_user)
        
    return render(request, 'plantillas/registrar_personal.html', {
        'form': form,
        'titulo': f'Editar Personal: {personal_user.get_full_name() or personal_user.username}',
        'usuario_editado': personal_user 
    })

@user_passes_test(es_personal_local, login_url='login')
def panel_local(request):
    """
    Esta única vista sirve para ambos roles. 
    En el HTML se validará mediante un {% if %} qué tablas o botones se pintan.
    """
    return render(request, 'plantillas/dashboard_local.html')

def listado_tipo_producto(request):
    tipos_bdd = TipoProducto.objects.all()
    return render(request, "TipoProducto/listadoTipoProducto.html", {'tipos': tipos_bdd})

def nuevo_tipo_producto(request):
    return render(request, 'TipoProducto/nuevoTipoProducto.html')

def guardar_tipo_producto(request):
    if request.method == 'POST':
        nombre = request.POST.get('nombre_tipo_TPR', '').strip()
        
        if not nombre:
            messages.error(request, "El nombre de la categoría no puede estar vacío.")
            return render(request, 'TipoProducto/nuevoTipoProducto.html')
        
        try:
            if TipoProducto.objects.filter(nombre_tipo_TPR__iexact=nombre).exists():
                messages.error(request, f"Ya existe una categoría llamada '{nombre}'.")
                return render(request, 'TipoProducto/nuevoTipoProducto.html')
            
            TipoProducto.objects.create(
                id_tipo_TPR=uuid.uuid4(),
                nombre_tipo_TPR=nombre
            )
            messages.success(request, "Categoría registrada exitosamente.")
            return redirect('listado_tipo_producto')
        except Exception as e:
            messages.error(request, f"Error al guardar: {e}")
    return redirect('nuevo_tipo_producto')

def editar_tipo_producto(request, id):
    tipo_editar = get_object_or_404(TipoProducto, id_tipo_TPR=id)
    return render(request, 'TipoProducto/editarTipoProducto.html', {'tipo': tipo_editar})

def proceso_actualizar_tipo_producto(request):
    if request.method == 'POST':
        id_tipo = request.POST.get('id')
        nombre = request.POST.get('nombre_tipo_TPR', '').strip()
        
        tipo_consultado = get_object_or_404(TipoProducto, id_tipo_TPR=id_tipo)
        
        if TipoProducto.objects.filter(nombre_tipo_TPR__iexact=nombre).exclude(id_tipo_TPR=id_tipo).exists():
            messages.error(request, f"Ya existe otra categoría con el nombre '{nombre}'.")
            return redirect('editar_tipo_producto', id=id_tipo)

        tipo_consultado.nombre_tipo_TPR = nombre
        tipo_consultado.save()
        messages.success(request, "Categoría actualizada correctamente.")
        return redirect('listado_tipo_producto')
    return redirect('listado_tipo_producto')

def eliminar_tipo_producto(request, id):
    try:
        tipo_eliminar = get_object_or_404(TipoProducto, id_tipo_TPR=id)
        tipo_eliminar.delete()
        messages.success(request, "Categoría eliminada.")
    except IntegrityError:
        messages.error(request, "No se puede eliminar: existen productos asociados a esta categoría.")
    return redirect('listado_tipo_producto')

def listado_productos(request):
    productos_bdd = Producto.objects.all()
    return render(request, "Producto/listadoProducto.html", {'productos': productos_bdd})

def nuevo_producto(request):
    tipos = TipoProducto.objects.all()
    return render(request, 'Producto/nuevoProducto.html', {'tipos_productos': tipos})

def guardar_producto(request):
    if request.method == 'POST':
        id_tipo = request.POST.get('tipo_producto_PRO')
        nombre = request.POST.get('nombre_PRO', '').strip()
        descripcion = request.POST.get('descripcion_PRO', '').strip()
        precio = request.POST.get('precio_alquiler_PRO')
        stock = request.POST.get('stock_total_PRO')
        disponible = request.POST.get('disponible_PRO') == 'True'
        imagen = request.FILES.get('imagen_PRO')

        try:
            tipo_obj = get_object_or_404(TipoProducto, id_tipo_TPR=id_tipo)
            
            Producto.objects.create(
                id_producto_PRO=uuid.uuid4(),
                tipo_producto_PRO=tipo_obj,
                nombre_PRO=nombre,
                descripcion_PRO=descripcion,
                precio_alquiler_PRO=precio,
                stock_total_PRO=stock,
                disponible_PRO=disponible,
                imagen_PRO=imagen
            )
            messages.success(request, "Producto guardado exitosamente.")
            return redirect('listado_productos')
        except Exception as e:
            messages.error(request, f"Error al guardar producto: {e}")
            return redirect('nuevo_producto')
    return redirect('nuevo_producto')

def editar_producto(request, id):
    producto_editar = get_object_or_404(Producto, id_producto_PRO=id)
    tipos = TipoProducto.objects.all()
    return render(request, 'Producto/editarProducto.html', {
        'producto': producto_editar,
        'tipos_productos': tipos
    })

def proceso_actualizar_producto(request):
    if request.method == 'POST':
        id_prod = request.POST.get('id') or request.GET.get('id')
        if not id_prod:
            messages.error(request, "Error de sistema: No se pudo recuperar el identificador del producto.")
            return redirect('listado_productos')
        producto = get_object_or_404(Producto, id_producto_PRO=id_prod)
        id_tipo = request.POST.get('tipo_producto_PRO')
        producto.tipo_producto_PRO = get_object_or_404(TipoProducto, id_tipo_TPR=id_tipo)
        producto.nombre_PRO = request.POST.get('nombre_PRO', '').strip()
        producto.descripcion_PRO = request.POST.get('descripcion_PRO', '').strip()
        producto.precio_alquiler_PRO = request.POST.get('precio_alquiler_PRO')
        producto.stock_total_PRO = request.POST.get('stock_total_PRO')
        nueva_imagen = request.FILES.get('imagen_PRO')
        if nueva_imagen:
            producto.imagen_PRO = nueva_imagen
        
        producto.save()
        messages.success(request, "Producto actualizado correctamente.")
        return redirect('listado_productos')
        
    return redirect('listado_productos')

def eliminar_producto(request, id):
    try:
        producto = get_object_or_404(Producto, id_producto_PRO=id)
        producto.delete()
        messages.success(request, "Producto eliminado correctamente.")
    except Exception as e:
        messages.error(request, f"No se pudo eliminar: {e}")
    return redirect('listado_productos')

def productos_por_categoria(request, id_tipo):
    categoria = get_object_or_404(TipoProducto, id_tipo_TPR=id_tipo)
    productos_filtrados = Producto.objects.filter(tipo_producto_PRO=categoria, disponible_PRO=True)
    
    return render(request, 'plantillas/productos_categoria.html', {
        'categoria': categoria,
        'productos': productos_filtrados
    })

def listado_imagenes_producto(request, id_producto):
    producto_obj = get_object_or_404(Producto, id_producto_PRO=id_producto)
    imagenes_galeria = ImagenProducto.objects.filter(producto_IMG=producto_obj)
    
    return render(request, "imagen/listado_imagenes_producto.html", {
        'producto': producto_obj,
        'imagenes': imagenes_galeria
    })

def nuevo_imagen_producto(request, id_producto):
    producto_obj = get_object_or_404(Producto, id_producto_PRO=id_producto)
    return render(request, 'imagen/nuevo_imagen_producto.html', {'producto': producto_obj})

def guardar_imagen_producto(request):
    if request.method == 'POST':
        id_prod = request.POST.get('producto_IMG')
        imagen_archivo = request.FILES.get('imagen_adicional_IMG')

        try:
            producto_obj = get_object_or_404(Producto, id_producto_PRO=id_prod)
            
            if not imagen_archivo:
                messages.error(request, "Debe seleccionar un archivo de imagen válido.")
                return redirect('nuevo_imagen_producto', id_producto=id_prod)

            ImagenProducto.objects.create(
                id_imagen_IMG=uuid.uuid4(),
                producto_IMG=producto_obj,
                imagen_adicional_IMG=imagen_archivo
            )
            messages.success(request, "Imagen agregada a la galería de forma exitosa.")
            return redirect('listado_imagenes_producto', id_producto=id_prod)
            
        except Exception as e:
            messages.error(request, f"Error al guardar la imagen: {e}")
            return redirect('listado_productos')
            
    return redirect('listado_productos')

def editar_imagen_producto(request, id):
    imagen_editar = get_object_or_404(ImagenProducto, id_imagen_IMG=id)
    return render(request, 'imagen/editar_imagen_producto.html', {'imagen': imagen_editar})

def proceso_actualizar_imagen_producto(request):
    if request.method == 'POST':
        id_img = request.POST.get('id')
        nueva_foto = request.FILES.get('imagen_adicional_IMG')
        
        imagen_obj = get_object_or_404(ImagenProducto, id_imagen_IMG=id_img)
        id_prod = imagen_obj.producto_IMG.id_producto_PRO 

        if nueva_foto:
            imagen_obj.imagen_adicional_IMG = nueva_foto
            imagen_obj.save()
            messages.success(request, "Imagen de la galería actualizada correctamente.")
        else:
            messages.error(request, "No se seleccionó ningún archivo nuevo para actualizar.")
            
        return redirect('listado_imagenes_producto', id_producto=id_prod)
        
    return redirect('listado_productos')

def eliminar_imagen_producto(request, id):
    try:
        imagen_eliminar = get_object_or_404(ImagenProducto, id_imagen_IMG=id)
        id_prod = imagen_eliminar.producto_IMG.id_producto_PRO 
        
        imagen_eliminar.delete()
        messages.success(request, "Imagen eliminada de la galería correctamente.")
        return redirect('listado_imagenes_producto', id_producto=id_prod)
    except Exception as e:
        messages.error(request, f"No se pudo eliminar la imagen: {e}")
        return redirect('listado_productos')
    
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Producto, Reserva, DetalleReserva
from datetime import datetime
def agregar_al_carrito(request, id_producto):
    producto = get_object_or_404(Producto, id_producto_PRO=id_producto)
    
    if request.method == 'POST':
        cantidad = int(request.POST.get('cantidad', 1))
        
        if cantidad > producto.stock_total_PRO:
            messages.error(request, f"Lo sentimos, solo disponemos de {producto.stock_total_PRO} unidades de {producto.nombre_PRO}.")
            return redirect(request.META.get('HTTP_REFERER', 'H1'))
        if 'carrito' not in request.session:
            request.session['carrito'] = {}
            
        carrito = request.session['carrito']
        id_prod_str = str(id_producto)
        if id_prod_str in carrito:
            nueva_cantidad = carrito[id_prod_str]['cantidad'] + cantidad
            if nueva_cantidad > producto.stock_total_PRO:
                messages.error(request, f"No puedes añadir más unidades. Supera el stock de {producto.stock_total_PRO} u.")
                return redirect('ver_carrito')
            carrito[id_prod_str]['cantidad'] = nueva_cantidad
        else:
            carrito[id_prod_str] = {
                'nombre': producto.nombre_PRO,
                'precio': float(producto.precio_alquiler_PRO),
                'cantidad': cantidad,
                'imagen_url': producto.imagen_PRO.url if producto.imagen_PRO else '',
            }
            
        request.session.modified = True
        messages.success(request, f"Se añadió {producto.nombre_PRO} al carrito.")
        return redirect('ver_carrito')

    return redirect('H1')

def ver_carrito(request):
    carrito = request.session.get('carrito', {})
    total_carrito = 0
    
    for item in carrito.values():
        total_carrito += item['precio'] * item['cantidad']
        
    return render(request, 'reservas/carrito.html', {
        'carrito': carrito,
        'total_carrito': total_carrito
    })

def eliminar_del_carrito(request, id_producto):
    carrito = request.session.get('carrito', {})
    id_prod_str = str(id_producto)
    if id_prod_str in carrito:
        del carrito[id_prod_str]
        request.session.modified = True
        messages.info(request, "Producto retirado del carrito.")
    return redirect('ver_carrito')

@login_required
def completar_reserva(request):
    carrito = request.session.get('carrito', {})
    
    if not carrito:
        messages.warning(request, "Tu carrito está vacío.")
        return redirect('H1')
        
    if request.method == 'POST':
        fecha_evento_str = request.POST.get('fecha_evento')
        if not fecha_evento_str:
            messages.error(request, "Por favor, selecciona la fecha de tu evento.")
            return redirect('completar_reserva')
            
        total_global = sum(item['precio'] * item['cantidad'] for item in carrito.values())
        
        reserva = Reserva.objects.create(
            usuario_RES=request.user,
            fecha_evento_RES=datetime.strptime(fecha_evento_str, '%Y-%m-%d').date(),
            total_RES=total_global,
            estado_RES='PENDIENTE' 
        )
        
        for id_prod, item in carrito.items():
            producto = get_object_or_404(Producto, id_producto_PRO=id_prod)
            DetalleReserva.objects.create(
                reserva_DET=reserva,
                producto_DET=producto,
                cantidad_DET=item['cantidad'],
                precio_unitario_DET=item['precio']
            )
        request.session['carrito'] = {}
        request.session.modified = True
        
        messages.success(request, "¡Tu solicitud ha sido enviada al administrador! Nos comunicaremos contigo pronto para coordinar el pago.")
        return redirect('ver_comprobante', id_reserva=reserva.id_reserva_RES)
    total_carrito = sum(item['precio'] * item['cantidad'] for item in carrito.values())
    return render(request, 'reservas/revisar_reserva.html', {
        'carrito': carrito,
        'total_carrito': total_carrito,
        'perfil': getattr(request.user, 'perfil', None) 
    })
@login_required
@user_passes_test(lambda u: u.is_staff)
def cambiar_estado_reserva(request, id_reserva, nuevo_estado):
    reserva = get_object_or_404(Reserva, id_reserva_RES=id_reserva)
    
    if nuevo_estado == 'CONFIRMADA' and reserva.estado_RES == 'PENDIENTE':
        for detalle in reserva.detalles.all():
            if detalle.producto_DET.stock_total_PRO < detalle.cantidad_DET:
                messages.error(request, f"No hay suficiente stock de {detalle.producto_DET.nombre_PRO}.")
                return redirect('ver_comprobante', id_reserva=reserva.id_reserva_RES)
        for detalle in reserva.detalles.all():
            prod = detalle.producto_DET
            prod.stock_total_PRO -= detalle.cantidad_DET
            if prod.stock_total_PRO == 0:
                prod.disponible_PRO = False
            prod.save()
            
        reserva.estado_RES = 'CONFIRMADA'
        reserva.save()
        messages.success(request, "Reserva confirmada. El inventario ha sido descontado.")
        
    elif nuevo_estado == 'CANCELADA':
        if reserva.estado_RES == 'CONFIRMADA':
            for detalle in reserva.detalles.all():
                prod = detalle.producto_DET
                prod.stock_total_PRO += detalle.cantidad_DET
                prod.disponible_PRO = True
                prod.save()
                
        reserva.estado_RES = 'CANCELADA'
        reserva.save()
        messages.info(request, "La reserva ha sido cancelada.")
        
    return redirect('ver_comprobante', id_reserva=reserva.id_reserva_RES)

def ver_comprobante(request, id_reserva):
    from django.http import HttpResponse
    return HttpResponse(f"Aquí se mostrará el comprobante de la reserva: {id_reserva}")

def aumentar_cantidad_carrito(request, id_producto):
    carrito = request.session.get('carrito', {})
    id_prod_str = str(id_producto)
    
    producto = get_object_or_404(Producto, id_producto_PRO=id_producto)
    
    if id_prod_str in carrito:
        if carrito[id_prod_str]['cantidad'] < producto.stock_total_PRO:
            carrito[id_prod_str]['cantidad'] += 1
            request.session.modified = True
            messages.success(request, f"Cantidad de {producto.nombre_PRO} actualizada.")
        else:
            messages.warning(request, f"No puedes alquilar más unidades. El stock máximo es de {producto.stock_total_PRO} u.")
            
    return redirect('ver_carrito')


def disminuir_cantidad_carrito(request, id_producto):
    carrito = request.session.get('carrito', {})
    id_prod_str = str(id_producto)
    
    if id_prod_str in carrito:
        if carrito[id_prod_str]['cantidad'] > 1:
            carrito[id_prod_str]['cantidad'] -= 1
            request.session.modified = True
        else:
            del carrito[id_prod_str]
            request.session.modified = True
            messages.info(request, "Producto retirado del carrito.")
            
    return redirect('ver_carrito')


from .forms import ConfirmarReservaForm
from decimal import Decimal

def completar_reserva(request):
    if not request.user.is_authenticated:
        messages.warning(request, "⚠️ Para generar tu orden de alquiler y subir tu comprobante, primero debes ingresar al sistema. Si no tienes cuenta, puedes registrarte.")
        
        return redirect(f'/login/?next={request.path}')

    carrito = request.session.get('carrito', {})
    
    if not carrito:
        messages.error(request, "Tu carrito está vacío, añade productos antes de reservar.")
        return redirect('H1')
    
    total_carrito = 0
    for item in carrito.values():
        total_carrito += Decimal(str(item['precio'])) * item['cantidad']
    
    if request.method == 'POST':
        form = ConfirmarReservaForm(request.POST, request.FILES)
        if form.is_valid():
            reserva = form.save(commit=False)
            reserva.usuario_RES = request.user
            reserva.total_RES = total_carrito
            reserva.estado_RES = 'PAGO_REVISAR'
            reserva.save()
            
            for producto_id, item in carrito.items():
                producto = get_object_or_404(Producto, pk=producto_id)
                DetalleReserva.objects.create(
                    reserva_DET=reserva,
                    producto_DET=producto,
                    cantidad_DET=item['cantidad'],
                    precio_unitario_DET=Decimal(str(item['precio']))
                )
            
            request.session['carrito'] = {}
            request.session.modified = True
            
            messages.success(request, "¡Tu comprobante ha sido subido con éxito! El administrador validará tu pago para enviar el mobiliario a bodega.")
            return redirect('H1')
            
    else:
        form = ConfirmarReservaForm()
        
    return render(request, 'cliente/confirmar_reserva.html', {
        'form': form,
        'carrito': carrito,
        'total_carrito': total_carrito
    })

from django.contrib.auth.decorators import user_passes_test
from .models import Reserva, ControlLogistica
from django.utils import timezone

def es_superadmin(user):
    return user.is_authenticated and (user.tipo_usuario == 'SUPER_ADMIN' or user.is_superuser)

@user_passes_test(es_superadmin, login_url='login')
def revisar_pagos_admin(request):
    reservas_pendientes = Reserva.objects.filter(estado_RES='PAGO_REVISAR').order_by('-fecha_creacion_RES')
    return render(request, 'plantillas/admin_revisar_pagos.html', {
        'reservas': reservas_pendientes
    })

from django.db import transaction 

@user_passes_test(es_superadmin, login_url='login')
def aprobar_pago_admin(request, reserva_id):
    if request.method == 'POST':
        reserva = get_object_or_404(Reserva, pk=reserva_id)
        
        with transaction.atomic():
            reserva.estado_RES = 'CONFIRMADA'
            reserva.save()
            detalles = reserva.detalles.all()
            for detalle in detalles:
                producto = detalle.producto_DET
                
                producto.stock_total_PRO -= detalle.cantidad_DET
                
                if producto.stock_total_PRO <= 0:
                    producto.stock_total_PRO = 0
                    producto.disponible_PRO = False
                
                producto.save() 
        
            ControlLogistica.objects.get_or_create(
                reserva=reserva,
                defaults={'estado_logistica': 'POR_DESPACHAR'}
            )
            
        messages.success(request, f"¡Reserva #{str(reserva.id_reserva_RES)[:8]} aprobada! El inventario ha sido actualizado y la orden fue enviada a Bodega.")
    
    return redirect('revisar_pagos_admin')

@login_required(login_url='login')
def panel_bodega_despacho(request):
    if request.user.tipo_usuario != 'SUPER_ADMIN' and (not hasattr(request.user, 'personal_profile') or request.user.personal_profile.subtipo_personal != 'BODEGUERO'):
        messages.error(request, "No tienes permisos para acceder a la gestión de bodega.")
        return redirect('H1')

    ordenes_pendientes = ControlLogistica.objects.filter(estado_logistica='POR_DESPACHAR').order_by('reserva__fecha_evento_RES')
    
    choferes = Usuario.objects.filter(personal_profile__subtipo_personal='CHOFER')

    return render(request, 'plantillas/bodega_despacho.html', {
        'ordenes': ordenes_pendientes,
        'choferes': choferes
    })

@login_required(login_url='login')
def procesar_despacho_bodega(request, logistica_id):
    if request.method == 'POST':
        logistica = get_object_or_404(ControlLogistica, pk=logistica_id)
        chofer_id = request.POST.get('chofer_asignado')

        if not chofer_id:
            messages.error(request, "Debes asignar un chofer obligatoriamente para autorizar la salida.")
            return redirect('panel_bodega_despacho')

        chofer = get_object_or_404(Usuario, pk=chofer_id)
    
        logistica.chofer_asignado = chofer
        logistica.bodeguero_despacho = request.user
        logistica.estado_logistica = 'EN_TRANSITO'
        logistica.fecha_despacho_bodega = timezone.now()
        logistica.save()

        messages.success(request, f"¡Orden #{str(logistica.reserva.id_reserva_RES)[:8]} despachada! El chofer {chofer.get_full_name()} ha sido notificado para la ruta.")
        
    return redirect('panel_bodega_despacho')

@login_required
def listado_clientes_admin(request):
    clientes = Usuario.objects.filter(tipo_usuario='CLIENTE').select_related('cliente_profile')
    
    return render(request, 'cliente/listado_clientes.html', {
        'clientes': clientes
    })