from .models import Category


def store_context(request):
    cart = request.session.get('cart', {})
    cart_count = sum(int(quantity) for quantity in cart.values())
    return {
        'categories': Category.objects.all(),
        'cart_count': cart_count,
    }
