from django.contrib import admin
from .models import Product,TrialBooking,Enquiry,Order,OrderItem
from .forms import ProductAdminForm

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    form = ProductAdminForm

    list_display = (
        'make',
        'model',
        'product_type',
        'construction_type',
        'other_construction_type',
        'price',
        'stock_quantity',
        'is_available'
    )

    list_filter = (
        'product_type',
        'construction_type',
        'is_available'
    )

    search_fields = ('make', 'model')

    ordering = ('price',)

@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ('name','email','subject','created_at')
    search_fields = ('name','email','subject')

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer_name',
        'email',
        'total_price',
        'status',
        'payment_method',
        'created_at'
    )

    list_filter = ('status', 'payment_method', 'created_at')

    search_fields = ('customer_name', 'email', 'phone')

    list_editable = ('status',)

    readonly_fields = ('created_at',)

    inlines = [OrderItemInline]

    ordering = ('-created_at',)



@admin.register(TrialBooking)
class TrialBookingAdmin(admin.ModelAdmin):
    list_display = (
        'customer_name',
        'email',
        'phone',
        'product',
        'booking_date',
        'participants',
        'created_at',
    )

    list_filter = ('booking_date', 'participants')
    search_fields = ('customer_name', 'email', 'phone')
    ordering = ('booking_date',)
