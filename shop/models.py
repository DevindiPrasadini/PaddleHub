
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.models import User


# Product model
class Product(models.Model):

    PRODUCT_TYPES = [
        ('Canoe', 'Canoe'),
        ('Kayak', 'Kayak'),
    ]

    CONSTRUCTION_TYPES = [
        ('Polyethylene', 'Polyethylene'),
        ('Fibreglass', 'Fibreglass'),
        ('Composite', 'Composite'),
        ('Inflatable', 'Inflatable'),
        ('Other', 'Other'),
    ]

    make = models.CharField(max_length=100)
    model = models.CharField(max_length=100)

    product_type = models.CharField(
        max_length=20,
        choices=PRODUCT_TYPES
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    construction_type = models.CharField(
        max_length=50,
        choices=CONSTRUCTION_TYPES
    )

    other_construction_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="Enter the construction type if you selected Other."
    )

    image = models.ImageField(upload_to='products/')

    description = models.TextField()

    stock_quantity = models.PositiveIntegerField(default=1)

    is_available = models.BooleanField(default=True)

    @property
    def display_construction_type(self):
        if self.construction_type == 'Other' and self.other_construction_type:
            return self.other_construction_type
        return self.get_construction_type_display()

    def clean(self):
        if self.construction_type == 'Other' and not self.other_construction_type.strip():
            raise ValidationError({
                'other_construction_type': 'Please enter the construction type.'
            })

        if self.construction_type != 'Other':
            self.other_construction_type = ''

    def __str__(self):
        return f"{self.make} {self.model}"


# Trial booking model
class TrialBooking(models.Model):

    customer_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='trial_booking'
    )

    booking_date = models.DateField()
    participants = models.PositiveIntegerField(default=1)
    message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.booking_date:
            if self.booking_date.weekday() != 5:
                raise ValidationError(
                    "Trial sessions are only available on Saturdays."
                )

            if self.booking_date <= timezone.localdate():
                raise ValidationError(
                    "Please select a future date."
                )

    def __str__(self):
        return f"{self.customer_name} - {self.product}"


# Enquiry model
class Enquiry(models.Model):

    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.subject


# Order model
class Order(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='orders',
        null=True,
        blank=True
    )

    ORDER_STATUS = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Dispatched', 'Dispatched'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    PAYMENT_METHODS = [
        ('COD', 'Cash on Delivery'),
    ]

    customer_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    delivery_address = models.TextField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS,
        default='COD'
    )

    status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS,
        default='Pending'
    )

    total_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.id} - {self.customer_name}"


# Order item model
class OrderItem(models.Model):

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items'
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True
    )

    product_name = models.CharField(max_length=200)

    quantity = models.PositiveIntegerField(default=1)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"
