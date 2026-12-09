
from .models import Product, Order, OrderItem
from django.shortcuts import render,redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from decimal import Decimal
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages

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

@login_required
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

@login_required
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

@login_required
def remove_from_cart(request, product_id):
     cart = request.session.get('cart', {})

     product_id = str(product_id)

     if product_id in cart:
          del cart[product_id]

     request.session['cart'] = cart

     return redirect('cart')

@login_required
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

@login_required
def checkout(request):
     cart_data = request.session.get('cart', {})

     if not cart_data:
          messages.error(request, "Your shopping cart is empty.")
          return redirect('cart')

     cart_items = []
     total = Decimal('0.00')

     #prepare cart details
     for product_id, quantity in cart_data.items():
          product = get_object_or_404(Product, id=product_id)

          subtotal = product.price * quantity
          total += subtotal

          cart_items.append({
               'product' : product,
               'quantity' : quantity,
               'subtotal' : subtotal
          })

     if request.method == 'POST':

               customer_name = request.POST.get('customer_name', '').strip()
               email = request.POST.get('email','').strip()
               phone = request.POST.get('phone','').strip()
               delivery_address = request.POST.get('delivery_address','').strip()

               if not all([customer_name, email,phone,delivery_address]):
                    messages.error(request, "Please complete all delivery details.")

                    return render(request, 'shop/checkout.html',{
                         'cart_items' : cart_items,
                         'total' : total
                    })
               try:
                    with transaction.atomic():

                         locked_products = []

                         #check stock before creating the order
                         for product_id, quantity in cart_data.items():
                              product = Product.objects.select_for_update().get(
                                   id=product_id
                              )

                              if quantity <= 0 or quantity > product.stock_quantity:
                                   messages.error(request, f"Insufficient stock for {product.make} {product.model}.")

                                   return redirect('cart')

                              locked_products.append((product, quantity))

                         #create the order
                         order = Order.objects.create(
                                   user=request.user,
                                   customer_name=customer_name,
                                   email=email,
                                   phone=phone,
                                   delivery_address=delivery_address,
                                   payment_method='COD',
                                   total_price=total
                              )

                         #create order items and update stock
                         for product, quantity in locked_products:
                                   OrderItem.objects.create(
                                        order=order,
                                        product=product,
                                        product_name=str(product),
                                        quantity=quantity,
                                        price=product.price
                                   )
                                    #reduce product stock
                                   product.stock_quantity -=quantity

                                   if product.stock_quantity == 0:
                                        product.is_available = False

                                   product.save()

                     #clear cart after successful order
                    request.session['cart'] = {}

                    return render(request, 'shop/order_success.html', {
                                 'order' : order
                    })

               except Product.DoesNotExist:
                    messages.error(request, "Aproduct in your cart is no longer available.")

                    return redirect('cart')

     return render(request, 'shop/checkout.html', {
                    'cart_items' : cart_items,
                    'total' : total
               })

@login_required
def my_orders(request):
    orders = Order.objects.filter(
         user=request.user
    ).order_by('-created_at')

    return render(request, 'shop/my_orders.html', {
         'orders' : orders
    })

def register(request):
     form = UserCreationForm()

     if request.method == 'POST':
          form = UserCreationForm(request.POST)

          if form.is_valid():
               user = form.save()
               login(request, user)
               messages.success(request, 'Your account was created successfully!')
               return redirect('home')
          else:
               form = UserCreationForm()

     return render(request, 'shop/register.html', {'form': form})
          