from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponse
from django.conf import settings
from django.urls import reverse
import json
import uuid
from decimal import Decimal
from books.models import Book
from .models import Cart, Order, OrderItem, Payment, Shipment, BankAccount, Transaction
from .forms import AdvertisementForm
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction as db_transaction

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
    return redirect('payments:cart_detail')  # Updated with namespace

def cart_remove(request, book_id):
    """Remove a book from the cart"""
    cart = Cart(request)
    book = get_object_or_404(Book, id=book_id)
    cart.remove(book)
    return redirect('payments:cart_detail')  # Updated with namespace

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
    return redirect('payments:cart_detail')  # Updated with namespace

@require_POST
def cart_clear(request):
    """Clear the cart"""
    cart = Cart(request)
    cart.clear()
    
    # Return JSON response if AJAX request
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    messages.success(request, "Your cart has been cleared.")
    return redirect('payments:cart_detail')  # Updated with namespace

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

def checkout(request):
    """View for checkout page"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('payments:cart_detail')  # Updated with namespace
    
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
def place_order(request):
    """Process the order"""
    cart = Cart(request)
    if len(cart) == 0:
        messages.error(request, "Your cart is empty")
        return redirect('payments:cart_detail')  # Updated with namespace
    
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
    return redirect('payments:payment_process')  # Updated with namespace

def payment_process(request):
    """Process payment for the order"""
    # Get order from session
    order_id = request.session.get('order_id')
    if not order_id:
        messages.error(request, "No order found")
        return redirect('books:book_list')  # Assuming book_list is in books app
    
    order = get_object_or_404(Order, id=order_id)
    payment = order.payments.first()
    
    # Load payment configuration
    try:
        from django.conf import settings
        paystack_public_key = settings.PAYSTACK_PUBLIC_KEY
    except (ImportError, AttributeError):
        paystack_public_key = "pk_test_paystackpublickeyhere"
    
    # Handle form submission and payment processing
    if request.method == 'POST':
        payment_method = payment.payment_method
        
        if payment_method == 'CREDIT_CARD':
            # Process credit card payment
            return process_credit_card_payment(request, order, payment)
        
        elif payment_method == 'PAYPAL':
            # Process PayPal payment
            return process_paypal_payment(request, order, payment)
        
        elif payment_method == 'BANK_TRANSFER':
            # Process bank transfer payment
            return process_bank_transfer_payment(request, order, payment)
        
        elif payment_method == 'PAYSTACK':
            # Process Paystack payment
            return process_paystack_payment(request, order, payment)
        
        elif payment_method == 'USSD':
            # Process USSD payment
            return process_ussd_payment(request, order, payment)
        
        elif payment_method == 'CASH_ON_DELIVERY':
            # Process cash on delivery
            return process_cod_payment(request, order, payment)
        
        else:
            messages.error(request, "Invalid payment method")
            return redirect('payments:payment_process')  # Updated with namespace
    
    # For USSD payments, get available providers
    ussd_providers = None
    if payment.payment_method == 'USSD':
        from .ussd import get_ussd_providers
        ussd_providers = get_ussd_providers()
    
    return render(request, 'payments/payment_process.html', {
        'order': order,
        'payment': payment,
        'paystack_public_key': paystack_public_key,
        'ussd_providers': ussd_providers,
    })

def process_credit_card_payment(request, order, payment):
    """Process credit card payment"""
    # In a real implementation, this would integrate with a payment processor
    # Here we'll simulate a successful payment
    
    # Get card details from the form
    card_number = request.POST.get('card_number', '')
    expiry = request.POST.get('expiry', '')
    cvv = request.POST.get('cvv', '')
    card_holder = request.POST.get('card_holder', '')
    
    # Validate card details (simplified)
    if not all([card_number, expiry, cvv, card_holder]):
        messages.error(request, "Please fill in all card details")
        return redirect('payments:payment_process')  # Updated with namespace
    
    # In a production environment, you would process with a payment gateway
    # For demo purposes, we'll simulate success if card number ends with 4242
    # and failure if it ends with 4444
    if card_number.endswith('4444'):
        messages.error(request, "Payment failed. Please try a different card.")
        return redirect('payments:payment_process')  # Updated with namespace
    
    # Generate a fake transaction ID
    transaction_id = f"CC-{uuid.uuid4().hex[:12].upper()}"
    
    # Mark payment as completed
    payment.mark_as_completed(transaction_id)
    payment.gateway_reference = transaction_id
    payment.response_data = {
        'status': 'success',
        'message': 'Payment was successful',
        'card_type': 'Visa' if card_number.startswith('4') else 'Mastercard',
        'last4': card_number[-4:],
    }
    payment.save()
    
    # Create shipment record
    create_shipment(order)
    
    # Redirect to order confirmation
    return redirect('payments:order_confirmation', order_id=order.id)  # Updated with namespace

def process_paystack_payment(request, order, payment):
    """Process Paystack payment"""
    from .paystack import PaystackAPI, convert_to_kobo
    
    # Initialize Paystack payment
    try:
        reference = request.POST.get('paystack_reference')
        
        # If we have a reference, verify the payment
        if reference:
            paystack = PaystackAPI()
            response = paystack.verify_transaction(reference)
            
            if response.get('status') and response.get('data', {}).get('status') == 'success':
                # Payment was successful
                payment.mark_as_completed(reference)
                payment.paystack_reference = reference
                payment.gateway_reference = reference
                payment.payment_method_category = 'PAYSTACK'
                payment.response_data = response.get('data', {})
                payment.save()
                
                # Create shipment record
                create_shipment(order)
                
                # Redirect to order confirmation
                return redirect('payments:order_confirmation', order_id=order.id)  # Updated with namespace
            else:
                messages.error(request, "Payment verification failed. Please try again.")
                return redirect('payments:payment_process')  # Updated with namespace
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")
        return redirect('payments:payment_process')  # Updated with namespace
    
    # Payment wasn't verified, display error
    messages.error(request, "Payment was not completed. Please try again.")
    return redirect('payments:payment_process')  # Updated with namespace

def process_ussd_payment(request, order, payment):
    """Process USSD payment"""
    from .ussd import generate_ussd_reference, get_ussd_template
    
    bank_code = request.POST.get('ussd_bank')
    phone_number = request.POST.get('phone_number')
    
    if not all([bank_code, phone_number]):
        messages.error(request, "Please select a bank and enter your phone number")
        return redirect('payments:payment_process')  # Updated with namespace
    
    # Generate USSD reference
    ussd_ref = generate_ussd_reference()
    
    # Generate USSD code
    account_number = "1234567890"  # Replace with your merchant account number
    amount = int(order.total_amount)
    ussd_code = get_ussd_template(bank_code, account_number, amount, ussd_ref)
    
    # Save USSD details
    payment.ussd_reference = ussd_ref
    payment.ussd_code = ussd_code
    payment.payment_method_category = 'USSD'
    payment.save()
    
    # For demo purposes, we'll mark the payment as completed
    # In a real implementation, you would check payment status via webhook or callback
    
    # Generate a fake transaction ID
    transaction_id = f"USSD-{uuid.uuid4().hex[:12].upper()}"
    
    # Mark payment as completed
    payment.mark_as_completed(transaction_id)
    
    # Create shipment record
    create_shipment(order)
    
    # Redirect to order confirmation
    return redirect('payments:order_confirmation', order_id=order.id)  # Updated with namespace

def process_bank_transfer_payment(request, order, payment):
    """Process bank transfer payment"""
    # In a real implementation, this would be verified via webhook or manual check
    # Here we'll simulate a successful payment for demo purposes
    
    # Generate a fake transaction ID
    transaction_id = f"BT-{uuid.uuid4().hex[:12].upper()}"
    
    # Mark payment as completed
    payment.mark_as_completed(transaction_id)
    payment.bank_reference = request.POST.get('transfer_reference', transaction_id)
    payment.payment_method_category = 'BANK_TRANSFER'
    payment.save()
    
    # Create shipment record
    create_shipment(order)
    
    # Redirect to order confirmation
    return redirect('payments:order_confirmation', order_id=order.id)  # Updated with namespace

def process_cod_payment(request, order, payment):
    """Process cash on delivery payment"""
    # For cash on delivery, we just mark the order as PROCESSING
    order.status = 'PROCESSING'
    order.save()
    
    # Update payment
    payment.status = 'PENDING'  # Will be completed on delivery
    payment.payment_method_category = 'COD'
    payment.save()
    
    # Create shipment record
    create_shipment(order)
    
    # Redirect to order confirmation
    return redirect('payments:order_confirmation', order_id=order.id)  # Updated with namespace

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

@login_required
def order_detail(request, order_number):
    """View for order detail page"""
    order = get_object_or_404(Order, id=order_number, user=request.user)
    return render(request, 'payments/order_detail.html', {
        'order': order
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
                payment = Payment.objects.get(paystack_reference=reference)
                
                # Update payment status
                payment.mark_as_completed(reference)
                payment.response_data = data
                payment.save()
                
                # Create shipment
                create_shipment(payment.order)
                
                return HttpResponse(status=200)
            except Payment.DoesNotExist:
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
                'redirect_url': reverse('payments:order_confirmation', args=[payment.order.id])  # Updated with namespace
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
    return redirect('books:book_list')  # Assuming book_list is in books app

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

def advertisement(request):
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

@login_required
def internal_transfer_view(request):
    form = InternalTransferForm()
    if request.method == 'POST':
        form = InternalTransferForm(request.POST)
        if form.is_valid():
            recipient_username = form.cleaned_data['recipient']
            amount = form.cleaned_data['amount']

            try:
                sender_account = BankAccount.objects.get(user=request.user)
                recipient_user = User.objects.get(username=recipient_username)
                recipient_account = BankAccount.objects.get(user=recipient_user)

                if sender_account.balance < amount:
                    messages.error(request, "Insufficient funds.")
                    return redirect('internal_transfer')

                with db_transaction.atomic():
                    sender_account.balance -= amount
                    recipient_account.balance += amount
                    sender_account.save()
                    recipient_account.save()

                    Transaction.objects.create(
                        sender=request.user,
                        recipient=recipient_user,
                        amount=amount,
                        status='completed'
                    )
                messages.success(request, "Transfer successful!")
                return redirect('dashboard')

            except User.DoesNotExist:
                messages.error(request, "Recipient not found.")
            except Exception as e:
                messages.error(request, f"Error: {e}")
    return render(request, 'transfers/internal_transfer.html', {'form': form})