import json
import requests
from django.conf import settings
from django.urls import reverse
from decimal import Decimal

class PaystackAPI:
    """
    Wrapper class for Paystack API integration
    """
    BASE_URL = 'https://api.paystack.co'
    
    def __init__(self, secret_key=None):
        self.secret_key = secret_key or settings.PAYSTACK_SECRET_KEY
    
    def _make_request(self, method, endpoint, data=None, **kwargs):
        """Make a request to the Paystack API"""
        url = f"{self.BASE_URL}/{endpoint}"
        headers = {
            'Authorization': f"Bearer {self.secret_key}",
            'Content-Type': 'application/json',
        }
        
        if method.lower() == 'get':
            response = requests.get(url, headers=headers, params=kwargs)
        else:
            response = requests.request(
                method, url, headers=headers, 
                data=json.dumps(data) if data else None,
                **kwargs
            )
        
        return response.json()
    
    def initialize_transaction(self, email, amount, reference=None, callback_url=None, metadata=None):
        """
        Initialize a new Paystack transaction
        
        Args:
            email: Customer's email address
            amount: Amount in kobo/cents (e.g., 10000 for ₦100.00)
            reference: Unique transaction reference (optional)
            callback_url: URL to redirect to after payment
            metadata: Additional information to store with transaction
            
        Returns:
            Response from Paystack API
        """
        data = {
            'email': email,
            'amount': amount,
        }
        
        if reference:
            data['reference'] = reference
        
        if callback_url:
            data['callback_url'] = callback_url
        
        if metadata:
            data['metadata'] = metadata
        
        return self._make_request('post', 'transaction/initialize', data)
    
    def verify_transaction(self, reference):
        """
        Verify a transaction using the reference
        
        Args:
            reference: Transaction reference to verify
            
        Returns:
            Response from Paystack API
        """
        return self._make_request('get', f'transaction/verify/{reference}')
    
    def list_banks(self, country='nigeria'):
        """
        Get list of banks supported by Paystack
        
        Args:
            country: Country code (default: nigeria)
            
        Returns:
            Response from Paystack API with list of banks
        """
        return self._make_request('get', 'bank', country=country)
    
    def generate_ussd_code(self, email, amount, reference, ussd_type="737", metadata=None):
        """
        Generate a USSD code for payment
        
        Args:
            email: Customer's email
            amount: Amount in kobo/cents
            reference: Unique transaction reference
            ussd_type: USSD type (737, 919, etc.)
            metadata: Additional information
            
        Returns:
            Response with USSD code and instructions
        """
        data = {
            'email': email,
            'amount': amount,
            'reference': reference,
            'ussd_type': ussd_type
        }
        
        if metadata:
            data['metadata'] = metadata
        
        return self._make_request('post', 'charge/ussd', data)
    
    def check_authorization(self, reference):
        """
        Check if a transaction has been authorized
        
        Args:
            reference: Transaction reference
            
        Returns:
            Authorization status
        """
        return self._make_request('get', f'transaction/verify/{reference}')

def convert_to_kobo(amount_in_naira):
    """Convert Naira amount to kobo (smallest currency unit)"""
    return int(Decimal(amount_in_naira) * 100)
