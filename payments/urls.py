from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [

    # Donation URLs
    #path('donation/process/', views.process_donation, name='process_donation'),
    #path('donation/success/<uuid:donation_id>/', views.donation_success, name='donation_success'),
    #path('donation/status/<str:reference>/', views.donation_status, name='donation_status'),
    path('donation/paystack/callback/', views.paystack_webhook, name='paystack_webhook'),
    # Cart URLs
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:book_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:book_id>/', views.cart_remove, name='cart_remove'),
    path('cart/update/', views.cart_update, name='cart_update'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    path('cart/add-ajax/', views.cart_add_ajax, name='cart_add_ajax'),
    path('cart/update-shipping/', views.update_shipping_method, name='update_shipping_method'),
    
    # Checkout URLs
    path('checkout/', views.checkout, name='checkout'),
    path('checkout/place-order/', views.place_order, name='place_order'),
    path('checkout/payment/', views.payment_process, name='payment_process'),
    path('paystack-webhook/', views.paystack_webhook, name='paystack_webhook'),
    path('check-payment-status/<str:payment_id>/', views.check_payment_status, name='check_payment_status'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('payment-failed/', views.payment_failed, name='payment_failed'),
    path('checkout/confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    
    # Order URLs
    path('orders/', views.order_history, name='order_history'),
    path('orders/<int:order_number>/', views.order_detail, name='order_detail'),
    
    # Payment method selection
    path('payment-method/<int:order_id>/', views.payment_process, name='payment_method'),
    path('credit-card/<int:order_id>/', views.process_credit_card_payment, name='process_credit_card_payment'),
    path('paystack/<int:order_id>/', views.process_paystack_payment, name='process_paystack_payment'),
    path('paystack/callback/', views.payment_process, name='paystack_callback'),
    path('bank-transfer/<int:order_id>/', views.process_bank_transfer_payment, name='process_bank_transfer_payment'),
    path('ussd/<int:order_id>/', views.process_ussd_payment, name='process_ussd_payment'),
    
    # Cash on delivery payment
    path('cash-on-delivery/<int:order_id>/', views.process_cod_payment, name='process_cod_payment'),
    
    # Payment confirmation
    path('confirmation/<int:order_id>/', views.order_confirmation, name='payment_confirmation'),
    
    # Verify payment status (AJAX)
    path('verify-status/<int:order_id>/', views.check_payment_status, name='check_payment_status'),
    
    # Webhook for payment providers
    path('webhook/', views.paystack_webhook, name='paystack_webhook'),
    path('webhook/', views.stripe_webhook, name='stripe_webhook'),

    # Advertisement 
    path('advertisement/', views.advertisement, name='advertisement'),
]

