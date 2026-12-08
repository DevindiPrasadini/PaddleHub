from django.shortcuts import render
from .models import Product
from django.shortcuts import render,redirect, get_object_or_404


def home(request):
    products = Product.objects.filter(
        is_available=True,
        stock_quantity__gt=0
    )
    return render(request, 'shop/home.html', {
        'products' : products
    })
def product_list(request):
    products = Product.objects.filter(
        is_available=True,
        stock_quantity__gt=0
    )

    #filter by make
    make = request.GET.get('make')
    if make:
        products = products.filter(make=make)

     # filter by constuction type
    construction = request.GET.get('construction')
    if construction:
        products = products.filter(construction_type=construction)

    #filter by min price
    min_price = request.GET.get('min_price')
    if min_price:
        products = products.filter(price__gte=min_price)

    #filter by max price
    max_price = request.GET.get('max_price')
    if max_price:
        products = products.filter(price__lte=max_price)

    #sort by price
    sort = request.GET.get('sort')
    if sort == 'low':
        products = products.order_by('price')
    elif sort == 'high':
        products = products.order_by('-price')

    makes = Product.objects.values_list(
        'make', flat=True
    ).distinct()

    constructions = Product.objects.values_list(
        'construction_type', flat=True
    ).distinct()

    return render(request, 'shop/product_list.html', {
        'products' : products,
        'makes' : makes,
        'constructions' : constructions,
    })

def product_detail(request, product_id):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True
    )
    return render(request, 'shop/product_detail.html',{
        'product':product
    })

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if product.stock_quantity <= 0:
        return redirect('product_detail', product_id=product.id)

    cart = request.session.get('cart', {})

    product_id = str(product.id)

    if product_id in cart:
        if cart[product_id] < product.stock_quantity:
            cart[product_id] += 1

    else:
            cart[product_id] = 1

    request.session['cart'] = cart

    return redirect('cart')

def cart(request):
        cart_data = request.session.get('cart', {})

        cart_items = []
        total = 0

        for product_id, quantity in cart_data.items():
            product = get_object_or_404(Product, id=product_id)

            subtotal = product.price * quantity
            total += subtotal

            cart_items.append({
                'product':product,
                'quantity':quantity,
                'subtotal':subtotal
            })

        context = {
                'cart_items' : cart_items,
                'total' : total
        }

        return render(request, 'shop/cart.html', context)

def remove_from_cart(request, product_id):
     cart = request.session.get('cart', {})

     product_id = str(product_id)

     if product_id in cart:
          del cart[product_id]

     request.session['cart'] = cart

     return redirect('cart')

def update_cart(request, product_id):
     if request.method == 'POST':
          cart = request.session.get('cart', {})
          product_id = str(product_id)

          product = get_object_or_404(Product, id=product_id)

          quantity = int(request.POST.get('quantity', 1))

          if quantity <= 0:
               cart.pop(product_id, None)

          elif quantity <= product.stock_quantity:
               cart[product_id] = quantity

          else:
               cart[product_id] = product.stock_quantity

          request.session['cart'] = cart
     
     return redirect('cart')