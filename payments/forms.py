from django import forms
from django.core.validators import MinValueValidator, RegexValidator
import re
from datetime import datetime, date
from .models import (
    Order, Payment, BankTransferPayment, 
    USSDPayment, PaystackPayment, CashOnDeliveryPayment,
    Donation, Advertisement, CreditCardPayment, PaystackPayment, BankTransferPayment, USSDPayment
)

class InternalTransferForm(forms.Form):
    recipient = forms.CharField(max_length=150)
    amount = forms.DecimalField(max_digits=12, decimal_places=2)
    
class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'email', 'shipping_address', 'shipping_city', 'shipping_state', 'shipping_country', 'shipping_zip', 'phone']
        widgets = {
            'shipping_address': forms.Textarea(attrs={'rows': 3}),
        }

class CreditCardForm(forms.Form):
    MONTH_CHOICES = [(i, str(i)) for i in range(1, 13)]
    YEAR_CHOICES = [(i, str(i)) for i in range(2023, 2036)]
    
    card_number = forms.CharField(
        label='Card Number',
        required=True,
        widget=forms.TextInput(attrs={'placeholder': '1234 5678 9012 3456'})
    )
    card_holder = forms.CharField(
        label='Card Holder',
        required=True,
        widget=forms.TextInput(attrs={'placeholder': 'John Doe'})
    )
    expiry_month = forms.ChoiceField(
        label='Expiry Month',
        choices=MONTH_CHOICES,
        required=True
    )
    expiry_year = forms.ChoiceField(
        label='Expiry Year',
        choices=YEAR_CHOICES,
        required=True
    )
    cvv = forms.CharField(
        label='CVV',
        required=True,
        widget=forms.TextInput(attrs={'placeholder': '123'})
    )
    
    def clean_card_number(self):
        card_number = self.cleaned_data.get('card_number')
        # Remove spaces and non-numeric characters
        card_number = ''.join(filter(str.isdigit, card_number))
        
        if not card_number.isdigit():
            raise forms.ValidationError("Card number must contain only digits")
        
        if len(card_number) < 13 or len(card_number) > 19:
            raise forms.ValidationError("Card number must be between 13 and 19 digits")
        
        # Luhn algorithm for card number validation
        digits = [int(d) for d in card_number]
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(divmod(d * 2, 10))
        if checksum % 10 != 0:
            raise forms.ValidationError("Invalid card number")
        
        return card_number
    
    def clean_cvv(self):
        cvv = self.cleaned_data.get('cvv')
        if not cvv.isdigit():
            raise forms.ValidationError("CVV must contain only digits")
        
        if len(cvv) < 3 or len(cvv) > 4:
            raise forms.ValidationError("CVV must be 3 or 4 digits")
        
        return cvv

class BankTransferForm(forms.ModelForm):
    """Form for bank transfer payment"""
    class Meta:
        model = BankTransferPayment
        fields = ['bank_name', 'account_name', 'account_number', 'transfer_reference', 'transfer_date']
        widgets = {
            'transfer_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

class USSDPaymentForm(forms.ModelForm):
    """Form for USSD payment"""
    BANK_CHOICES = [
        ('044', 'Access Bank'),
        ('063', 'Access Bank (Diamond)'),
        ('050', 'EcoBank'),
        ('070', 'Fidelity Bank'),
        ('011', 'First Bank'),
        ('214', 'FCMB'),
        ('058', 'GTBank'),
        ('030', 'Heritage Bank'),
        ('082', 'Keystone Bank'),
        ('076', 'Polaris Bank'),
        ('039', 'Stanbic IBTC'),
        ('232', 'Sterling Bank'),
        ('032', 'Union Bank'),
        ('033', 'UBA'),
        ('215', 'Unity Bank'),
        ('035', 'Wema Bank'),
        ('057', 'Zenith Bank'),
    ]
    
    bank_code = forms.ChoiceField(
        label='Select Your Bank',
        choices=BANK_CHOICES,
        required=True
    )
    
    class Meta:
        model = USSDPayment
        fields = ['phone_number', 'bank_code']
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        # Remove spaces and non-numeric characters
        phone_number = ''.join(filter(str.isdigit, phone_number))
        
        if not phone_number.isdigit():
            raise forms.ValidationError("Phone number must contain only digits")
        
        if len(phone_number) < 10 or len(phone_number) > 15:
            raise forms.ValidationError("Please enter a valid phone number")
        
        return phone_number

class PaystackPaymentForm(forms.ModelForm):
    """Form for Paystack payment"""
    class Meta:
        model = PaystackPayment
        fields = ['email']

class CashOnDeliveryForm(forms.ModelForm):
    """Form for cash on delivery payment"""
    class Meta:
        model = CashOnDeliveryPayment
        fields = ['delivery_address', 'contact_phone', 'delivery_notes']
        widgets = {
            'delivery_address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'delivery_notes': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }

class AdvertisementForm(forms.ModelForm):
    class Meta:
        model = Advertisement
        fields = ['name', 'company', 'email', 'phone', 'image', 'url', 'position', 'start_date', 'end_date', 'amount']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'amount': forms.NumberInput(attrs={'min': 1, 'step': 0.01}),
        }

class OrderCancellationForm(forms.Form):
    """Form for cancelling an order"""
    reason = forms.ChoiceField(
        choices=Order.CANCELLATION_REASON_CHOICES,
        widget=forms.RadioSelect,
        required=True
    )
    notes = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Additional details about your cancellation'}),
        required=False
    )

class DonationForm(forms.ModelForm):
    """Base donation form"""
    class Meta:
        model = Donation
        fields = ['email', 'first_name', 'last_name', 'amount', 'currency', 'frequency', 'payment_method', 'is_anonymous']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'donation-form-input', 'required': True}),
            'first_name': forms.TextInput(attrs={'class': 'donation-form-input', 'required': True}),
            'last_name': forms.TextInput(attrs={'class': 'donation-form-input', 'required': True}),
            'amount': forms.NumberInput(attrs={'class': 'donation-form-input', 'min': '1', 'step': '0.01'}),
            'is_anonymous': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CreditCardForm(forms.ModelForm):
    """Credit card payment form with validation"""
    card_number = forms.CharField(
        max_length=19,
        validators=[RegexValidator(regex=r'^[0-9\s]{13,19}$', message='Enter a valid card number')],
        widget=forms.TextInput(attrs={
            'class': 'donation-form-input',
            'placeholder': '1234 5678 9012 3456',
            'maxlength': '19'
        })
    )
    
    expiry_date = forms.CharField(
        max_length=5,
        validators=[RegexValidator(regex=r'^(0[1-9]|1[0-2])\/([0-9]{2})$', message='Enter MM/YY format')],
        widget=forms.TextInput(attrs={
            'class': 'donation-form-input',
            'placeholder': 'MM/YY',
            'maxlength': '5'
        })
    )
    
    cvv = forms.CharField(
        max_length=4,
        validators=[RegexValidator(regex=r'^[0-9]{3,4}$', message='Enter a valid CVV')],
        widget=forms.TextInput(attrs={
            'class': 'donation-form-input',
            'placeholder': '123',
            'maxlength': '4'
        })
    )
    
    cardholder_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'donation-form-input',
            'placeholder': 'John Doe'
        })
    )
    
    class Meta:
        model = CreditCardPayment
        fields = []
    
    def clean_card_number(self):
        card_number = self.cleaned_data['card_number'].replace(' ', '')
        
        # Luhn algorithm validation
        if not self.luhn_check(card_number):
            raise forms.ValidationError('Invalid card number')
        
        # Check card type
        card_type = self.get_card_type(card_number)
        if not card_type:
            raise forms.ValidationError('Unsupported card type')
        
        return card_number
    
    def clean_expiry_date(self):
        expiry_date = self.cleaned_data['expiry_date']
        try:
            month, year = expiry_date.split('/')
            month = int(month)
            year = int('20' + year)  # Convert YY to YYYY
            
            # Check if card is expired
            today = date.today()
            if year < today.year or (year == today.year and month < today.month):
                raise forms.ValidationError('Card has expired')
            
            return expiry_date
        except (ValueError, IndexError):
            raise forms.ValidationError('Invalid expiry date format')
    
    @staticmethod
    def luhn_check(card_number):
        """Luhn algorithm for card validation"""
        def digits_of(n):
            return [int(d) for d in str(n)]
        
        digits = digits_of(card_number)
        odd_digits = digits[-1::-2]
        even_digits = digits[-2::-2]
        checksum = sum(odd_digits)
        for d in even_digits:
            checksum += sum(digits_of(d*2))
        return checksum % 10 == 0
    
    @staticmethod
    def get_card_type(card_number):
        """Determine card type from number"""
        if card_number.startswith('4'):
            return 'Visa'
        elif card_number.startswith(('51', '52', '53', '54', '55')):
            return 'Mastercard'
        elif card_number.startswith(('34', '37')):
            return 'American Express'
        elif card_number.startswith('6011'):
            return 'Discover'
        return None


class BankTransferForm(forms.ModelForm):
    """Bank transfer form"""
    class Meta:
        model = BankTransferPayment
        fields = ['transfer_reference', 'transfer_date', 'sender_name', 'sender_bank', 'proof_of_payment', 'notes']
        widgets = {
            'transfer_reference': forms.TextInput(attrs={
                'class': 'donation-form-input',
                'placeholder': 'Enter transfer reference from your bank'
            }),
            'transfer_date': forms.DateInput(attrs={
                'class': 'donation-form-input',
                'type': 'date'
            }),
            'sender_name': forms.TextInput(attrs={
                'class': 'donation-form-input',
                'placeholder': 'Name on bank account'
            }),
            'sender_bank': forms.TextInput(attrs={
                'class': 'donation-form-input',
                'placeholder': 'Your bank name'
            }),
            'proof_of_payment': forms.FileInput(attrs={
                'class': 'donation-form-input',
                'accept': '.pdf,.jpg,.jpeg,.png'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'donation-form-input',
                'rows': 3,
                'placeholder': 'Additional notes (optional)'
            }),
        }


class USSDForm(forms.ModelForm):
    """USSD payment form"""
    class Meta:
        model = USSDPayment
        fields = ['bank_code', 'phone_number']
        widgets = {
            'bank_code': forms.Select(attrs={'class': 'donation-form-input'}),
            'phone_number': forms.TextInput(attrs={
                'class': 'donation-form-input',
                'placeholder': '+234 803 123 4567'
            }),
        }
    
    def clean_phone_number(self):
        phone = self.cleaned_data['phone_number']
        # Remove spaces and format
        phone = re.sub(r'\s+', '', phone)
        
        # Convert to international format
        if phone.startswith('0'):
            phone = '+234' + phone[1:]
        elif phone.startswith('234'):
            phone = '+' + phone
        elif not phone.startswith('+234'):
            phone = '+234' + phone
        
        # Validate format
        if not re.match(r'^\+234[0-9]{10}$', phone):
            raise forms.ValidationError('Enter a valid Nigerian phone number')
        
        return phone
