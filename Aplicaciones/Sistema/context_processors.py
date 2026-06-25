from .models import TipoProducto

def menu_categorias(request):
    categorias = TipoProducto.objects.all()
    return {
        'lista_categorias': categorias
    }

def carrito_global(request):
    """Calcula la cantidad total de artículos en el carrito de sesión"""
    carrito = request.session.get('carrito', {})
    total_items = 0
    
    for item in carrito.values():
        total_items += item['cantidad']
        
    return {
        'cantidad_carrito_global': total_items
    }