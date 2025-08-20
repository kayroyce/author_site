from django.contrib import admin
from .models import (
    Order, OrderItem, Payment, Shipment,
    BankTransferPayment, USSDPayment, PaystackPayment, CashOnDeliveryPayment
)

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['book']
    extra = 0

class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ['created_at', 'updated_at']

class ShipmentInline(admin.TabularInline):
    model = Shipment
    extra = 0
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'first_name', 'last_name', 'email', 'payment_method', 'total_amount', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'first_name', 'last_name', 'email']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [OrderItemInline, PaymentInline, ShipmentInline]
    fieldsets = (
        ('Customer Information', {
            'fields': ('user', 'order_number', 'first_name', 'last_name', 'email', 'phone')
        }),
        ('Shipping Information', {
            'fields': ('shipping_address', 'shipping_address2', 'shipping_city', 'shipping_state', 'shipping_country', 'shipping_zip', 'shipping_method')
        }),
        ('Billing Information', {
            'fields': ('billing_address', 'billing_address2', 'billing_city', 'billing_state', 'billing_country', 'billing_zip')
        }),
        ('Order Details', {
            'fields': ('subtotal', 'shipping_cost', 'tax', 'discount', 'total_amount')
        }),
        ('Payment Details', {
            'fields': ('payment_method', 'payment_id', 'is_paid', 'paid_at')
        }),
        ('Order Status', {
            'fields': ('status', 'notes', 'tracking_number', 'carrier')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['order', 'payment_method', 'amount', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order__order_number', 'transaction_id']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(BankTransferPayment)
class BankTransferPaymentAdmin(admin.ModelAdmin):
    list_display = ['get_order_number', 'bank_name', 'account_number', 'transfer_reference', 'created_at']
    list_filter = ['created_at']
    search_fields = ['order__order_number', 'bank_name', 'account_name', 'transfer_reference']
    
    def get_order_number(self, obj):
        return obj.order.order_number if obj.order else "N/A"
    get_order_number.short_description = "Order"
    get_order_number.admin_order_field = "order__order_number"

@admin.register(USSDPayment)
class USSDPaymentAdmin(admin.ModelAdmin):
    list_display = ['get_order_number', 'phone_number', 'bank_code', 'ussd_reference', 'created_at']
    list_filter = ['bank_code', 'created_at']
    search_fields = ['order__order_number', 'phone_number', 'ussd_reference']
    
    def get_order_number(self, obj):
        return obj.order.order_number if obj.order else "N/A"
    get_order_number.short_description = "Order"
    get_order_number.admin_order_field = "order__order_number"

@admin.register(PaystackPayment)
class PaystackPaymentAdmin(admin.ModelAdmin):
    list_display = ['get_order_number', 'email', 'paystack_reference', 'created_at']
    list_filter = ['created_at']
    search_fields = ['order__order_number', 'email', 'paystack_reference']
    
    def get_order_number(self, obj):
        return obj.order.order_number if obj.order else "N/A"
    get_order_number.short_description = "Order"
    get_order_number.admin_order_field = "order__order_number"

@admin.register(CashOnDeliveryPayment)
class CashOnDeliveryPaymentAdmin(admin.ModelAdmin):
    list_display = ['get_order_number', 'contact_phone', 'delivery_address', 'created_at']
    list_filter = ['created_at']
    search_fields = ['order__order_number', 'contact_phone', 'delivery_address']
    
    def get_order_number(self, obj):
        return obj.order.order_number if obj.order else "N/A"
    get_order_number.short_description = "Order"
    get_order_number.admin_order_field = "order__order_number"

@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = ['order', 'tracking_number', 'carrier', 'status', 'created_at']
    list_filter = ['status', 'carrier', 'created_at']
    search_fields = ['order__order_number', 'tracking_number']
    readonly_fields = ['created_at', 'updated_at']
