
from .models import Product, Order, OrderItem
from django.shortcuts import render,redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from decimal import Decimal
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required

from .forms import EnquiryForm, TrialBookingForm
import random
import io
import secrets
import string

from PIL import Image, ImageDraw, ImageFont
from django.http import HttpResponse, JsonResponse

from django.core.mail import send_mail
from django.core.exceptions import ValidationError

def home(request):
   
    products = Product.objects.all()
    return render(request, 'shop/home.html', {
        'products' : products
    })



def product_list(request):

    # Only display products that are available and have stock.
    products = Product.objects.filter(
        is_available=True,
        stock_quantity__gt=0
    )

    # Filter by make
    make = request.GET.get('make')
    if make:
        products = products.filter(make=make)

    # Filter by construction type
    construction = request.GET.get('construction')
    if construction:
        products = products.filter(construction_type=construction)

    # Filter by minimum price
    min_price = request.GET.get('min_price')
    if min_price:
        products = products.filter(price__gte=min_price)

    # Filter by maximum price
    max_price = request.GET.get('max_price')
    if max_price:
        products = products.filter(price__lte=max_price)

    # Sort by price
    sort = request.GET.get('sort')
    if sort == 'low':
        products = products.order_by('price')
    elif sort == 'high':
        products = products.order_by('-price')

    # Get available filter options
    makes = Product.objects.filter(
        is_available=True,
        stock_quantity__gt=0
    ).values_list('make', flat=True).distinct()

    constructions = Product.objects.filter(
        is_available=True,
        stock_quantity__gt=0
    ).values_list('construction_type', flat=True).distinct()

    return render(request, 'shop/product_list.html', {
        'products': products,
        'makes': makes,
        'constructions': constructions,
    })


def product_detail(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True,
        stock_quantity__gt=0
    )

    return render(request, 'shop/product_detail.html', {
        'product': product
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

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    return render(request, 'shop/order_detail.html', {
        'order': order
    })

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                'Your account was created successfully! Please log in.'
            )

            return redirect('login')

    else:
        form = UserCreationForm()

    return render(request, 'shop/register.html', {
        'form': form
    }) 

CAPTCHA_CHARS = ''.join(
    c for c in string.ascii_uppercase + string.digits if c not in 'O0I1'
)


def new_captcha(request):
    """Generate a fresh 6-character CAPTCHA code and store it in the session."""
    request.session['captcha_code'] = ''.join(
        secrets.choice(CAPTCHA_CHARS) for _ in range(6)
    )


def captcha_image(request):
    code = request.session.get('captcha_code')

    if not code:
        return HttpResponse(status=404)

    width, height = 260, 90

    image = Image.new('RGB', (width, height), '#eeeeee')
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype('arial.ttf', 42)
    except OSError:
        font = ImageFont.load_default()

    # noise lines
    for _ in range(7):
        x1 = secrets.randbelow(width)
        y1 = secrets.randbelow(height)
        x2 = secrets.randbelow(width)
        y2 = secrets.randbelow(height)
        draw.line((x1, y1, x2, y2), fill='#999999', width=2)

    # characters
    for index, character in enumerate(code):
        x = 15 + index * 39
        y = secrets.randbelow(15) + 15
        draw.text((x, y), character, font=font, fill='#263b55')

    # noise dots
    for _ in range(80):
        x = secrets.randbelow(width)
        y = secrets.randbelow(height)
        draw.point((x, y), fill='#777777')

    image_buffer = io.BytesIO()
    image.save(image_buffer, format='PNG')

    response = HttpResponse(
        image_buffer.getvalue(),
        content_type='image/png'
    )
    response['Content-Disposition'] = 'inline'
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate'

    return response



def enquiry(request):
    is_ajax = (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )

    if request.method == 'POST':
        form = EnquiryForm(request.POST)

        captcha_answer = request.POST.get(
            'captcha_answer', ''
        ).strip().upper()

        correct_answer = request.session.get('captcha_code', '')

        # Validate CAPTCHA
        if not correct_answer or captcha_answer != correct_answer:

            new_captcha(request)

            message_text = 'Incorrect CAPTCHA. Please try again.'

            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': message_text,
                    'refresh_captcha': True
                }, status=400)

            messages.error(request, message_text)

        # Validate form and save enquiry
        elif form.is_valid():

            enquiry_record = form.save()

            # Send email notification
            send_mail(
                subject=f'New PaddleHub Enquiry: {enquiry_record.subject}',

                message=(
                    f'Name: {enquiry_record.name}\n'
                    f'Email: {enquiry_record.email}\n'
                    f'Subject: {enquiry_record.subject}\n\n'
                    f'Message:\n{enquiry_record.message}'
                ),

                from_email=None,

                recipient_list=['paddlehub@example.com'],

                fail_silently=False,
            )

            new_captcha(request)

            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': 'Your enquiry has been submitted successfully!',
                    'refresh_captcha': True
                })

            messages.success(
                request,
                'Your enquiry has been submitted successfully!'
            )

            return redirect('enquiry')

        # Invalid form
        else:
            new_captcha(request)

            message_text = (
                'Please check your enquiry details and try again.'
            )

            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'message': message_text,
                    'errors': form.errors.get_json_data(),
                    'refresh_captcha': True
                }, status=400)

            messages.error(request, message_text)

    else:
        form = EnquiryForm()
        new_captcha(request)

    return render(request, 'shop/enquiry.html', {
        'form': form
    })


def trial_booking(request, product_id=None):
    selected_product = None

    if product_id is not None:
        selected_product = get_object_or_404(Product, id=product_id)

        if not selected_product.is_available or selected_product.stock_quantity <= 0:
            messages.error(
                request,
                'Trial bookings are unavailable for out-of-stock products.'
            )
            return redirect('product_detail', product_id=selected_product.id)

    if request.method == 'POST':
        form = TrialBookingForm(request.POST)

        if form.is_valid():
            product = form.cleaned_data.get('product')

            if product and (
                not product.is_available or product.stock_quantity <= 0
            ):
                form.add_error(
                    'product',
                    'Trial bookings are unavailable for out-of-stock products.'
                )

            elif selected_product and product != selected_product:
                form.add_error(
                    'product',
                    'Please select the product you are booking a trial for.'
                )

            else:
                booking = form.save(commit=False)

                try:
                    booking.full_clean()
                    booking.save()

                    messages.success(
                        request,
                        'Your trial booking has been submitted successfully!'
                    )

                    return redirect('trial_booking_success')

                except ValidationError as error:
                    for message in error.messages:
                        form.add_error('booking_date', message)

    else:
        if selected_product:
            form = TrialBookingForm(
                initial={'product': selected_product}
            )
        else:
            form = TrialBookingForm()

    return render(
        request,
        'shop/trial_booking.html',
        {'form': form}
    )


def trial_booking_success(request):
    return render(request, 'shop/trial_booking_success.html')
