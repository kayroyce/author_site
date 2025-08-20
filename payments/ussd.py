import random
import string
import hashlib
from datetime import datetime

def generate_ussd_reference():
    """Generate a unique reference for USSD transactions"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"USSD-{timestamp}-{random_str}"

def get_ussd_providers():
    """Get available USSD providers and their codes"""
    return {
        'GTB': '737',
        'FIRST_BANK': '894',
        'UBA': '919',
        'ZENITH': '966',
        'ACCESS': '901',
        'ECOBANK': '326',
        'WEMA': '945',
        'STERLING': '822',
    }

def get_ussd_template(bank_code, account_number, amount, reference):
    """Get USSD code template for different banks"""
    templates = {
        '737': f"*737*2*{amount}*{account_number}#{reference}",  # GTB
        '894': f"*894*{amount}*{account_number}#{reference}",    # First Bank
        '919': f"*919*4*{amount}*{account_number}#{reference}",  # UBA
        '966': f"*966*{amount}*{account_number}#{reference}",    # Zenith
        '901': f"*901*{amount}*{account_number}#{reference}",    # Access
        '326': f"*326*{amount}*{account_number}#{reference}",    # Ecobank
        '945': f"*945*{amount}*{account_number}#{reference}",    # Wema
        '822': f"*822*{amount}*{account_number}#{reference}",    # Sterling
    }
    
    return templates.get(bank_code, "USSD code not available for this bank")

def format_ussd_instructions(bank_name, ussd_code):
    """Format USSD instructions for display"""
    instructions = {
        'GTB': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your GTB PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'FIRST_BANK': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your First Bank PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'UBA': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your UBA PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'ZENITH': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your Zenith Bank PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'ACCESS': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your Access Bank PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'ECOBANK': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your Ecobank PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'WEMA': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your Wema Bank PIN when prompted",
            "You'll receive a confirmation message"
        ],
        'STERLING': [
            f"Dial {ussd_code} on your mobile phone",
            "Enter your Sterling Bank PIN when prompted",
            "You'll receive a confirmation message"
        ],
    }
    
    return instructions.get(bank_name, [
        f"Dial {ussd_code} on your mobile phone",
        "Follow the prompts to complete your payment",
        "You'll receive a confirmation message"
    ])
