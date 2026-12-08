from django.contrib import admin
from .models import Product,TrialBooking,Enquiry,Order,OrderItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('make', 'model', 'product_type', 'price','construction_type','stock_quantity','is_available')
    list_filter = ('product_type', 'construction_type', 'is_available')
    search_fields = ('make','model')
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
    list_display = ('id','customer_name','total_price','status','payment_method','created_at')
    list_filter = ('status','payment_method')
    search_fields = ('customer_name','email')
    inlines = [OrderItemInline]

@admin.register(TrialBooking)
class TrailBookingAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'product','booking_date','participants','phone','created_at')
    list_filter = ('booking_date','product')
    search_fields = ('customer_name','email','phone')
    ordering = ('booking_date',)