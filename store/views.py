from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST
from django.db import transaction

from .models import Category, Favorite, Order, OrderItem, Product


def cart_data(request):
    raw_cart = request.session.get('cart', {})
    cart = {}
    for product_id, quantity in raw_cart.items():
        product = Product.objects.filter(pk=int(product_id), is_active=True).first()
        if product:
            cart[str(product.pk)] = {
                'product': product,
                'quantity': int(quantity),
                'subtotal': product.price * int(quantity),
            }
    total = sum(item['subtotal'] for item in cart.values())
    count = sum(item['quantity'] for item in cart.values())
    return cart, total, count


def home(request):
    query = request.GET.get('q', '').strip()
    products = Product.objects.filter(is_active=True).select_related('category')
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(category__name__icontains=query)
        )
    cart, total, cart_count = cart_data(request)
    return render(request, 'store/index.html', {
        'products': products,
        'query': query,
        'categories': Category.objects.all(),
        'cart_count': cart_count,
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    related = Product.objects.filter(is_active=True, category=product.category).exclude(pk=product.pk)[:4]
    cart, total, cart_count = cart_data(request)
    return render(request, 'store/product_detail.html', {
        'product': product,
        'related': related,
        'cart_count': cart_count,
    })


def category(request, slug):
    category_obj = get_object_or_404(Category, slug=slug)
    products = category_obj.products.filter(is_active=True)
    cart, total, cart_count = cart_data(request)
    return render(request, 'store/category.html', {
        'category': category_obj,
        'products': products,
        'cart_count': cart_count,
    })


@require_POST
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    cart = request.session.get('cart', {})
    key = str(product.pk)
    quantity = int(request.POST.get('quantity', 1))
    cart[key] = cart.get(key, 0) + max(quantity, 1)
    request.session['cart'] = cart
    request.session.modified = True
    messages.success(request, 'Mahsulot savatga qo‘shildi.')
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(next_url)


@require_POST
def update_cart(request, pk):
    cart = request.session.get('cart', {})
    key = str(pk)
    quantity = int(request.POST.get('quantity', 1))
    if quantity > 0:
        cart[key] = quantity
    else:
        cart.pop(key, None)
    request.session['cart'] = cart
    request.session.modified = True
    return redirect('cart')


def cart(request):
    cart, total, cart_count = cart_data(request)
    return render(request, 'store/cart.html', {
        'cart': cart.values(),
        'total': total,
        'cart_count': cart_count,
    })


@require_POST
def toggle_favorite(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    if request.user.is_authenticated:
        favorite = Favorite.objects.filter(user=request.user, product=product)
        if favorite.exists():
            favorite.delete()
            messages.info(request, 'Sevimlilardan olib tashlandi.')
        else:
            Favorite.objects.create(user=request.user, product=product)
            messages.success(request, 'Sevimlilarga qo‘shildi.')
    else:
        ids = set(request.session.get('favorites', []))
        if str(product.pk) in ids:
            ids.remove(str(product.pk))
        else:
            ids.add(str(product.pk))
        request.session['favorites'] = list(ids)
        request.session.modified = True
    return redirect(request.POST.get('next') or request.META.get('HTTP_REFERER') or '/')


@login_required
def favorites(request):
    products = Product.objects.filter(favorited_by__user=request.user, is_active=True)
    cart, total, cart_count = cart_data(request)
    return render(request, 'store/favorites.html', {'products': products, 'cart_count': cart_count})


def checkout(request):
    cart, total, cart_count = cart_data(request)
    if not cart:
        messages.info(request, 'Savat bo‘sh.')
        return redirect('cart')
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        payment = request.POST.get('payment', 'cash')
        if not all((full_name, phone, address)):
            messages.error(request, 'Ism, telefon va manzilni to‘ldiring.')
        else:
            with transaction.atomic():
                order = Order.objects.create(
                    user=request.user if request.user.is_authenticated else None,
                    full_name=full_name,
                    phone=phone,
                    address=address,
                    payment=payment,
                    total=total,
                )
                for item in cart.values():
                    OrderItem.objects.create(
                        order=order,
                        product=item['product'],
                        name=item['product'].name,
                        price=item['product'].price,
                        quantity=item['quantity'],
                    )
            request.session['cart'] = {}
            request.session.modified = True
            messages.success(request, f'Buyurtma #{order.pk} qabul qilindi.')
            return redirect('order_success', pk=order.pk)
    return render(request, 'store/checkout.html', {
        'cart': cart.values(),
        'total': total,
        'cart_count': cart_count,
    })


def order_success(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if order.user and request.user.is_authenticated and order.user != request.user:
        return redirect('home')
    return render(request, 'store/order_success.html', {'order': order})


@login_required
def orders(request):
    return render(request, 'store/orders.html', {
        'orders': request.user.orders.order_by('-created_at'),
    })


def register(request):
    form = UserCreationForm()
    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        username = phone.replace('+', '').replace(' ', '')
        if not request.POST.get('full_name', '').strip():
            messages.error(request, 'Ism familiyangizni kiriting.')
        elif not phone or len(username) < 9:
            messages.error(request, 'Telefon raqamini to‘liq kiriting.')
        elif len(password) < 6:
            messages.error(request, 'Parol kamida 6 ta belgidan iborat bo‘lishi kerak.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Bu telefon raqami ro‘yxatdan o‘tgan.')
        else:
            user = User.objects.create_user(username=username, password=password)
            user.first_name = request.POST.get('full_name', '').strip()
            user.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, 'Telefon raqam orqali akkaunt yaratildi.')
            return redirect('home')
    return render(request, 'store/auth.html', {'form': form, 'mode': 'register'})


def login_view(request):
    form = AuthenticationForm(request)
    if request.method == 'POST':
        login_value = request.POST.get('phone') or request.POST.get('username', '')
        password = request.POST.get('password', '')
        username = login_value.strip().replace('+', '').replace(' ', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect(request.POST.get('next') or 'home')
        messages.error(request, 'Telefon raqam yoki parol noto‘g‘ri.')
    return render(request, 'store/auth.html', {'form': form, 'mode': 'login'})


@login_required
def logout_view(request):
    logout(request)
    return redirect('home')


def google_login(request):
    from allauth.socialaccount.models import SocialApp
    from django.contrib.sites.models import Site

    app = SocialApp.objects.filter(provider='google').first()
    if not app:
        messages.error(request, 'Google login sozlanmagan: admin panelda Google Client ID va Secret qo‘shing.')
        return redirect('login')

    site = Site.objects.get_current()
    if not app.sites.filter(pk=site.pk).exists():
        app.sites.add(site)
    return redirect('/accounts/google/login/?process=login')

# Create your views here.
