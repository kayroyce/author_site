from django.db import models
from django.contrib.auth.models import User
from books.models import Book
from decimal import Decimal
import uuid
import re
from django.core.validators import RegexValidator

from django.utils import timezone

class Order(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('PAID', 'Paid'),
        ('SHIPPED', 'Shipped'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
        ('REFUNDED', 'Refunded'),
    )
    
    PAYMENT_METHOD_CHOICES = (
        ('CREDIT_CARD', 'Credit Card'),
        ('PAYPAL', 'PayPal'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('CASH_ON_DELIVERY', 'Cash on Delivery'),
        ('USSD', 'USSD Payment'),
        ('PAYSTACK', 'Paystack'),
    )
    
    SHIPPING_METHOD_CHOICES = (
        ('STANDARD', 'Standard Shipping (3-5 business days)'),
        ('EXPRESS', 'Express Shipping (1-2 business days)'),
        ('NEXT_DAY', 'Next Day Delivery'),
    )

    CANCELLATION_REASON_CHOICES = [
        ('CHANGED_MIND', 'Changed my mind'),
        ('FOUND_BETTER_PRICE', 'Found a better price elsewhere'),
        ('DELIVERY_TOO_LONG', 'Delivery time too long'),
        ('ORDERED_BY_MISTAKE', 'Ordered by mistake'),
        ('OTHER', 'Other reason'),
    ]
    # Option 1: If you want to keep the user relationship but make it optional
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', null=True, blank=True, db_column='customer_id')  # Use the actual column name in your database

    # OR Option 2: If you want to remove the user relationship temporarily
    # Remove or comment out the user field
    # Order reference
    #id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=20, unique=True, blank=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    
    # Shipping information
    shipping_address = models.CharField(max_length=255)
    shipping_address2 = models.CharField(max_length=255, blank=True)
    shipping_city = models.CharField(max_length=100)
    shipping_state = models.CharField(max_length=100)
    shipping_country = models.CharField(max_length=100)
    shipping_zip = models.CharField(max_length=20)
    shipping_method = models.CharField(max_length=20, choices=SHIPPING_METHOD_CHOICES, default='STANDARD')
    
    # Billing information (if different from shipping)
    billing_address = models.CharField(max_length=255, blank=True)
    billing_address2 = models.CharField(max_length=255, blank=True)
    billing_city = models.CharField(max_length=100, blank=True)
    billing_state = models.CharField(max_length=100, blank=True)
    billing_country = models.CharField(max_length=100, blank=True)
    billing_zip = models.CharField(max_length=20, blank=True)
    
    # Order details
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Payment details
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='CREDIT_CARD')
    payment_id = models.CharField(max_length=100, blank=True)  # For payment gateway reference
    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Order status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    notes = models.TextField(blank=True)
    
    # Tracking
    tracking_number = models.CharField(max_length=100, blank=True)
    carrier = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Cancellation details
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.CharField(max_length=50, choices=CANCELLATION_REASON_CHOICES, blank=True)
    cancellation_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.order_number}"
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        super().save(*args, **kwargs)
    
    def generate_order_number(self):
        return f"ORD-{uuid.uuid4().hex[:8].upper()}"

    def get_full_name(self):
        """Get customer's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def get_full_shipping_address(self):
        """Get full shipping address as a string"""
        address = f"{self.shipping_address}"
        if self.shipping_address2:
            address += f", {self.shipping_address2}"
        address += f", {self.shipping_city}, {self.shipping_state}, {self.shipping_country}, {self.shipping_zip}"
        return address

    def get_full_billing_address(self):
        """Get full billing address as a string"""
        if not self.billing_address:
            return self.get_full_shipping_address()
        
        address = f"{self.billing_address}"
        if self.billing_address2:
            address += f", {self.billing_address2}"
        address += f", {self.billing_city}, {self.billing_state}, {self.billing_country}, {self.billing_zip}"
        return address

    def get_total_items(self):
        """Get total number of items in the order"""
        return sum(item.quantity for item in self.items.all())
    
    def mark_as_paid(self):
        """Mark the order as paid"""
        self.status = 'PROCESSING'
        self.paid_at = timezone.now()
        self.save()
        
    def cancel_order(self, reason=None, notes=None):
        """Cancel the order"""
        self.status = 'CANCELLED'
        self.cancelled_at = timezone.now()
        if reason:
            self.cancellation_reason = reason
        if notes:
            self.cancellation_notes = notes
        self.save()
        
        # Cancel associated payments
        for payment in self.payments.all():
            if payment.status == 'PENDING':
                payment.status = 'CANCELLED'
                payment.save()
        
        # Cancel associated shipments
        for shipment in self.shipments.all():
            if shipment.status in ['PROCESSING', 'PENDING']:
                shipment.status = 'CANCELLED'
                shipment.save()
        
        return True
    
    def can_be_cancelled(self):
        """Check if the order can be cancelled"""
        return self.status in ['PENDING', 'PROCESSING']
    
    def is_cancelled(self):
        """Check if the order is cancelled"""
        return self.status == 'CANCELLED'
    
    def is_delivered(self):
        """Check if the order is delivered"""
        return self.status == 'DELIVERED'
    
    def is_shipped(self):
        """Check if the order is shipped"""
        return self.status == 'SHIPPED'
    
    def get_shipping_cost(self):
        if self.shipping_method == 'STANDARD':
            return Decimal('0.00')
        elif self.shipping_method == 'EXPRESS':
            return Decimal('10.00')
        elif self.shipping_method == 'NEXT_DAY':
            return Decimal('20.00')
        return Decimal('0.00')
    
    def calculate_tax(self):
        # Default tax rate of 10%
        return self.subtotal * Decimal('0.1')
    
    def calculate_total(self):
        return self.subtotal + self.shipping_cost + self.tax - self.discount
    
    def update_totals(self):
        # Calculate subtotal from order items
        self.subtotal = sum(item.get_total() for item in self.items.all())
        
        # Calculate shipping cost
        self.shipping_cost = self.get_shipping_cost()
        
        # Calculate tax
        self.tax = self.calculate_tax()
        
        # Calculate total
        self.total_amount = self.calculate_total()
        
        self.save()

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.quantity} x {self.book.title}"
    
    def get_total(self):
        return self.price * self.quantity

class Cart:
    """
    A base Cart class, providing some default behaviors that
    can be inherited or overrided, as necessary.
    """
    def __init__(self, request):
        """
        Initialize the cart.
        """
        self.session = request.session
        cart = self.session.get('cart')
        if not cart:
            # save an empty cart in the session
            cart = self.session['cart'] = {}
        self.cart = cart

    def add(self, book, quantity=1, override_quantity=False):
        """
        Add a book to the cart or update its quantity.
        """
        book_id = str(book.id)
        if book_id not in self.cart:
            self.cart[book_id] = {'quantity': 0, 'price': str(book.price)}
        if override_quantity:
            self.cart[book_id]['quantity'] = quantity
        else:
            self.cart[book_id]['quantity'] += quantity
        self.save()

    def save(self):
        # mark the session as "modified" to make sure it gets saved
        self.session.modified = True

    def remove(self, book):
        """
        Remove a book from the cart.
        """
        book_id = str(book.id)
        if book_id in self.cart:
            del self.cart[book_id]
            self.save()

    def update_quantity(self, book_id, quantity):
        """
        Update quantity of a specific book in the cart
        """
        if str(book_id) in self.cart:
            self.cart[str(book_id)]['quantity'] = quantity
            self.save()

    def __iter__(self):
        """
        Iterate over the items in the cart and get the books
        from the database.
        """
        book_ids = self.cart.keys()
        # get the book objects and add them to the cart
        from books.models import Book
        books = Book.objects.filter(id__in=book_ids)
        cart = self.cart.copy()
        for book in books:
            cart[str(book.id)]['book'] = book

        for item in cart.values():
            item['price'] = Decimal(item['price'])
            item['total_price'] = item['price'] * item['quantity']
            yield item

    def __len__(self):
        """
        Count all items in the cart.
        """
        return sum(item['quantity'] for item in self.cart.values())

    def get_total_price(self):
        """
        Calculate the total cost of items in the cart
        """
        return sum(Decimal(item['price']) * item['quantity'] for item in self.cart.values())

    def get_subtotal(self):
        """
        Calculate the subtotal (before tax and shipping)
        """
        return self.get_total_price()
    
    def get_tax(self):
        """
        Calculate tax (10% of subtotal)
        """
        return self.get_subtotal() * Decimal('0.1')
    
    def get_shipping_cost(self, shipping_method='STANDARD'):
        """
        Calculate shipping cost based on method
        """
        if shipping_method == 'STANDARD':
            return Decimal('0.00')
        elif shipping_method == 'EXPRESS':
            return Decimal('10.00')
        elif shipping_method == 'NEXT_DAY':
            return Decimal('20.00')
        return Decimal('0.00')
    
    def get_final_total(self, shipping_method='STANDARD'):
        """
        Calculate final total including tax and shipping
        """
        return self.get_subtotal() + self.get_tax() + self.get_shipping_cost(shipping_method)

    def clear(self):
        # remove cart from session
        del self.session['cart']
        self.save()

class Payment(models.Model):
    """Base payment model"""
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('REFUNDED', 'Refunded'),
    )
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    payment_method = models.CharField(max_length=20, choices=Order.PAYMENT_METHOD_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment {self.transaction_id} for Order #{self.order.order_number}"
    
    def mark_as_completed(self, transaction_id=None):
        self.status = 'COMPLETED'
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()
        
        # Update the related order
        self.order.mark_as_paid()

class BankAccount(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    account_number = models.CharField(max_length=20)
    bank_name = models.CharField(max_length=100)
    balance = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.user.username} - {self.account_number}"

class Transaction(models.Model):
    sender = models.ForeignKey(User, related_name='sent_transactions', on_delete=models.CASCADE)
    recipient = models.ForeignKey(User, related_name='received_transactions', on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed')
    ])
    external = models.BooleanField(default=False)

class BankTransferPayment(Payment):
    """Model for bank transfer payments"""
    bank_name = models.CharField(max_length=100)
    account_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    transfer_reference = models.CharField(max_length=100, blank=True)
    transfer_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"Bank Transfer Payment {self.transaction_id} for Order #{self.order.order_number}"

class USSDPayment(Payment):
    """Model for USSD payments"""
    bank_code = models.CharField(max_length=20)
    phone_number = models.CharField(max_length=20)
    ussd_code = models.CharField(max_length=20, blank=True)
    ussd_reference = models.CharField(max_length=100, blank=True)
    
    def __str__(self):
        return f"USSD Payment {self.transaction_id} for Order #{self.order.order_number}"


class CashOnDeliveryPayment(Payment):
    """Model for cash on delivery payments"""
    delivery_address = models.TextField()
    contact_phone = models.CharField(max_length=20)
    delivery_notes = models.TextField(blank=True)
    
    def __str__(self):
        return f"Cash on Delivery Payment for Order #{self.order.order_number}"

class Shipment(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SHIPPED', 'Shipped'),
        ('DELIVERED', 'Delivered'),
        ('RETURNED', 'Returned'),
    )
    
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='shipments')
    tracking_number = models.CharField(max_length=100)
    carrier = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Shipment for Order #{self.order.order_number}"
    
    def mark_as_shipped(self):
        self.status = 'SHIPPED'
        self.shipped_at = timezone.now()
        self.save()
        
        # Update the related order
        self.order.status = 'SHIPPED'
        self.order.tracking_number = self.tracking_number
        self.order.carrier = self.carrier
        self.order.save()
    
    def mark_as_delivered(self):
        self.status = 'DELIVERED'
        self.delivered_at = timezone.now()
        self.save()
        
        # Update the related order
        self.order.status = 'DELIVERED'
        self.order.save()


class Advertisement(models.Model):
    """Model for advertisements"""
    POSITION_CHOICES = (
        ('SIDEBAR', 'Sidebar'),
        ('HEADER', 'Header'),
        ('FOOTER', 'Footer'),
        ('CONTENT', 'In Content'),
    )
    
    name = models.CharField(max_length=100)
    company = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    image = models.ImageField(upload_to='advertisements/')
    url = models.URLField()
    position = models.CharField(max_length=20, choices=POSITION_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=False)
    payment_status = models.CharField(max_length=20, choices=Payment.STATUS_CHOICES, default='PENDING')
    transaction_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Advertisement for {self.company} ({self.position})"

class Donation(models.Model):
    """Model for tracking donations"""
    CURRENCY_CHOICES = [
        ('USD', 'US Dollar'),
        ('NGN', 'Nigerian Naira'),
        ('GBP', 'British Pound'),
        ('EUR', 'Euro'),
    ]
    
    FREQUENCY_CHOICES = [
        ('one-time', 'One-time'),
        ('monthly', 'Monthly'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('card', 'Credit Card'),
        ('paystack', 'Paystack'),
        ('bank', 'Bank Transfer'),
        ('ussd', 'USSD'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Basic donation info
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='donations')
    
    # Donor information
    email = models.EmailField()
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    
    # Donation details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='one-time')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Additional fields
    notes = models.TextField(blank=True)
    is_anonymous = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.currency}{self.amount}"
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"DON-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def mark_completed(self, transaction_id=None):
        self.status = 'completed'
        self.completed_at = timezone.now()
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()


class CreditCardPayment(models.Model):
    """Model for credit card payments"""
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='card_payment')
    
    # Card details (encrypted in production)
    card_number_last4 = models.CharField(max_length=4)
    card_type = models.CharField(max_length=20, blank=True)  # Visa, Mastercard, etc.
    expiry_month = models.CharField(max_length=2)
    expiry_year = models.CharField(max_length=4)
    
    # Processing details
    gateway_reference = models.CharField(max_length=100, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    
    # Security
    cvv_verified = models.BooleanField(default=False)
    address_verified = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Card ending {self.card_number_last4} - {self.donation.reference}"


class PaystackPayment(models.Model):
    """Model for Paystack payments"""
    email = models.EmailField()
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='paystack_payment')
    
    # Paystack details
    paystack_reference = models.CharField(max_length=100, unique=True)
    access_code = models.CharField(max_length=100, blank=True)
    authorization_url = models.URLField(blank=True)
    
    # Response data
    paystack_response = models.JSONField(default=dict, blank=True)
    customer_code = models.CharField(max_length=100, blank=True)
    
    # Status tracking
    verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Paystack {self.paystack_reference} - {self.donation.reference}"


class BankTransferPayment(models.Model):
    """Model for bank transfer payments"""
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='bank_payment')
    
    # Bank details
    bank_name = models.CharField(max_length=100, default='First Bank Nigeria')
    account_name = models.CharField(max_length=100, default='Olawale Kolawole Ministries')
    account_number = models.CharField(max_length=20, default='3125678901')
    
    # Transfer details
    transfer_reference = models.CharField(max_length=100, blank=True)
    transfer_date = models.DateField(null=True, blank=True)
    sender_name = models.CharField(max_length=100, blank=True)
    sender_bank = models.CharField(max_length=100, blank=True)
    
    # Verification
    verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Additional info
    proof_of_payment = models.FileField(upload_to='payment_proofs/', blank=True, null=True)
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Bank Transfer {self.transfer_reference} - {self.donation.reference}"


class USSDPayment(models.Model):
    """Model for USSD payments"""
    BANK_CHOICES = [
        ('737', 'GTBank (*737#)'),
        ('919', 'UBA (*919#)'),
        ('966', 'Zenith Bank (*966#)'),
        ('901', 'Access Bank (*901#)'),
        ('822', 'Sterling Bank (*822#)'),
        ('894', 'FCMB (*894#)'),
    ]
    
    donation = models.OneToOneField(Donation, on_delete=models.CASCADE, related_name='ussd_payment')
    
    # USSD details
    bank_code = models.CharField(max_length=3, choices=BANK_CHOICES)
    phone_number = models.CharField(max_length=15, validators=[
        RegexValidator(regex=r'^\+?234[0-9]{10}$', message='Enter a valid Nigerian phone number')
    ])
    ussd_code = models.CharField(max_length=50, blank=True)
    
    # Transaction details
    ussd_reference = models.CharField(max_length=100, blank=True)
    session_id = models.CharField(max_length=100, blank=True)
    
    # Status
    code_generated = models.BooleanField(default=False)
    payment_confirmed = models.BooleanField(default=False)
    confirmation_time = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"USSD {self.get_bank_code_display()} - {self.donation.reference}"
    
    def generate_ussd_code(self):
        """Generate USSD code for payment"""
        # This would integrate with actual USSD gateway
        # For now, we'll generate a sample code
        account_number = "3125678901"  # Ministry account
        amount = int(self.donation.amount)
        
        if self.bank_code == '737':  # GTBank
            self.ussd_code = f"*737*1*{account_number}*{amount}#"
        elif self.bank_code == '919':  # UBA
            self.ussd_code = f"*919*3*{account_number}*{amount}#"
        elif self.bank_code == '966':  # Zenith
            self.ussd_code = f"*966*1*{account_number}*{amount}#"
        elif self.bank_code == '901':  # Access
            self.ussd_code = f"*901*1*{account_number}*{amount}#"
        else:
            self.ussd_code = f"*{self.bank_code}*1*{account_number}*{amount}#"
        
        self.code_generated = True
        self.save()
        return self.ussd_code
