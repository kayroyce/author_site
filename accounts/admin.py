from django.contrib import admin
from .models import Profile

class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'subscribe_newsletter', 'created_at')
    search_fields = ('user__username', 'user__email', 'phone')
    list_filter = ('subscribe_newsletter', 'email_devotionals', 'email_new_books', 'email_promotions')

admin.site.register(Profile, ProfileAdmin)
