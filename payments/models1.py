from django.db import models
#from django.conf import settings
from django.contrib.auth.models import User
from books.models import Book
from decimal import Decimal
import uuid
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

    ORDER_STATUS_CHOICES = (
        ('created', 'Created'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    )
    
    PAYMENT_METHOD_CHOICES = (
        ('CREDIT_CARD', 'Credit Card'),
        ('PAYPAL', 'PayPal'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('CASH_ON_DELIVERY', 'Cash on Delivery'),
    )
    
    SHIPPING_METHOD_CHOICES = (
        ('STANDARD', 'Standard Shipping (3-5 business days)'),
        ('EXPRESS', 'Express Shipping (1-2 business days)'),
        ('NEXT_DAY', 'Next Day Delivery'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', null=True, blank=True, db_column='customer_id')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders', null=True, blank=True)
    order_number = models.CharField(max_length=20, unique=True)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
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
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    payment_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_id = models.CharField(max_length=100, blank=True)  # For payment gateway reference
    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Order status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='CREATED')
    notes = models.TextField(blank=True)
    
    # Tracking
    tracking_number = models.CharField(max_length=100, blank=True)
    carrier = models.CharField(max_length=100, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Order {self.id} - {self.first_name} {self.last_name}"

    '''def __str__(self):
        return f"Order #{self.order_number}" 
    '''

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'
    
    def get_full_address(self):
        return f'{self.address}, {self.city}, {self.postal_code}, {self.country}'

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = self.generate_order_number()
        super().save(*args, **kwargs)
    
    def generate_order_number(self):
        return f"ORD-{uuid.uuid4().hex[:8].upper()}"
    
    def mark_as_paid(self):
        self.is_paid = True
        self.status = 'PAID'
        self.paid_at = timezone.now()
        self.save()
    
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
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    
    def __str__(self):
        return f"{self.quantity} x {self.book.title}"
    
    def total_price(self):
        return self.price * self.quantity

class Donation(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField(blank=True)
    payment_id = models.CharField(max_length=100, blank=True)
    is_anonymous = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        if self.is_anonymous:
            return f"Anonymous donation of ${self.amount}"
        return f"Donation of ${self.amount} from {self.name}"

class Advertisement(models.Model):
    POSITION_CHOICES = (
        ('sidebar', 'Sidebar'),
        ('header', 'Header'),
        ('footer', 'Footer'),
        ('content', 'In Content'),
    )
    
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('rejected', 'Rejected'),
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
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_id = models.CharField(max_length=100, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.company} - {self.position} ({self.status})"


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
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    )
    
    PAYMENT_METHOD_CHOICES = (
        ('credit_card', 'Credit Card'),
        ('paystack', 'Paystack'),
        ('bank_transfer', 'Bank Transfer'),
        ('ussd', 'USSD'),
        ('cash_on_delivery', 'Cash on Delivery'),
    )
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='payments')
    payment_method = models.CharField(max_length=20, choices=Order.PAYMENT_METHOD_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    transaction_id = models.CharField(max_length=100, blank=True)
    reference = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20,choices=PAYMENT_STATUS_CHOICES, default='pending')
    method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES)
    metadata = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f'Payment {self.reference} for Order {self.order.id}'

    '''def __str__(self):
        return f"Payment {self.transaction_id} for Order #{self.order.order_number}"
    '''
    def mark_as_completed(self, transaction_id=None):
        self.status = 'COMPLETED'
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()
        
        # Update the related order
        self.order.mark_as_paid()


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
