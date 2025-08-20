import stripe
from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.contrib import messages
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse
from books.models import Book
from django.contrib.auth.decorators import login_required
import json
import uuid
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import (
    Cart, Order, OrderItem, Payment, Shipment,
    BankTransferPayment, USSDPayment, PaystackPayment, CashOnDeliveryPayment
)
from .forms import (
    OrderForm, CreditCardForm, BankTransferForm, USSDPaymentForm,
    PaystackPaymentForm, CashOnDeliveryForm
)


stripe.api_key = settings.STRIPE_SECRET_KEY

def cart_detail(request):
    """View for cart details page"""
    cart = Cart(request)
    
    # Get shipping method from session or default to STANDARD
    shipping_method = request.session.get('shipping_method', 'STANDARD')
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    tax = cart.get_tax()
    shipping_cost = cart.get_shipping_cost(shipping_method)
    total = cart.get_final_total(shipping_method)
    
    return render(request, 'payments/cart.html', {
        'cart': cart,
        'subtotal': subtotal,
        'tax': tax,
        'shipping_cost': shipping_cost,
        'total': total,
        'shipping_method': shipping_method
    })

@require_POST
def cart_add(request, book_id):
    """Add a book to the cart"""
    cart = Cart(request)
    book = get_object_or_404(Book, id=book_id)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(book=book, quantity=quantity)
    return redirect('cart_detail')

def cart_remove(request, book_id):
    """Remove a book from the cart"""
    cart = Cart(request)
    book = get_object_or_404(Book, id=book_id)
    cart.remove(book)
    return redirect('cart_detail')

@require_POST
def cart_update(request):
    """Update quantities of books in the cart"""
    cart = Cart(request)
    
    for key, value in request.POST.items():
        if key.startswith('quantity_'):
            book_id = int(key.split('_')[1])
            quantity = int(value)
            cart.update_quantity(book_id, quantity)
    
    # Update shipping method if provided
    if 'shipping_method' in request.POST:
        request.session['shipping_method'] = request.POST.get('shipping_method')
    
    messages.success(request, "Your cart has been updated.")
    return redirect('cart_detail')

def cart_detail(request):
    """View for cart details page"""
    cart = Cart(request)
    return render(request, 'payments/cart.html', {'cart': cart})

@require_POST
def cart_clear(request):
    """Clear the cart"""
    cart = Cart(request)
    cart.clear()
    
    # Return JSON response if AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, "Your cart has been cleared.")
    return redirect('cart_detail')

# New AJAX endpoints for cart operations
@require_POST
def cart_add_ajax(request):
    """Add a book to the cart via AJAX"""
    try:
        data = json.loads(request.body)
        book_id = data.get('book_id')
        quantity = int(data.get('quantity', 1))
        
        cart = Cart(request)
        book = get_object_or_404(Book, id=book_id)
        cart.add(book=book, quantity=quantity)
        
        # Calculate totals
        subtotal = cart.get_subtotal()
        tax = cart.get_tax()
        shipping_method = request.session.get('shipping_method', 'STANDARD')
        shipping_cost = cart.get_shipping_cost(shipping_method)
        total = cart.get_final_total(shipping_method)
        
        return JsonResponse({
            'success': True,
            'cart_count': len(cart),
            'cart_subtotal': float(subtotal),
            'cart_tax': float(tax),
            'cart_shipping': float(shipping_cost),
            'cart_total': float(total),
            'message': f'{book.title} added to cart'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_POST
def update_shipping_method(request):
    """Update shipping method via AJAX"""
    try:
        data = json.loads(request.body)
        shipping_method = data.get('shipping_method', 'STANDARD')
        
        # Save shipping method to session
        request.session['shipping_method'] = shipping_method
        
        # Calculate new totals
        cart = Cart(request)
        subtotal = cart.get_subtotal()
        tax = cart.get_tax()
        shipping_cost = cart.get_shipping_cost(shipping_method)
        total = cart.get_final_total(shipping_method)
        
        return JsonResponse({
            'success': True,
            'cart_subtotal': float(subtotal),
            'cart_tax': float(tax),
            'cart_shipping': float(shipping_cost),
            'cart_total': float(total)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_POST
def cart_remove_ajax(request):
    """Remove a book from the cart via AJAX"""
    try:
        data = json.loads(request.body)
        book_id = data.get('book_id')
        
        cart = Cart(request)
        book = get_object_or_404(Book, id=book_id)
        cart.remove(book)
        
        return JsonResponse({
            'success': True,
            'cart_count': len(cart),
            'cart_subtotal': float(cart.get_total_price()),
            'cart_total': float(cart.get_total_price() * 1.1)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@require_POST
def cart_update_ajax(request):
    """Update multiple items in the cart via AJAX"""
    try:
        data = json.loads(request.body)
        items = data.get('items', [])
        
        cart = Cart(request)
        
        for item in items:
            book_id = item.get('book_id')
            quantity = int(item.get('quantity', 1))
            cart.update_quantity(book_id, quantity)
        
        # Prepare updated item data
        updated_items = []
        for item in cart:
            updated_items.append({
                'book_id': item['book'].id,
                'quantity': item['quantity'],
                'price': float(item['price']),
                'total_price': float(item['total_price'])
            })
        
        return JsonResponse({
            'success': True,
            'cart_count': len(cart),
            'cart_subtotal': float(cart.get_total_price()),
            'cart_total': float(cart.get_total_price() * 1.1),
            'items': updated_items
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

@login_required
def checkout(request):
    """View for checkout page"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('cart_detail')
    
    # Get shipping method from session or default to STANDARD
    shipping_method = request.session.get('shipping_method', 'STANDARD')
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    tax = cart.get_tax()
    shipping_cost = cart.get_shipping_cost(shipping_method)
    total = cart.get_final_total(shipping_method)
    
    # Pre-fill user information if logged in
    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
    
    return render(request, 'payments/checkout.html', {
        'cart': cart,
        'subtotal': subtotal,
        'tax': tax,
        'shipping_cost': shipping_cost,
        'total': total,
        'shipping_method': shipping_method,
        'initial_data': initial_data
    })

@require_POST
def update_shipping_method(request):
    """Update shipping method via AJAX"""
    try:
        data = json.loads(request.body)
        shipping_method = data.get('shipping_method', 'STANDARD')
        
        # Save shipping method to session
        request.session['shipping_method'] = shipping_method
        
        # Calculate new totals
        cart = Cart(request)
        subtotal = cart.get_subtotal()
        tax = cart.get_tax()
        shipping_cost = cart.get_shipping_cost(shipping_method)
        total = cart.get_final_total(shipping_method)
        
        return JsonResponse({
            'success': True,
            'cart_subtotal': float(subtotal),
            'cart_tax': float(tax),
            'cart_shipping': float(shipping_cost),
            'cart_total': float(total)
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})

def checkout(request):
    """View for checkout page"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('cart_detail')
    
    # Get shipping method from session or default to STANDARD
    shipping_method = request.session.get('shipping_method', 'STANDARD')
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    tax = cart.get_tax()
    shipping_cost = cart.get_shipping_cost(shipping_method)
    total = cart.get_final_total(shipping_method)
    
    # Pre-fill user information if logged in
    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
    
    # Create order form
    form = OrderForm(initial=initial_data)
    
    return render(request, 'payments/checkout.html', {
        'cart': cart,
        'subtotal': subtotal,
        'tax': tax,
        'shipping_cost': shipping_cost,
        'total': total,
        'shipping_method': shipping_method,
        'form': form
    })

@require_POST
def place_order(request):
    """Process the order"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('cart_detail')
    
    # Get shipping method from session or default to STANDARD
    shipping_method = request.session.get('shipping_method', 'STANDARD')
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    tax = cart.get_tax()
    shipping_cost = cart.get_shipping_cost(shipping_method)
    total = cart.get_final_total(shipping_method)
    
    # Validate order form
    form = OrderForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please correct the errors in the form.")
        return render(request, 'payments/checkout.html', {
            'cart': cart,
            'subtotal': subtotal,
            'tax': tax,
            'shipping_cost': shipping_cost,
            'total': total,
            'shipping_method': shipping_method,
            'form': form
        })
    
    # Create the order
    order = form.save(commit=False)
    order.user = request.user if request.user.is_authenticated else None
    order.shipping_method = shipping_method
    order.subtotal = subtotal
    order.shipping_cost = shipping_cost
    order.tax = tax
    order.total_amount = total
    order.payment_method = request.POST.get('payment_method', 'CREDIT_CARD')
    order.status = 'PENDING'
    order.save()
    
    # Create order items
    for item in cart:
        OrderItem.objects.create(
            order=order,
            book=item['book'],
            quantity=item['quantity'],
            price=item['price']
        )
    
    # Store order ID in session for payment processing
    request.session['order_id'] = order.id
    
    # Clear the cart
    cart.clear()
    
    # Redirect to payment page
    return redirect('payment_process')

def payment_process(request):
    """Process payment for the order"""
    # Get order from session
    order_id = request.session.get('order_id')
    if not order_id:
        messages.error(request, "No order found")
        return redirect('book_list')
    
    order = get_object_or_404(Order, id=order_id)
    payment_method = order.payment_method
    
    # Initialize forms based on payment method
    credit_card_form = None
    bank_transfer_form = None
    ussd_form = None
    paystack_form = None
    cod_form = None
    
    if payment_method == 'CREDIT_CARD':
        if request.method == 'POST':
            credit_card_form = CreditCardForm(request.POST)
            if credit_card_form.is_valid():
                return process_credit_card_payment(request, order, credit_card_form)
        else:
            credit_card_form = CreditCardForm()
    
    elif payment_method == 'BANK_TRANSFER':
        if request.method == 'POST':
            bank_transfer_form = BankTransferForm(request.POST)
            if bank_transfer_form.is_valid():
                return process_bank_transfer_payment(request, order, bank_transfer_form)
        else:
            bank_transfer_form = BankTransferForm()
    
    elif payment_method == 'USSD':
        if request.method == 'POST':
            ussd_form = USSDPaymentForm(request.POST)
            if ussd_form.is_valid():
                return process_ussd_payment(request, order, ussd_form)
        else:
            ussd_form = USSDPaymentForm()
    
    elif payment_method == 'PAYSTACK':
        if request.method == 'POST':
            paystack_form = PaystackPaymentForm(request.POST)
            if paystack_form.is_valid():
                return process_paystack_payment(request, order, paystack_form)
        else:
            # Pre-fill email if user is authenticated
            initial_data = {}
            if request.user.is_authenticated:
                initial_data = {'email': request.user.email}
            paystack_form = PaystackPaymentForm(initial=initial_data)
    
    elif payment_method == 'CASH_ON_DELIVERY':
        if request.method == 'POST':
            cod_form = CashOnDeliveryForm(request.POST)
            if cod_form.is_valid():
                return process_cod_payment(request, order, cod_form)
        else:
            # Pre-fill delivery address from order
            initial_data = {
                'delivery_address': f"{order.shipping_address}, {order.shipping_city}, {order.shipping_state}, {order.shipping_country}, {order.shipping_zip}",
                'contact_phone': order.phone
            }
            cod_form = CashOnDeliveryForm(initial=initial_data)
    
    # Load payment configuration
    try:
        paystack_public_key = settings.PAYSTACK_PUBLIC_KEY
    except (ImportError, AttributeError):
        paystack_public_key = "pk_test_paystackpublickeyhere"
    
    return render(request, 'payments/payment_process.html', {
        'order': order,
        'payment_method': payment_method,
        'credit_card_form': credit_card_form,
        'bank_transfer_form': bank_transfer_form,
        'ussd_form': ussd_form,
        'paystack_form': paystack_form,
        'cod_form': cod_form,
        'paystack_public_key': paystack_public_key,
    })

def process_credit_card_payment(request, order, form):
    """Process credit card payment"""
    # Get card details from the form
    card_number = form.cleaned_data['card_number']
    card_holder = form.cleaned_data['card_holder']
    expiry_month = form.cleaned_data['expiry_month']
    expiry_year = form.cleaned_data['expiry_year']
    cvv = form.cleaned_data['cvv']
    
    # In a production environment, you would process with a payment gateway
    # For demo purposes, we'll simulate success if card number ends with 4242
    # and failure if it ends with 4444
    if card_number.endswith('4444'):
        messages.error(request, "Payment failed. Please try a different card.")
        return redirect('payment_process')
    
    # Generate a fake transaction ID
    transaction_id = f"CC-{uuid.uuid4().hex[:12].upper()}"
    
    # Create payment record
    payment = Payment.objects.create(
        order=order,
        payment_method='CREDIT_CARD',
        amount=order.total_amount,
        transaction_id=transaction_id,
        status='COMPLETED'
    )
    
    # Mark order as paid
    order.mark_as_paid()
    
    # Create shipment record
    create_shipment(order)
    
    # Redirect to order confirmation
    return redirect('order_confirmation', order_id=order.id)

def process_bank_transfer_payment(request, order, form):
    """Process bank transfer payment"""
    # Save the bank transfer payment
    bank_transfer = form.save(commit=False)
    bank_transfer.order = order
    bank_transfer.payment_method = 'BANK_TRANSFER'
    bank_transfer.amount = order.total_amount
    bank_transfer.status = 'PENDING'  # Bank transfers need verification
    bank_transfer.save()
    
    # For demo purposes, we'll mark the order as processing
    order.status = 'PROCESSING'
    order.save()
    
    # Create shipment record (will be processed after payment verification)
    create_shipment(order)
    
    messages.success(request, "Your bank transfer information has been recorded. Your order will be processed once payment is verified.")
    
    # Redirect to order confirmation
    return redirect('order_confirmation', order_id=order.id)

def process_ussd_payment(request, order, form):
    """Process USSD payment"""
    # Get form data
    phone_number = form.cleaned_data['phone_number']
    bank_code = form.cleaned_data['bank_code']
    
    # Generate USSD reference
    ussd_ref = f"USSD-{uuid.uuid4().hex[:8].upper()}"
    
    # Generate USSD code (this would be from your payment provider)
    # For demo, we'll create a fake USSD code
    ussd_code = f"*{bank_code}*000*{ussd_ref}#"
    
    # Save the USSD payment
    ussd_payment = form.save(commit=False)
    ussd_payment.order = order
    ussd_payment.payment_method = 'USSD'
    ussd_payment.amount = order.total_amount
    ussd_payment.status = 'PENDING'
    ussd_payment.ussd_code = ussd_code
    ussd_payment.ussd_reference = ussd_ref
    ussd_payment.save()
    
    # For demo purposes, we'll mark the payment as completed
    # In a real implementation, you would check payment status via webhook or callback
    ussd_payment.status = 'COMPLETED'
    ussd_payment.transaction_id = ussd_ref
    ussd_payment.save()
    
    # Mark order as paid
    order.mark_as_paid()
    
    # Create shipment record
    create_shipment(order)
    
    messages.success(request, f"USSD payment successful. Your order has been processed.")
    
    # Redirect to order confirmation
    return redirect('order_confirmation', order_id=order.id)

def process_paystack_payment(request, order, form):
    """Process Paystack payment"""
    # Get email from form
    email = form.cleaned_data['email']
    
    # Save the Paystack payment
    paystack_payment = form.save(commit=False)
    paystack_payment.order = order
    paystack_payment.payment_method = 'PAYSTACK'
    paystack_payment.amount = order.total_amount
    paystack_payment.status = 'PENDING'
    paystack_payment.save()
    
    # In a real implementation, you would initialize a Paystack transaction
    # and redirect to Paystack's payment page
    
    # For demo purposes, we'll simulate a successful payment
    reference = f"PS-{uuid.uuid4().hex[:12].upper()}"
    paystack_payment.paystack_reference = reference
    paystack_payment.status = 'COMPLETED'
    paystack_payment.transaction_id = reference
    paystack_payment.save()
    
    # Mark order as paid
    order.mark_as_paid()
    
    # Create shipment record
    create_shipment(order)
    
    messages.success(request, "Paystack payment successful. Your order has been processed.")
    
    # Redirect to order confirmation
    return redirect('order_confirmation', order_id=order.id)

def process_cod_payment(request, order, form):
    """Process cash on delivery payment"""
    # Save the COD payment
    cod_payment = form.save(commit=False)
    cod_payment.order = order
    cod_payment.payment_method = 'CASH_ON_DELIVERY'
    cod_payment.amount = order.total_amount
    cod_payment.status = 'PENDING'  # Will be completed on delivery
    cod_payment.save()
    
    # For cash on delivery, we just mark the order as PROCESSING
    order.status = 'PROCESSING'
    order.save()
    
    # Create shipment record
    create_shipment(order)
    
    messages.success(request, "Your cash on delivery order has been placed. Payment will be collected upon delivery.")
    
    # Redirect to order confirmation
    return redirect('order_confirmation', order_id=order.id)

def create_shipment(order):
    """Create a shipment record for the order"""
    tracking_number = f"TRK-{uuid.uuid4().hex[:10].upper()}"
    Shipment.objects.create(
        order=order,
        tracking_number=tracking_number,
        carrier="FastShip",
        status='PROCESSING'
    )

def order_confirmation(request, order_id):
    """View for order confirmation page"""
    order = get_object_or_404(Order, id=order_id)
    
    # Clear order ID from session
    if 'order_id' in request.session:
        del request.session['order_id']
    
    return render(request, 'payments/order_confirmation.html', {
        'order': order
    })

@login_required
def order_history(request):
    """View for order history page"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'payments/order_history.html', {
        'orders': orders
    })


@csrf_exempt
def paystack_webhook(request):
    """Webhook to receive Paystack payment notifications"""
    if request.method != 'POST':
        return HttpResponse(status=405)
    
    # Parse webhook data
    try:
        payload = json.loads(request.body)
        event = payload.get('event')
        data = payload.get('data', {})
        reference = data.get('reference')
        
        # Verify the event is for a charge.success
        if event == 'charge.success':
            # Find the payment by reference
            try:
                payment = PaystackPayment.objects.get(paystack_reference=reference)
                
                # Update payment status
                payment.status = 'COMPLETED'
                payment.transaction_id = reference
                payment.response_data = data
                payment.save()
                
                # Mark order as paid
                payment.order.mark_as_paid()
                
                return HttpResponse(status=200)
            except PaystackPayment.DoesNotExist:
                return HttpResponse('Payment not found', status=400)
        
        return HttpResponse(status=200)
    except Exception as e:
        return HttpResponse(str(e), status=400)

def check_payment_status(request, payment_id):
    """Check the status of a payment"""
    try:
        payment = get_object_or_404(Payment, id=payment_id)
        
        # Check if payment is completed
        if payment.status == 'COMPLETED':
            return JsonResponse({
                'status': 'success',
                'message': 'Payment completed successfully',
                'redirect_url': reverse('order_confirmation', args=[payment.order.id])
            })
        
        # Check if payment is pending
        return JsonResponse({
            'status': 'pending',
            'message': 'Payment is still being processed'
        })
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        })

def payment_success(request):
    """View for payment success page"""
    order_id = request.GET.get('order_id')
    if order_id:
        order = get_object_or_404(Order, id=order_id)
        return render(request, 'payments/payment_success.html', {'order': order})
    return redirect('book_list')

def payment_failed(request):
    """View for payment failed page"""
    order_id = request.GET.get('order_id')
    error = request.GET.get('error', 'Payment processing failed')
    
    context = {
        'error': error
    }
    
    if order_id:
        try:
            order = Order.objects.get(id=order_id)
            context['order'] = order
        except Order.DoesNotExist:
            pass
    
    return render(request, 'payments/payment_failed.html', context)

@require_POST
def place_order(request):
    """Process the order"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('cart_detail')
    
    # Get shipping method from session or default to STANDARD
    shipping_method = request.session.get('shipping_method', 'STANDARD')
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    tax = cart.get_tax()
    shipping_cost = cart.get_shipping_cost(shipping_method)
    total = cart.get_final_total(shipping_method)
    
    # Create the order
    order = Order(
        user=request.user if request.user.is_authenticated else None,
        first_name=request.POST.get('first_name'),
        last_name=request.POST.get('last_name'),
        email=request.POST.get('email'),
        phone=request.POST.get('phone', ''),
        
        # Shipping information
        shipping_address=request.POST.get('shipping_address'),
        shipping_address2=request.POST.get('shipping_address2', ''),
        shipping_city=request.POST.get('shipping_city'),
        shipping_state=request.POST.get('shipping_state'),
        shipping_country=request.POST.get('shipping_country'),
        shipping_zip=request.POST.get('shipping_zip'),
        shipping_method=shipping_method,
        
        # Billing information (if different from shipping)
        billing_address=request.POST.get('billing_address', ''),
        billing_address2=request.POST.get('billing_address2', ''),
        billing_city=request.POST.get('billing_city', ''),
        billing_state=request.POST.get('billing_state', ''),
        billing_country=request.POST.get('billing_country', ''),
        billing_zip=request.POST.get('billing_zip', ''),
        
        # Order details
        subtotal=subtotal,
        shipping_cost=shipping_cost,
        tax=tax,
        total_amount=total,
        
        # Payment details
        payment_method=request.POST.get('payment_method', 'CREDIT_CARD'),
        status='PENDING'
    )
    order.save()
    
    # Create order items
    for item in cart:
        OrderItem.objects.create(
            order=order,
            book=item['book'],
            quantity=item['quantity'],
            price=item['price']
        )
    
    # Create payment record
    payment = Payment.objects.create(
        order=order,
        payment_method=order.payment_method,
        amount=total,
        status='PENDING'
    )
    
    # Store order ID in session for payment processing
    request.session['order_id'] = order.id
    
    # Clear the cart
    cart.clear()
    
    # Redirect to payment page
    return redirect('payment_process')

def payment_process(request):
    """Process payment for the order"""
    # Get order from session
    order_id = request.session.get('order_id')
    if not order_id:
        messages.error(request, "No order found")
        return redirect('book_list')
    
    order = get_object_or_404(Order, id=order_id)
    payment = order.payments.first()
    
    if request.method == 'POST':
        # Process payment (this would normally integrate with a payment gateway)
        # For demonstration, we'll just mark the payment as completed
        
        # Generate a fake transaction ID
        transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
        
        # Mark payment as completed
        payment.mark_as_completed(transaction_id)
        
        # Create shipment record
        tracking_number = f"TRK-{uuid.uuid4().hex[:10].upper()}"
        shipment = Shipment.objects.create(
            order=order,
            tracking_number=tracking_number,
            carrier="FastShip",
            status='PROCESSING'
        )
        
        # Redirect to order confirmation
        return redirect('order_confirmation', order_id=order.id)
    
    return render(request, 'payments/payment_process.html', {
        'order': order,
        'payment': payment
    })


@login_required
def order_confirmation(request, order_id):
    """View for order confirmation page"""
    order = get_object_or_404(Order, id=order_id)
    
    # Clear order ID from session
    if 'order_id' in request.session:
        del request.session['order_id']
    
    return render(request, 'payments/order_confirmation.html', {
        'order': order
    })

@login_required
def order_history(request):
    """View for order history page"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'payments/order_history.html', {
        'orders': orders
    })

@login_required
def order_detail(request, order_id):
    """View for order detail page"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'payments/order_detail.html', {
        'order': order
    })

def update_cart(request):
    if request.method == 'POST':
        # Process the form data
        for key, value in request.POST.items():
            if key.startswith('quantity_'):
                book_id = key.split('_')[1]
                quantity = int(value)
                # Update the cart item quantity
                cart_item = CartItem.objects.get(user=request.user, book_id=book_id)
                cart_item.quantity = quantity
                cart_item.save()
        return redirect('cart')
    return redirect('cart')

def remove_from_cart(request, book_id):
    CartItem.objects.filter(user=request.user, book_id=book_id).delete()
    return redirect('cart')

# Add this function to your existing views.py file

def cart_clear(request):
    cart = Cart(request)
    cart.clear()
    messages.success(request, "Your cart has been cleared.")
    return redirect('cart_detail')


def donation_view(request):
    if request.method == 'POST':
        form = DonationForm(request.POST)
        if form.is_valid():
            donation = form.save(commit=False)
            
            # Create Stripe checkout session
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': 'Donation',
                        },
                        'unit_amount': int(donation.amount * 100),
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=request.build_absolute_uri(reverse('donation_success')) + f'?donation_id={donation.id}',
                cancel_url=request.build_absolute_uri(reverse('donation_cancel')),
                client_reference_id=str(donation.id),
            )
            
            donation.save()
            return redirect(checkout_session.url)
    else:
        form = DonationForm()
    
    return render(request, 'payments/donation.html', {
        'form': form,
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY
    })

def advertisement_view(request):
    if request.method == 'POST':
        form = AdvertisementForm(request.POST, request.FILES)
        if form.is_valid():
            ad = form.save(commit=False)
            
            # Create Stripe checkout session
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': 'Advertisement',
                        },
                        'unit_amount': int(ad.amount * 100),
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=request.build_absolute_uri(reverse('ad_success')) + f'?ad_id={ad.id}',
                cancel_url=request.build_absolute_uri(reverse('ad_cancel')),
                client_reference_id=str(ad.id),
            )
            
            ad.save()
            return redirect(checkout_session.url)
    else:
        form = AdvertisementForm()
    
    return render(request, 'payments/advertisement.html', {
        'form': form,
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY
    })

@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        return HttpResponse(status=400)
    
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        
        client_reference_id = session.get('client_reference_id')
        payment_intent = session.get('payment_intent')
        
        # Handle different payment types
        if 'order_id' in request.GET:
            order = get_object_or_404(Order, id=client_reference_id)
            order.payment_id = payment_intent
            order.status = 'processing'
            order.save()
        elif 'donation_id' in request.GET:
            donation = get_object_or_404(Donation, id=client_reference_id)
            donation.payment_id = payment_intent
            donation.save()
        elif 'ad_id' in request.GET:
            ad = get_object_or_404(Advertisement, id=client_reference_id)
            ad.payment_id = payment_intent
            ad.save()
    
    return HttpResponse(status=200)

def payment_success(request):
    order_id = request.GET.get('order_id')
    if order_id:
        order = get_object_or_404(Order, id=order_id)
        return render(request, 'payments/success.html', {'order': order})
    return redirect('home')

def payment_cancel(request):
    return render(request, 'payments/cancel.html')

def donation_success(request):
    donation_id = request.GET.get('donation_id')
    if donation_id:
        donation = get_object_or_404(Donation, id=donation_id)
        return render(request, 'payments/donation_success.html', {'donation': donation})
    return redirect('home')

def donation_cancel(request):
    return render(request, 'payments/donation_cancel.html')

def ad_success(request):
    ad_id = request.GET.get('ad_id')
    if ad_id:
        ad = get_object_or_404(Advertisement, id=ad_id)
        return render(request, 'payments/ad_success.html', {'ad': ad})
    return redirect('home')

def ad_cancel(request):
    return render(request, 'payments/ad_cancel.html')
