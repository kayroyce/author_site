from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get an item from a dictionary by key"""
    if dictionary is None:
        return None
    return dictionary.get(key)

@register.filter
def format_duration(seconds):
    """Format seconds as MM:SS"""
    if not seconds:
        return "00:00"
    
    minutes = seconds // 60
    seconds = seconds % 60
    return f"{minutes:02d}:{seconds:02d}"

@register.filter
def has_audio(devotional):
    """Check if a devotional has audio"""
    return bool(devotional.audio_file)
