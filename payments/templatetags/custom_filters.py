from django import template
from decimal import Decimal

register = template.Library()

@register.filter
def multiply(value, arg):
    """Multiplies the value by the argument"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return value

@register.filter(name='currency')
def currency(value):
    """
    Formats a number as currency with ₦ symbol (Nigerian Naira)
    
    Example:
    {{ product.price|currency }}
    """
    try:
        value = float(value)
        return f"₦{value:,.2f}"
    except (ValueError, TypeError):
        return value
