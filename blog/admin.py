from django.contrib import admin
from .models import Category, MorningDose, BlogPost, Testimony, PrayerRequest, ContactMessage, FAQ
from .models import OutreachProgram, OutreachEvent, OutreachMedia, OutreachGallery
from .models import CharityDonation, CharityCreditCardPayment, CharityPaystackPayment, CharityBankTransferPayment, CharityUSSDPayment, CharityDonationReceipt

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)

@admin.register(MorningDose)
class MorningDoseAdmin(admin.ModelAdmin):
    list_display = ('title', 'bible_passage', 'created_at', 'published')
    list_filter = ('published', 'created_at')
    search_fields = ('title', 'bible_passage', 'daily_verse', 'body')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('title', 'slug', 'daily_verse', 'bible_passage', 'body', 'published', 'featured_image', 'author_image', 'prayer_point')
        }),
        ('Audio', {
            'fields': ('audio_file', 'audio_duration'),
            'classes': ('collapse',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def has_audio(self, obj):
        return bool(obj.audio_file)
    has_audio.boolean = True
    has_audio.short_description = "Audio"

#admin.site.register(MorningDose, MorningDoseAdmin)


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'created_at', 'published')
    list_filter = ('published', 'category', 'created_at')
    search_fields = ('title', 'excerpt', 'content')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'


@admin.register(Testimony)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'status', 'created_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('name', 'position', 'content')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('status',)
    actions = ['approve_testimonies', 'reject_testimonies']
    
    def approve_testimonies(self, request, queryset):
        queryset.update(status='approved')
    approve_testimonies.short_description = "Approve selected testimonies"
    
    def reject_testimonies(self, request, queryset):
        queryset.update(status='rejected')
    reject_testimonies.short_description = "Reject selected testimonies"

@admin.register(PrayerRequest)
class PrayerRequestAdmin(admin.ModelAdmin):
    list_display = ('name', 'status', 'is_private', 'created_at')
    list_filter = ('status', 'is_private', 'created_at')
    search_fields = ('name', 'email', 'request_text')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('status',)
    actions = ['mark_as_in_progress', 'mark_as_answered', 'mark_as_archived']
    
    def mark_as_in_progress(self, request, queryset):
        queryset.update(status='in_progress')
    mark_as_in_progress.short_description = "Mark selected requests as in progress"
    
    def mark_as_answered(self, request, queryset):
        queryset.update(status='answered')
    mark_as_answered.short_description = "Mark selected requests as answered"
    
    def mark_as_archived(self, request, queryset):
        queryset.update(status='archived')
    mark_as_archived.short_description = "Archive selected requests"

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('status',)
    actions = ['mark_as_in_progress', 'mark_as_responded', 'mark_as_closed']
    
    def mark_as_in_progress(self, request, queryset):
        queryset.update(status='in_progress')
    mark_as_in_progress.short_description = "Mark selected messages as in progress"
    
    def mark_as_responded(self, request, queryset):
        queryset.update(status='responded')
    mark_as_responded.short_description = "Mark selected messages as responded"
    
    def mark_as_closed(self, request, queryset):
        queryset.update(status='closed')
    mark_as_closed.short_description = "Close selected messages"

@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'category', 'is_popular', 'order')
    list_filter = ('category', 'is_popular')
    search_fields = ('question', 'answer')
    list_editable = ('category', 'is_popular', 'order')

# Outreach Program Admin
class OutreachEventInline(admin.TabularInline):
    model = OutreachEvent
    extra = 1
    fields = ('name', 'event_date', 'location', 'status')

@admin.register(OutreachProgram)
class OutreachProgramAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'order', 'media_count', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    inlines = [OutreachEventInline]
    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'subtitle', 'description', 'is_active', 'order')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

# Outreach Event Admin
@admin.register(OutreachEvent)
class OutreachEventAdmin(admin.ModelAdmin):
    list_display = ('name', 'program', 'event_date', 'location', 'status')
    list_filter = ('status', 'event_date', 'program')
    search_fields = ('name', 'description', 'location')
    date_hierarchy = 'event_date'
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {
            'fields': ('program', 'name', 'description', 'event_date', 'start_time', 'end_time', 'location', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

# Outreach Media Admin
class OutreachMediaAdmin(admin.ModelAdmin):
    list_display = ('title', 'program', 'media_type', 'capture_date', 'is_featured', 'is_public')
    list_filter = ('media_type', 'is_featured', 'is_public', 'program', 'capture_date')
    search_fields = ('title', 'description', 'location')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'capture_date'
    fieldsets = (
        (None, {
            'fields': ('program', 'event', 'title', 'description', 'media_type')
        }),
        ('Media Files', {
            'fields': ('image', 'video_url', 'video_embed_code', 'thumbnail'),
        }),
        ('Details', {
            'fields': ('capture_date', 'location', 'is_featured', 'is_public'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "event":
            if request.GET.get('program'):
                kwargs["queryset"] = OutreachEvent.objects.filter(
                    program_id=request.GET.get('program')
                )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

admin.site.register(OutreachMedia, OutreachMediaAdmin)

# Outreach Gallery Admin
class OutreachGalleryAdmin(admin.ModelAdmin):
    list_display = ('name', 'media_count', 'is_featured', 'is_public', 'created_at')
    list_filter = ('is_featured', 'is_public', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('media_items',)
    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'description', 'cover_image', 'is_featured', 'is_public')
        }),
        ('Media Items', {
            'fields': ('media_items',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "cover_image":
            kwargs["queryset"] = OutreachMedia.objects.filter(media_type='image')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

admin.site.register(OutreachGallery, OutreachGalleryAdmin)

# Charity Donation Admin
class CharityCreditCardPaymentInline(admin.StackedInline):
    model = CharityCreditCardPayment
    extra = 0
    readonly_fields = ['created_at']

class CharityPaystackPaymentInline(admin.StackedInline):
    model = CharityPaystackPayment
    extra = 0
    readonly_fields = ['created_at', 'verified_at']

class CharityBankTransferPaymentInline(admin.StackedInline):
    model = CharityBankTransferPayment
    extra = 0
    readonly_fields = ['created_at', 'verified_at']

class CharityUSSDPaymentInline(admin.StackedInline):
    model = CharityUSSDPayment
    extra = 0
    readonly_fields = ['created_at', 'confirmation_time']

class CharityDonationReceiptInline(admin.StackedInline):
    model = CharityDonationReceipt
    extra = 0
    readonly_fields = ['issued_date', 'email_sent_at']

@admin.register(CharityDonation)
class CharityDonationAdmin(admin.ModelAdmin):
    list_display = ['reference', 'get_full_name', 'email', 'amount', 'currency', 'payment_method', 'status', 'created_at']
    list_filter = ['status', 'payment_method', 'currency', 'frequency', 'created_at']
    search_fields = ['reference', 'first_name', 'last_name', 'email', 'transaction_id']
    readonly_fields = ['id', 'reference', 'created_at', 'updated_at', 'completed_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Donation Information', {
            'fields': ('id', 'reference', 'donor', 'amount', 'currency', 'frequency', 'payment_method')
        }),
        ('Donor Information', {
            'fields': ('first_name', 'last_name', 'email', 'is_anonymous')
        }),
        ('Status & Tracking', {
            'fields': ('status', 'transaction_id', 'notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',),
        }),
    )
    
    inlines = [
        CharityCreditCardPaymentInline, 
        CharityPaystackPaymentInline, 
        CharityBankTransferPaymentInline, 
        CharityUSSDPaymentInline, 
        CharityDonationReceiptInline
    ]
    
    actions = ['mark_as_completed', 'mark_as_failed']
    
    def mark_as_completed(self, request, queryset):
        queryset.update(status='completed')
    mark_as_completed.short_description = "Mark selected donations as completed"
    
    def mark_as_failed(self, request, queryset):
        queryset.update(status='failed')
    mark_as_failed.short_description = "Mark selected donations as failed"

# Charity Payment Method Admins
@admin.register(CharityCreditCardPayment)
class CharityCreditCardPaymentAdmin(admin.ModelAdmin):
    list_display = ['donation', 'card_type', 'card_number_last4', 'cvv_verified', 'created_at']
    list_filter = ['card_type', 'cvv_verified', 'address_verified', 'created_at']
    search_fields = ['donation__reference', 'card_number_last4', 'gateway_reference']
    readonly_fields = ['created_at']

@admin.register(CharityPaystackPayment)
class CharityPaystackPaymentAdmin(admin.ModelAdmin):
    list_display = ['donation', 'paystack_reference', 'verified', 'created_at']
    list_filter = ['verified', 'created_at']
    search_fields = ['donation__reference', 'paystack_reference', 'customer_code']
    readonly_fields = ['created_at', 'verified_at']

@admin.register(CharityBankTransferPayment)
class CharityBankTransferPaymentAdmin(admin.ModelAdmin):
    list_display = ['donation', 'bank_name', 'transfer_reference', 'verified', 'created_at']
    list_filter = ['verified', 'bank_name', 'created_at']
    search_fields = ['donation__reference', 'transfer_reference', 'sender_name']
    readonly_fields = ['created_at', 'verified_at']

@admin.register(CharityUSSDPayment)
class CharityUSSDPaymentAdmin(admin.ModelAdmin):
    list_display = ['donation', 'bank_code', 'phone_number', 'code_generated', 'payment_confirmed', 'created_at']
    list_filter = ['bank_code', 'code_generated', 'payment_confirmed', 'created_at']
    search_fields = ['donation__reference', 'phone_number', 'ussd_reference']
    readonly_fields = ['created_at', 'confirmation_time']

@admin.register(CharityDonationReceipt)
class CharityDonationReceiptAdmin(admin.ModelAdmin):
    list_display = ['receipt_number', 'donation', 'tax_deductible_amount', 'pdf_generated', 'email_sent', 'issued_date']
    list_filter = ['pdf_generated', 'email_sent', 'issued_date']
    search_fields = ['receipt_number', 'donation__reference']
    readonly_fields = ['issued_date', 'email_sent_at']