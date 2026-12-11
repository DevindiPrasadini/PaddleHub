
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from django.contrib.admin.sites import site
from django.core import mail
from django.core.exceptions import ValidationError

from datetime import date, timedelta

from .models import (
    Product,
    Order,
    OrderItem,
    Enquiry,
    TrialBooking
)

from .admin import OrderItemInline


# =====================================================
# PRODUCT MODEL TESTS
# =====================================================

class ProductModelTests(TestCase):

    def setUp(self):
        self.product = Product.objects.create(
            make="Aqua",
            model="Explorer 300",
            product_type="Kayak",
            price=75000,
            construction_type="Polyethylene",
            description="A beginner-friendly kayak.",
            stock_quantity=10,
            is_available=True
        )

    def test_product_creation(self):
        self.assertEqual(self.product.make, "Aqua")
        self.assertEqual(self.product.model, "Explorer 300")
        self.assertEqual(self.product.price, 75000)

    def test_product_is_available(self):
        self.assertTrue(self.product.is_available)

    def test_product_stock_quantity(self):
        self.assertEqual(self.product.stock_quantity, 10)


# =====================================================
# PRODUCT CONSTRUCTION TYPE TESTS
# =====================================================

class ProductConstructionTypeTests(TestCase):

    def create_product(self, construction_type, other_type=''):
        return Product.objects.create(
            make='Aqua',
            model='Custom Explorer',
            product_type='Kayak',
            price=85000,
            construction_type=construction_type,
            other_construction_type=other_type,
            description='Test product',
            stock_quantity=5,
            is_available=True
        )

    def test_other_construction_type_can_be_saved(self):
        product = self.create_product('Other', 'Wood')

        self.assertEqual(product.construction_type, 'Other')
        self.assertEqual(product.other_construction_type, 'Wood')

    def test_display_construction_type_shows_custom_value(self):
        product = self.create_product('Other', 'Wood')

        self.assertEqual(
            product.display_construction_type,
            'Wood'
        )

    def test_display_construction_type_shows_selected_choice(self):
        product = self.create_product('Polyethylene')

        self.assertEqual(
            product.display_construction_type,
            'Polyethylene'
        )

    def test_other_construction_type_is_required(self):
        product = Product(
            make='Aqua',
            model='Custom Explorer',
            product_type='Kayak',
            price=85000,
            construction_type='Other',
            other_construction_type='',
            description='Test product',
            stock_quantity=5,
            is_available=True
        )

        with self.assertRaises(ValidationError):
            product.clean()

    def test_other_construction_type_is_cleared_for_standard_type(self):
        product = Product(
              make='Aqua',
              model='Custom Explorer',
              product_type='Kayak',
              price=85000,
              construction_type='Polyethylene',
              other_construction_type='Wood',
              description='Test product',
              stock_quantity=5,
              is_available=True
         )

        product.clean()

        self.assertEqual(product.other_construction_type, '')

# =====================================================
# ORDER MODEL TESTS
# =====================================================

class OrderModelTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testcustomer",
            password="TestPassword123"
        )

        self.order = Order.objects.create(
            user=self.user,
            customer_name="Test Customer",
            email="test@example.com",
            phone="0771234567",
            delivery_address="Colombo, Sri Lanka",
            payment_method="COD",
            total_price=75000
        )

    def test_order_creation(self):
        self.assertEqual(self.order.customer_name, "Test Customer")
        self.assertEqual(self.order.total_price, 75000)

    def test_order_payment_method(self):
        self.assertEqual(self.order.payment_method, "COD")

    def test_order_default_status(self):
        self.assertEqual(self.order.status, "Pending")

    def test_order_belongs_to_user(self):
        self.assertEqual(self.order.user, self.user)


# =====================================================
# ORDER ITEM TESTS
# =====================================================

class OrderItemTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='orderitemuser',
            password='TestPassword123'
        )

        self.product = Product.objects.create(
            make='Aqua',
            model='Explorer 300',
            product_type='Kayak',
            price=75000,
            construction_type='Polyethylene',
            description='Test kayak',
            stock_quantity=5,
            is_available=True
        )

        self.order = Order.objects.create(
            user=self.user,
            customer_name='Test Customer',
            email='test@example.com',
            phone='0771234567',
            delivery_address='Colombo',
            total_price=150000
        )

    def test_order_item_creation(self):
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name='Aqua Explorer 300',
            quantity=2,
            price=75000
        )

        self.assertEqual(item.order, self.order)
        self.assertEqual(item.product, self.product)
        self.assertEqual(item.quantity, 2)

    def test_order_item_keeps_product_name(self):
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name='Aqua Explorer 300',
            quantity=1,
            price=75000
        )

        self.assertEqual(item.product_name, 'Aqua Explorer 300')


# =====================================================
# AUTHENTICATION TESTS
# =====================================================

class AuthenticationTests(TestCase):

    def test_user_registration_page_loads(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_user_can_register(self):
        self.client.post(
            reverse('register'),
            {
                'username': 'newcustomer',
                'password1': 'StrongPass123!',
                'password2': 'StrongPass123!'
            }
        )

        self.assertTrue(
            User.objects.filter(username='newcustomer').exists()
        )

    def test_user_can_login(self):
        User.objects.create_user(
            username='testlogin',
            password='StrongPass123!'
        )

        logged_in = self.client.login(
            username='testlogin',
            password='StrongPass123!'
        )

        self.assertTrue(logged_in)

    def test_my_orders_requires_login(self):
        response = self.client.get(reverse('my_orders'))
        self.assertEqual(response.status_code, 302)


# =====================================================
# SHOPPING CART TESTS
# =====================================================

class ShoppingCartTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='cartcustomer',
            password='TestPassword123'
        )

    def test_cart_requires_login(self):
        response = self.client.get(reverse('cart'))

        self.assertRedirects(
            response,
            reverse('login') + '?next=' + reverse('cart')
        )

    def test_logged_in_user_can_view_cart(self):
        self.client.login(
            username='cartcustomer',
            password='TestPassword123'
        )

        response = self.client.get(reverse('cart'))
        self.assertEqual(response.status_code, 200)

    def test_empty_cart_displays(self):
        self.client.login(
            username='cartcustomer',
            password='TestPassword123'
        )

        response = self.client.get(reverse('cart'))
        self.assertEqual(response.status_code, 200)


# =====================================================
# CART FUNCTIONALITY TESTS
# =====================================================

class CartFunctionalityTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='carttestuser',
            password='TestPassword123'
        )

        self.product = Product.objects.create(
            make="Aqua",
            model="Explorer 300",
            product_type="Kayak",
            price=75000,
            construction_type="Polyethylene",
            description="Test kayak",
            stock_quantity=10,
            is_available=True
        )

        self.client.login(
            username='carttestuser',
            password='TestPassword123'
        )

    def test_add_product_to_cart(self):
        response = self.client.get(
            reverse('add_to_cart', args=[self.product.id])
        )

        self.assertRedirects(response, reverse('cart'))

        cart = self.client.session['cart']
        self.assertEqual(cart[str(self.product.id)], 1)

    def test_add_same_product_twice(self):
        self.client.get(
            reverse('add_to_cart', args=[self.product.id])
        )

        self.client.get(
            reverse('add_to_cart', args=[self.product.id])
        )

        cart = self.client.session['cart']
        self.assertEqual(cart[str(self.product.id)], 2)

    def test_update_cart_quantity(self):
        session = self.client.session
        session['cart'] = {str(self.product.id): 1}
        session.save()

        self.client.post(
            reverse('update_cart', args=[self.product.id]),
            {'quantity': 3}
        )

        cart = self.client.session['cart']
        self.assertEqual(cart[str(self.product.id)], 3)

    def test_quantity_cannot_exceed_stock(self):
        session = self.client.session
        session['cart'] = {str(self.product.id): 1}
        session.save()

        self.client.post(
            reverse('update_cart', args=[self.product.id]),
            {'quantity': 20}
        )

        cart = self.client.session['cart']
        self.assertEqual(cart[str(self.product.id)], 10)

    def test_remove_product_from_cart(self):
        session = self.client.session
        session['cart'] = {str(self.product.id): 2}
        session.save()

        response = self.client.get(
            reverse('remove_from_cart', args=[self.product.id])
        )

        self.assertRedirects(response, reverse('cart'))

        cart = self.client.session['cart']
        self.assertNotIn(str(self.product.id), cart)


# =====================================================
# CHECKOUT TESTS
# =====================================================

class CheckoutTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username='checkoutuser',
            password='TestPassword123'
        )

        self.product = Product.objects.create(
            make="Aqua",
            model="Explorer 300",
            product_type="Kayak",
            price=75000,
            construction_type="Polyethylene",
            description="Test kayak",
            stock_quantity=10,
            is_available=True
        )

        self.client.login(
            username='checkoutuser',
            password='TestPassword123'
        )

    def add_product_to_cart(self, quantity=1):
        session = self.client.session
        session['cart'] = {str(self.product.id): quantity}
        session.save()

    def test_checkout_page_loads_with_product(self):
        self.add_product_to_cart()

        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 200)

    def test_empty_cart_redirects_to_cart(self):
        response = self.client.get(reverse('checkout'))
        self.assertRedirects(response, reverse('cart'))

    def test_incomplete_details_do_not_create_order(self):
        self.add_product_to_cart()

        response = self.client.post(
            reverse('checkout'),
            {
                'customer_name': '',
                'email': '',
                'phone': '',
                'delivery_address': ''
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 0)

    def test_successful_checkout_creates_order(self):
        self.add_product_to_cart(quantity=2)

        response = self.client.post(
            reverse('checkout'),
            {
                'customer_name': 'Test Customer',
                'email': 'customer@example.com',
                'phone': '0771234567',
                'delivery_address': 'Colombo, Sri Lanka'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Order.objects.filter(user=self.user).count(), 1
        )

        order = Order.objects.get(user=self.user)

        self.assertEqual(order.total_price, 150000)
        self.assertEqual(order.items.count(), 1)

    def test_checkout_reduces_stock_and_clears_cart(self):
        self.add_product_to_cart(quantity=2)

        self.client.post(
            reverse('checkout'),
            {
                'customer_name': 'Test Customer',
                'email': 'customer@example.com',
                'phone': '0771234567',
                'delivery_address': 'Colombo, Sri Lanka'
            }
        )

        self.product.refresh_from_db()

        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(self.client.session.get('cart', {}), {})


# =====================================================
# ENQUIRY AND CAPTCHA TESTS
# =====================================================

class EnquiryAndCaptchaTests(TestCase):

    def setUp(self):
        self.client.get(reverse('enquiry'))

        session = self.client.session
        session['captcha_code'] = 'ABCDEF'
        session.save()

        self.valid_data = {
            'name': 'Test Customer',
            'email': 'test@example.com',
            'subject': 'Product enquiry',
            'message': 'I would like more information about your kayaks.',
            'captcha_answer': 'ABCDEF'
        }

    def test_enquiry_page_loads_and_generates_captcha(self):
        response = self.client.get(reverse('enquiry'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.client.session['captcha_code']), 6)

    def test_incorrect_captcha_rejects_submission(self):
        data = self.valid_data.copy()
        data['captcha_answer'] = 'WRONG1'

        response = self.client.post(reverse('enquiry'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enquiry.objects.count(), 0)

    def test_valid_enquiry_is_saved_and_email_sent(self):
        response = self.client.post(
            reverse('enquiry'),
            self.valid_data
        )

        self.assertRedirects(response, reverse('enquiry'))
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_ajax_incorrect_captcha_returns_error(self):
        data = self.valid_data.copy()
        data['captcha_answer'] = 'WRONG1'

        response = self.client.post(
            reverse('enquiry'),
            data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['success'])
        self.assertTrue(response.json()['refresh_captcha'])

    def test_ajax_valid_enquiry_returns_success(self):
        response = self.client.post(
            reverse('enquiry'),
            self.valid_data,
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)


# =====================================================
# TRIAL BOOKING TESTS
# =====================================================

class TrialBookingTests(TestCase):

    def setUp(self):
        self.product = Product.objects.create(
            make="Aqua",
            model="Explorer 300",
            product_type="Kayak",
            price=75000,
            construction_type="Polyethylene",
            description="Test kayak",
            stock_quantity=10,
            is_available=True
        )

        today = date.today()
        days_until_saturday = (5 - today.weekday()) % 7

        if days_until_saturday == 0:
            days_until_saturday = 7

        self.future_saturday = today + timedelta(
            days=days_until_saturday
        )

        self.valid_data = {
            'customer_name': 'Test Customer',
            'email': 'test@example.com',
            'phone': '0771234567',
            'product': self.product.id,
            'booking_date': self.future_saturday.isoformat(),
            'participants': 2,
            'message': 'First trial session'
        }

    def test_trial_booking_page_loads(self):
        response = self.client.get(reverse('trial_booking'))
        self.assertEqual(response.status_code, 200)

    def test_valid_booking_is_saved(self):
        response = self.client.post(
            reverse('trial_booking'),
            self.valid_data
        )

        self.assertRedirects(
            response,
            reverse('trial_booking_success')
        )

        self.assertEqual(TrialBooking.objects.count(), 1)

    def test_booking_rejects_weekday(self):
        weekday = self.future_saturday - timedelta(days=1)

        data = self.valid_data.copy()
        data['booking_date'] = weekday.isoformat()

        response = self.client.post(reverse('trial_booking'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(TrialBooking.objects.count(), 0)

    def test_booking_rejects_past_date(self):
        past_saturday = self.future_saturday - timedelta(days=14)

        data = self.valid_data.copy()
        data['booking_date'] = past_saturday.isoformat()

        response = self.client.post(reverse('trial_booking'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(TrialBooking.objects.count(), 0)

    def test_booking_rejects_more_than_ten_participants(self):
        data = self.valid_data.copy()
        data['participants'] = 11

        response = self.client.post(reverse('trial_booking'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(TrialBooking.objects.count(), 0)

    def test_booking_rejects_zero_participants(self):
        data = self.valid_data.copy()
        data['participants'] = 0

        response = self.client.post(reverse('trial_booking'), data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(TrialBooking.objects.count(), 0)

    def test_booking_success_page_loads(self):
        response = self.client.get(
            reverse('trial_booking_success')
        )

        self.assertEqual(response.status_code, 200)


# =====================================================
# PRODUCT BROWSING TESTS
# =====================================================

class ProductBrowsingTests(TestCase):

    def setUp(self):
        self.product1 = Product.objects.create(
            make="Aqua",
            model="Explorer 300",
            product_type="Kayak",
            price=75000,
            construction_type="Polyethylene",
            description="Beginner kayak",
            stock_quantity=10,
            is_available=True
        )

        self.product2 = Product.objects.create(
            make="Ocean",
            model="Swift 400",
            product_type="Canoe",
            price=90000,
            construction_type="Fibreglass",
            description="Advanced canoe",
            stock_quantity=5,
            is_available=True
        )

        self.product3 = Product.objects.create(
            make="Aqua",
            model="River 200",
            product_type="Kayak",
            price=50000,
            construction_type="Inflatable",
            description="Portable kayak",
            stock_quantity=8,
            is_available=True
        )

        self.unavailable_product = Product.objects.create(
            make="OldBrand",
            model="Unavailable 100",
            product_type="Canoe",
            price=40000,
            construction_type="Composite",
            description="Unavailable product",
            stock_quantity=5,
            is_available=False
        )

        self.out_of_stock_product = Product.objects.create(
            make="EmptyBrand",
            model="Out of Stock 200",
            product_type="Kayak",
            price=60000,
            construction_type="Polyethylene",
            description="Out of stock product",
            stock_quantity=0,
            is_available=True
        )

    def test_product_list_page_loads(self):
        response = self.client.get(reverse('product_list'))
        self.assertEqual(response.status_code, 200)

    def test_available_products_are_displayed(self):
        response = self.client.get(reverse('product_list'))
        products = list(response.context['products'])

        self.assertIn(self.product1, products)
        self.assertIn(self.product2, products)
        self.assertIn(self.product3, products)

    def test_unavailable_and_out_of_stock_products_are_hidden(self):
        response = self.client.get(reverse('product_list'))
        products = list(response.context['products'])

        self.assertNotIn(self.unavailable_product, products)
        self.assertNotIn(self.out_of_stock_product, products)

    def test_filter_by_make(self):
        response = self.client.get(
            reverse('product_list'),
            {'make': 'Aqua'}
        )

        products = list(response.context['products'])

        self.assertIn(self.product1, products)
        self.assertIn(self.product3, products)
        self.assertNotIn(self.product2, products)

    def test_filter_by_construction_type(self):
        response = self.client.get(
            reverse('product_list'),
            {'construction': 'Fibreglass'}
        )

        products = list(response.context['products'])

        self.assertEqual(products, [self.product2])

    def test_minimum_price_filter(self):
        response = self.client.get(
            reverse('product_list'),
            {'min_price': '75000'}
        )

        products = list(response.context['products'])

        self.assertNotIn(self.product3, products)
        self.assertIn(self.product1, products)
        self.assertIn(self.product2, products)

    def test_maximum_price_filter(self):
        response = self.client.get(
            reverse('product_list'),
            {'max_price': '75000'}
        )

        products = list(response.context['products'])

        self.assertIn(self.product1, products)
        self.assertIn(self.product3, products)
        self.assertNotIn(self.product2, products)

    def test_sort_by_lowest_price(self):
        response = self.client.get(
            reverse('product_list'),
            {'sort': 'low'}
        )

        products = list(response.context['products'])

        self.assertEqual(
            [product.price for product in products],
            sorted(product.price for product in products)
        )

    def test_sort_by_highest_price(self):
        response = self.client.get(
            reverse('product_list'),
            {'sort': 'high'}
        )

        products = list(response.context['products'])

        self.assertEqual(
            [product.price for product in products],
            sorted(
                [product.price for product in products],
                reverse=True
            )
        )

    def test_product_detail_page_displays_correct_product(self):
        response = self.client.get(
            reverse('product_detail', args=[self.product1.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['product'], self.product1)

    def test_unavailable_product_detail_returns_404(self):
        response = self.client.get(
            reverse('product_detail', args=[self.unavailable_product.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_out_of_stock_product_detail_returns_404(self):
        response = self.client.get(
            reverse('product_detail', args=[self.out_of_stock_product.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_available_product_detail_is_accessible(self):
        response = self.client.get(
            reverse('product_detail', args=[self.product1.id])
        )

        self.assertEqual(response.status_code, 200)

    def test_home_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)


# =====================================================
# ORDER HISTORY TESTS
# =====================================================

class OrderHistoryTests(TestCase):

    def setUp(self):
        self.user1 = User.objects.create_user(
            username='customer1',
            password='TestPassword123'
        )

        self.user2 = User.objects.create_user(
            username='customer2',
            password='TestPassword123'
        )

        self.order = Order.objects.create(
            user=self.user1,
            customer_name='Customer One',
            email='customer1@example.com',
            phone='0771234567',
            delivery_address='Colombo, Sri Lanka',
            payment_method='COD',
            total_price=75000,
            status='Pending'
        )

    def test_my_orders_requires_login(self):
        response = self.client.get(reverse('my_orders'))

        self.assertEqual(response.status_code, 302)

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('my_orders')}"
        )

    def test_logged_in_user_can_view_my_orders(self):
        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(reverse('my_orders'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'ORDER #{self.order.id}')
        self.assertContains(response, 'Pending')

    def test_user_only_sees_own_orders(self):
        Order.objects.create(
            user=self.user2,
            customer_name='Customer Two',
            email='customer2@example.com',
            phone='0712345678',
            delivery_address='Kandy, Sri Lanka',
            payment_method='COD',
            total_price=50000,
            status='Pending'
        )

        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(reverse('my_orders'))

        self.assertContains(response, f'ORDER #{self.order.id}')
        self.assertNotContains(response, 'Customer Two')

    def test_user_can_view_own_order_details(self):
        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(
            reverse('order_detail', args=[self.order.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'ORDER #{self.order.id}')
        self.assertContains(response, 'Customer One')
        self.assertContains(response, 'Colombo, Sri Lanka')

    def test_user_cannot_view_another_users_order(self):
        other_order = Order.objects.create(
            user=self.user2,
            customer_name='Customer Two',
            email='customer2@example.com',
            phone='0712345678',
            delivery_address='Kandy, Sri Lanka',
            payment_method='COD',
            total_price=50000,
            status='Pending'
        )

        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(
            reverse('order_detail', args=[other_order.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_completed_order_status_is_displayed(self):
        self.order.status = 'Completed'
        self.order.save()

        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(
            reverse('order_detail', args=[self.order.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Completed')

    def test_cancelled_order_status_is_displayed(self):
        self.order.status = 'Cancelled'
        self.order.save()

        self.client.login(
            username='customer1',
            password='TestPassword123'
        )

        response = self.client.get(
            reverse('order_detail', args=[self.order.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cancelled')
        self.assertContains(
            response,
            'Your order has been cancelled.'
        )


# =====================================================
# ADMIN FUNCTIONALITY TESTS
# =====================================================

class AdminFunctionalityTests(TestCase):

    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='AdminPassword123'
        )

        self.customer = User.objects.create_user(
            username='customer',
            password='CustomerPassword123'
        )

        self.product = Product.objects.create(
            make='Ocean',
            model='Explorer',
            product_type='Kayak',
            price=75000,
            construction_type='Polyethylene',
            description='Test kayak',
            stock_quantity=5,
            is_available=True
        )

        self.order = Order.objects.create(
            user=self.customer,
            customer_name='Test Customer',
            email='customer@example.com',
            phone='0771234567',
            delivery_address='Colombo',
            payment_method='COD',
            total_price=75000,
            status='Pending'
        )

    def test_admin_login_required_for_product_management(self):
        response = self.client.get('/admin/shop/product/')
        self.assertEqual(response.status_code, 302)

    def test_admin_can_access_product_management(self):
        self.client.login(
            username='admin',
            password='AdminPassword123'
        )

        response = self.client.get('/admin/shop/product/')
        self.assertEqual(response.status_code, 200)

    def test_admin_can_access_order_management(self):
        self.client.login(
            username='admin',
            password='AdminPassword123'
        )

        response = self.client.get('/admin/shop/order/')
        self.assertEqual(response.status_code, 200)

    def test_order_status_is_editable_in_admin(self):
        order_admin = site._registry[Order]

        self.assertIn('status', order_admin.list_editable)

    def test_product_admin_has_search_and_filters(self):
        product_admin = site._registry[Product]

        self.assertIn('make', product_admin.search_fields)
        self.assertIn('model', product_admin.search_fields)
        self.assertIn('product_type', product_admin.list_filter)

    def test_order_admin_has_order_items_inline(self):
        order_admin = site._registry[Order]

        self.assertIn(
            OrderItemInline,
            order_admin.inlines
        )
