import json
import uuid
import requests
import logging
from django.conf import settings
from django.urls import reverse
from .models import Order, Payment

logger = logging.getLogger(__name__)

class PaymentProcessor:
    """Base class for payment processors"""
    
    def __init__(self, order, request=None):
        self.order = order
        self.request = request
        
    def process_payment(self):
        raise NotImplementedError("Subclasses must implement process_payment")
        
    def verify_payment(self, payment_data):
        raise NotImplementedError("Subclasses must implement verify_payment")
        
    def create_payment_record(self, amount, reference, status, method, metadata=None):
        return Payment.objects.create(
            order=self.order,
            amount=amount,
            reference=reference,
            status=status,
            method=method,
            metadata=json.dumps(metadata) if metadata else None
        )


class CreditCardProcessor(PaymentProcessor):
    """Process credit card payments"""
    
    def process_payment(self, card_data):
        # In a real implementation, you would integrate with a payment gateway
        # This is a simplified example
        try:
            # Generate a unique reference
            reference = f"CC-{uuid.uuid4().hex[:10]}"
            
            # In production, you would send card_data to your payment processor
            # and get a response
            
            # For demo purposes, we'll simulate a successful payment
            payment = self.create_payment_record(
                amount=self.order.total_price,
                reference=reference,
                status='pending',
                method='credit_card',
                metadata={
                    'card_last4': card_data.get('card_number', '')[-4:],
                    'card_brand': self._detect_card_brand(card_data.get('card_number', '')),
                }
            )
            
            # Update order status
            self.order.payment_status = 'processing'
            self.order.save()
            
            return {
                'success': True,
                'reference': reference,
                'message': 'Payment is being processed'
            }
            
        except Exception as e:
            logger.error(f"Credit card payment error: {str(e)}")
            return {
                'success': False,
                'message': 'Payment processing failed'
            }
    
    def verify_payment(self, payment_data):
        # In a real implementation, you would verify with the payment gateway
        # For demo purposes, we'll simulate verification
        try:
            reference = payment_data.get('reference')
            payment = Payment.objects.get(reference=reference)
            
            # Simulate successful verification
            payment.status = 'completed'
            payment.save()
            
            # Update order
            self.order.payment_status = 'paid'
            self.order.save()
            
            return {
                'success': True,
                'message': 'Payment verified successfully'
            }
        except Payment.DoesNotExist:
            return {
                'success': False,
                'message': 'Payment reference not found'
            }
        except Exception as e:
            logger.error(f"Payment verification error: {str(e)}")
            return {
                'success': False,
                'message': 'Payment verification failed'
            }
    
    def _detect_card_brand(self, card_number):
        """Detect card brand based on first digits"""
        if not card_number:
            return 'Unknown'
            
        # Remove spaces and non-numeric characters
        card_number = ''.join(filter(str.isdigit, card_number))
        
        if card_number.startswith('4'):
            return 'Visa'
        elif card_number.startswith(('51', '52', '53', '54', '55')):
            return 'MasterCard'
        elif card_number.startswith(('34', '37')):
            return 'American Express'
        elif card_number.startswith('6'):
            return 'Discover'
        else:
            return 'Unknown'


class PaystackProcessor(PaymentProcessor):
    """Process payments using Paystack"""
    
    def __init__(self, order, request=None):
        super().__init__(order, request)
        self.secret_key = settings.PAYSTACK_SECRET_KEY
        self.public_key = settings.PAYSTACK_PUBLIC_KEY
        self.base_url = 'https://api.paystack.co'
        
    def process_payment(self):
        try:
            # Generate a unique reference
            reference = f"PS-{uuid.uuid4().hex[:10]}"
            
            callback_url = self.request.build_absolute_uri(
                reverse('payments:paystack_callback')
            )
            
            # Create payment record
            payment = self.create_payment_record(
                amount=self.order.total_price,
                reference=reference,
                status='pending',
                method='paystack'
            )
            
            # Initialize transaction with Paystack
            headers = {
                'Authorization': f'Bearer {self.secret_key}',
                'Content-Type': 'application/json'
            }
            
            data = {
                'amount': int(self.order.total_price * 100),  # Paystack expects amount in kobo (smallest currency unit)
                'email': self.order.email,
                'reference': reference,
                'callback_url': callback_url,
                'metadata': {
                    'order_id': self.order.id,
                    'custom_fields': [
                        {
                            'display_name': 'Order ID',
                            'variable_name': 'order_id',
                            'value': self.order.id
                        }
                    ]
                }
            }
            
            response = requests.post(
                f'{self.base_url}/transaction/initialize',
                headers=headers,
                json=data
            )
            
            if response.status_code == 200:
                response_data = response.json()
                if response_data['status']:
                    # Update payment with Paystack data
                    payment.metadata = json.dumps({
                        'authorization_url': response_data['data']['authorization_url'],
                        'access_code': response_data['data']['access_code']
                    })
                    payment.save()
                    
                    # Update order status
                    self.order.payment_status = 'processing'
                    self.order.save()
                    
                    return {
                        'success': True,
                        'reference': reference,
                        'authorization_url': response_data['data']['authorization_url'],
                        'message': 'Payment initialized'
                    }
            
            # If we get here, something went wrong
            return {
                'success': False,
                'message': 'Failed to initialize payment'
            }
            
        except Exception as e:
            logger.error(f"Paystack payment error: {str(e)}")
            return {
                'success': False,
                'message': 'Payment processing failed'
            }
    
    def verify_payment(self, reference):
        try:
            headers = {
                'Authorization': f'Bearer {self.secret_key}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(
                f'{self.base_url}/transaction/verify/{reference}',
                headers=headers
            )
            
            if response.status_code == 200:
                response_data = response.json()
                if response_data['status'] and response_data['data']['status'] == 'success':
                    # Get payment record
                    payment = Payment.objects.get(reference=reference)
                    payment.status = 'completed'
                    payment.metadata = json.dumps(response_data['data'])
                    payment.save()
                    
                    # Update order
                    self.order.payment_status = 'paid'
                    self.order.save()
                    
                    return {
                        'success': True,
                        'message': 'Payment verified successfully'
                    }
            
            # If we get here, verification failed
            return {
                'success': False,
                'message': 'Payment verification failed'
            }
            
        except Payment.DoesNotExist:
            return {
                'success': False,
                'message': 'Payment reference not found'
            }
        except Exception as e:
            logger.error(f"Paystack verification error: {str(e)}")
            return {
                'success': False,
                'message': 'Payment verification failed'
            }


class BankTransferProcessor(PaymentProcessor):
    """Process bank transfer payments"""
    
    def process_payment(self):
        try:
            # Generate a unique reference
            reference = f"BT-{uuid.uuid4().hex[:10]}"
            
            # Create payment record
            payment = self.create_payment_record(
                amount=self.order.total_price,
                reference=reference,
                status='pending',
                method='bank_transfer'
            )
            
            # Update order status
            self.order.payment_status = 'awaiting_payment'
            self.order.save()
            
            # Get bank account details from settings
            bank_details = {
                'bank_name': settings.BANK_NAME,
                'account_name': settings.BANK_ACCOUNT_NAME,
                'account_number': settings.BANK_ACCOUNT_NUMBER
            }
            
            return {
                'success': True,
                'reference': reference,
                'bank_details': bank_details,
                'message': 'Please complete the bank transfer using the provided details'
            }
            
        except Exception as e:
            logger.error(f"Bank transfer processing error: {str(e)}")
            return {
                'success': False,
                'message': 'Failed to process bank transfer request'
            }
    
    def verify_payment(self, reference):
        # Bank transfers typically require manual verification
        # This would be done in the admin interface
        return {
            'success': True,
            'message': 'Bank transfers require manual verification by our team'
        }


class USSDProcessor(PaymentProcessor):
    """Process USSD payments"""
    
    def process_payment(self, bank_code=None):
        try:
            # Generate a unique reference
            reference = f"USSD-{uuid.uuid4().hex[:10]}"
            
            # Create payment record
            payment = self.create_payment_record(
                amount=self.order.total_price,
                reference=reference,
                status='pending',
                method='ussd',
                metadata={'bank_code': bank_code} if bank_code else None
            )
            
            # Update order status
            self.order.payment_status = 'awaiting_payment'
            self.order.save()
            
            # Get USSD codes for different banks
            ussd_codes = self._get_ussd_codes(bank_code)
            
            return {
                'success': True,
                'reference': reference,
                'ussd_codes': ussd_codes,
                'message': 'Please dial the USSD code for your bank to complete payment'
            }
            
        except Exception as e:
            logger.error(f"USSD processing error: {str(e)}")
            return {
                'success': False,
                'message': 'Failed to process USSD payment request'
            }
    
    def verify_payment(self, reference):
        # USSD payments typically require callback from the payment provider
        # or manual verification
        return {
            'success': True,
            'message': 'USSD payments are verified automatically when completed'
        }
    
    def _get_ussd_codes(self, bank_code=None):
        """Get USSD codes for different banks"""
        ussd_codes = {
            'gtb': {
                'name': 'GTBank',
                'code': '*737*Amount*Reference#'
            },
            'first_bank': {
                'name': 'First Bank',
                'code': '*894*Amount*Reference#'
            },
            'zenith': {
                'name': 'Zenith Bank',
                'code': '*966*Amount*Reference#'
            },
            'access': {
                'name': 'Access Bank',
                'code': '*901*Amount*Reference#'
            },
            'uba': {
                'name': 'UBA',
                'code': '*919*Amount*Reference#'
            }
        }
        
        if bank_code and bank_code in ussd_codes:
            return {bank_code: ussd_codes[bank_code]}
        
        return ussd_codes


class CashOnDeliveryProcessor(PaymentProcessor):
    """Process cash on delivery payments"""
    
    def process_payment(self):
        try:
            # Generate a unique reference
            reference = f"COD-{uuid.uuid4().hex[:10]}"
            
            # Create payment record
            payment = self.create_payment_record(
                amount=self.order.total_price,
                reference=reference,
                status='pending',
                method='cash_on_delivery'
            )
            
            # Update order status
            self.order.payment_status = 'awaiting_payment'
            self.order.save()
            
            return {
                'success': True,
                'reference': reference,
                'message': 'Your order has been placed. Payment will be collected upon delivery.'
            }
            
        except Exception as e:
            logger.error(f"Cash on delivery processing error: {str(e)}")
            return {
                'success': False,
                'message': 'Failed to process cash on delivery request'
            }
    
    def verify_payment(self, reference):
        # Cash on delivery payments are verified upon delivery
        return {
            'success': True,
            'message': 'Cash on delivery payments are verified upon delivery'
        }
