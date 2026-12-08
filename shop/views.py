from django.shortcuts import render
from .models import Product
from django.shortcuts import render, get_object_or_404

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