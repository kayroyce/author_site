from .models import Cart

def cart_processor(request):
    """
    Context processor to make cart available in all templates
    """
    cart = Cart(request)
    return {
        'cart': cart, 
        'cart_count': len(cart),
        'cart_total': cart.get_final_total(request.session.get('shipping_method', 'STANDARD'))
    }
