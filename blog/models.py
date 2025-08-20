from django.db import models
from django.utils import timezone
from django.urls import reverse
from ckeditor.fields import RichTextField
from django.contrib.auth.models import User
import uuid
import json
from django.core.validators import RegexValidator

class Testimony(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    CATEGORY_CHOICES = (
        ('general', 'General'),
        ('healing', 'Healing'),
        ('provision', 'Provision'),
        ('deliverance', 'Deliverance'),
        ('spiritual_growth', 'Spiritual Growth'),
    )
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    permission_to_share = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Testimony'
        verbose_name_plural = 'Testimonies'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Testimony from {self.name} - {self.get_category_display()}"

class PrayerRequest(models.Model):
    STATUS_CHOICES = (
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('answered', 'Answered'),
        ('archived', 'Archived'),
    )
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    request_text = models.TextField()
    is_private = models.BooleanField(default=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='new')
    admin_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Prayer Request'
        verbose_name_plural = 'Prayer Requests'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Prayer request from {self.name} - {self.created_at.strftime('%Y-%m-%d')}"

class ContactMessage(models.Model):
    STATUS_CHOICES = (
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('responded', 'Responded'),
        ('closed', 'Closed'),
    )
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='new')
    admin_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Contact Message'
        verbose_name_plural = 'Contact Messages'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Message from {self.name}: {self.subject}"

class FAQ(models.Model):
    CATEGORY_CHOICES = (
        ('general', 'General'),
        ('devotionals', 'Morning Dose Devotionals'),
        ('books', 'Books & Publications'),
        ('orders', 'Orders & Shipping'),
        ('ministry', 'Ministry & Support'),
        ('account', 'Account & Subscription'),
    )
    
    question = models.CharField(max_length=255)
    answer = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    is_popular = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'
        ordering = ['order', 'category']
    
    def __str__(self):
        return self.question

class MorningDose(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True, null=True)  
    daily_verse = models.TextField()
    bible_passage = models.CharField(max_length=100)
    body = RichTextField()  
    published = models.BooleanField(default=True)  
    featured_image = models.ImageField(upload_to='morning_dose/', blank=True, null=True)
    author_image = models.ImageField(upload_to='authors/', blank=True, null=True)
    prayer_point = RichTextField()
    created_at = models.DateField(default=timezone.now) 
    updated_at = models.DateField(auto_now=True)

    audio_file = models.FileField(upload_to='morning_dose_audio/', null=True, blank=True)
    audio_duration = models.IntegerField(null=True, blank=True, help_text="Duration in seconds")
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Morning Dose"
        verbose_name_plural = "Morning Doses"
    
    def __str__(self):
        return self.title

    '''
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        
        # Set day_of_week based on created_at
        if not self.day_of_week and self.created_at:
            self.day_of_week = self.created_at.strftime('%A')
            
        super().save(*args, **kwargs)
        '''
    
    def get_absolute_url(self):
        '''
        return reverse('morning_dose_detail', args=[
            self.created_at.year,
            self.created_at.month,
            self.created_at.day 
        ])
        '''
        return reverse('morning_dose_detail', args=[self.id])
    
    def has_audio(self):
        return bool(self.audio_file)
    
    def get_audio_duration_display(self):
        """Return formatted audio duration (MM:SS)"""
        if not self.audio_duration:
            return "00:00"
        
        minutes = self.audio_duration // 60
        seconds = self.audio_duration % 60
        return f"{minutes:02d}:{seconds:02d}"

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    
    class Meta:
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('category_detail', args=[self.slug])

class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='posts')
    excerpt = models.TextField(blank=True)
    content = RichTextField()
    featured_image = models.ImageField(upload_to='blog_posts/', blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    published = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('blog_post_detail', args=[self.slug])

class OutreachProgram(models.Model):
    """Model for outreach programs"""
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    subtitle = models.CharField(max_length=200)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'name']
        verbose_name = "Outreach Program"
        verbose_name_plural = "Outreach Programs"
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('outreach_detail', kwargs={'slug': self.slug})
    
    @property
    def upcoming_events(self):
        """Return upcoming events for this program"""
        return self.outreachevent_set.filter(
            event_date__gte=timezone.now().date(),
            status='scheduled'
        ).order_by('event_date')
    
    @property
    def past_events(self):
        """Return past events for this program"""
        return self.outreachevent_set.filter(
            event_date__lt=timezone.now().date()
        ).order_by('-event_date')
    
    @property
    def featured_media(self):
        """Return featured media for this program"""
        return self.outreachmedia_set.filter(is_featured=True).first()
    
    @property
    def media_count(self):
        """Return count of media items for this program"""
        return self.outreachmedia_set.count()

class OutreachEvent(models.Model):
    """Model for outreach events"""
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('ongoing', 'Ongoing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    program = models.ForeignKey(OutreachProgram, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    event_date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-event_date', 'start_time']
        verbose_name = "Outreach Event"
        verbose_name_plural = "Outreach Events"
    
    def __str__(self):
        return f"{self.name} - {self.event_date.strftime('%Y-%m-%d')}"
    
    @property
    def is_upcoming(self):
        """Check if event is upcoming"""
        return self.event_date >= timezone.now().date() and self.status == 'scheduled'
    
    @property
    def is_ongoing(self):
        """Check if event is ongoing"""
        return self.status == 'ongoing'
    
    @property
    def is_past(self):
        """Check if event is in the past"""
        return self.event_date < timezone.now().date() or self.status == 'completed'

class OutreachMedia(models.Model):
    """Model for outreach media (images and videos)"""
    MEDIA_TYPE_CHOICES = (
        ('image', 'Image'),
        ('video', 'Video'),
    )
    
    program = models.ForeignKey(OutreachProgram, on_delete=models.CASCADE)
    event = models.ForeignKey(OutreachEvent, on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    media_type = models.CharField(max_length=10, choices=MEDIA_TYPE_CHOICES)
    image = models.ImageField(upload_to='outreach/images/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True, help_text="YouTube or Vimeo URL")
    video_embed_code = models.TextField(blank=True, null=True, help_text="Embed code for video")
    thumbnail = models.ImageField(upload_to='outreach/thumbnails/', blank=True, null=True)
    capture_date = models.DateField(default=timezone.now)
    location = models.CharField(max_length=200, blank=True)
    is_featured = models.BooleanField(default=False)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-capture_date', '-created_at']
        verbose_name = "Outreach Media"
        verbose_name_plural = "Outreach Media"
    
    def __str__(self):
        return f"{self.get_media_type_display()}: {self.title}"
    
    def save(self, *args, **kwargs):
        # If this is marked as featured, unmark other featured media for this program
        if self.is_featured:
            OutreachMedia.objects.filter(
                program=self.program, 
                is_featured=True
            ).exclude(pk=self.pk).update(is_featured=False)
        super().save(*args, **kwargs)
    
    @property
    def media_url(self):
        """Return the appropriate URL based on media type"""
        if self.media_type == 'image':
            return self.image.url if self.image else None
        else:
            return self.video_url
    
    @property
    def display_thumbnail(self):
        """Return thumbnail URL or image URL if thumbnail doesn't exist"""
        if self.thumbnail:
            return self.thumbnail.url
        elif self.media_type == 'image' and self.image:
            return self.image.url
        return None
    
    @property
    def youtube_id(self):
        """Extract YouTube video ID from URL"""
        if self.video_url and 'youtube.com' in self.video_url:
            import re
            youtube_regex = r'(?:youtube\.com\/(?:[^\/]+\/.+\/|(?:v|e(?:mbed)?)\/|.*[?&]v=)|youtu\.be\/)([^"&?\/\s]{11})'
            match = re.search(youtube_regex, self.video_url)
            if match:
                return match.group(1)
        return None
    
    @property
    def vimeo_id(self):
        """Extract Vimeo video ID from URL"""
        if self.video_url and 'vimeo.com' in self.video_url:
            import re
            vimeo_regex = r'vimeo\.com\/(?:channels\/(?:\w+\/)?|groups\/[^\/]+\/videos\/|album\/\d+\/video\/|)(\d+)(?:$|\/|\?)'
            match = re.search(vimeo_regex, self.video_url)
            if match:
                return match.group(1)
        return None

class OutreachGallery(models.Model):
    """Model for organizing outreach media into galleries"""
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    cover_image = models.ForeignKey(
        OutreachMedia, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='cover_for_galleries'
    )
    media_items = models.ManyToManyField(OutreachMedia, related_name='galleries', blank=True)
    is_featured = models.BooleanField(default=False)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Outreach Gallery"
        verbose_name_plural = "Outreach Galleries"
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        
        # If this is marked as featured, unmark other featured galleries
        if self.is_featured:
            OutreachGallery.objects.filter(
                is_featured=True
            ).exclude(pk=self.pk).update(is_featured=False)
        
        super().save(*args, **kwargs)
    
    def get_absolute_url(self):
        return reverse('outreach_gallery', kwargs={'slug': self.slug})
    
    @property
    def media_count(self):
        """Return count of media items in this gallery"""
        return self.media_items.count()
    
    @property
    def image_count(self):
        """Return count of images in this gallery"""
        return self.media_items.filter(media_type='image').count()
    
    @property
    def video_count(self):
        """Return count of videos in this gallery"""
        return self.media_items.filter(media_type='video').count()

class CharityDonation(models.Model):
    """Model for tracking donations"""
    CURRENCY_CHOICES = [
        ('USD', 'US Dollar'),
        ('NGN', 'Nigerian Naira'),
        ('GBP', 'British Pound'),
        ('EUR', 'Euro'),
    ]
    
    FREQUENCY_CHOICES = [
        ('one-time', 'One-time'),
        ('monthly', 'Monthly'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('card', 'Credit Card'),
        ('paystack', 'Paystack'),
        ('bank', 'Bank Transfer'),
        ('ussd', 'USSD'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    # Basic donation info
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='charity_donations')
    
    # Donor information
    email = models.EmailField()
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    
    # Donation details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default='USD')
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default='one-time')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    
    # Status and tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Additional fields
    notes = models.TextField(blank=True)
    is_anonymous = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Charity Donation"
        verbose_name_plural = "Charity Donations"
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.currency}{self.amount}"
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"DON-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    def mark_completed(self, transaction_id=None):
        self.status = 'completed'
        self.completed_at = timezone.now()
        if transaction_id:
            self.transaction_id = transaction_id
        self.save()


class CharityCreditCardPayment(models.Model):
    """Model for credit card payments"""
    donation = models.OneToOneField(CharityDonation, on_delete=models.CASCADE, related_name='card_payment')
    
    # Card details (encrypted in production)
    card_number_last4 = models.CharField(max_length=4)
    card_type = models.CharField(max_length=20, blank=True)  # Visa, Mastercard, etc.
    expiry_month = models.CharField(max_length=2)
    expiry_year = models.CharField(max_length=4)
    
    # Processing details
    gateway_reference = models.CharField(max_length=100, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    
    # Security
    cvv_verified = models.BooleanField(default=False)
    address_verified = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Charity Credit Card Payment"
        verbose_name_plural = "Charity Credit Card Payments"
    
    def __str__(self):
        return f"Card ending {self.card_number_last4} - {self.donation.reference}"


class CharityPaystackPayment(models.Model):
    """Model for Paystack payments"""
    donation = models.OneToOneField(CharityDonation, on_delete=models.CASCADE, related_name='paystack_payment')
    
    # Paystack details
    paystack_reference = models.CharField(max_length=100, unique=True)
    access_code = models.CharField(max_length=100, blank=True)
    authorization_url = models.URLField(blank=True)
    
    # Response data
    paystack_response = models.JSONField(default=dict, blank=True)
    customer_code = models.CharField(max_length=100, blank=True)
    
    # Status tracking
    verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Charity Paystack Payment"
        verbose_name_plural = "Charity Paystack Payments"
    
    def __str__(self):
        return f"Paystack {self.paystack_reference} - {self.donation.reference}"


class CharityBankTransferPayment(models.Model):
    """Model for bank transfer payments"""
    donation = models.OneToOneField(CharityDonation, on_delete=models.CASCADE, related_name='bank_payment')
    
    # Bank details
    bank_name = models.CharField(max_length=100, default='First Bank Nigeria')
    account_name = models.CharField(max_length=100, default='Olawale Kolawole Ministries')
    account_number = models.CharField(max_length=20, default='3125678901')
    
    # Transfer details
    transfer_reference = models.CharField(max_length=100, blank=True)
    transfer_date = models.DateField(null=True, blank=True)
    sender_name = models.CharField(max_length=100, blank=True)
    sender_bank = models.CharField(max_length=100, blank=True)
    
    # Verification
    verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_charity_transfers')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Additional info
    proof_of_payment = models.FileField(upload_to='payment_proofs/', blank=True, null=True)
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Charity Bank Transfer Payment"
        verbose_name_plural = "Charity Bank Transfer Payments"
    
    def __str__(self):
        return f"Bank Transfer {self.transfer_reference} - {self.donation.reference}"


class CharityUSSDPayment(models.Model):
    """Model for USSD payments"""
    BANK_CHOICES = [
        ('737', 'GTBank (*737#)'),
        ('919', 'UBA (*919#)'),
        ('966', 'Zenith Bank (*966#)'),
        ('901', 'Access Bank (*901#)'),
        ('822', 'Sterling Bank (*822#)'),
        ('894', 'FCMB (*894#)'),
    ]
    
    donation = models.OneToOneField(CharityDonation, on_delete=models.CASCADE, related_name='ussd_payment')
    
    # USSD details
    bank_code = models.CharField(max_length=3, choices=BANK_CHOICES)
    phone_number = models.CharField(max_length=15, validators=[
        RegexValidator(regex=r'^\+?234[0-9]{10}$', message='Enter a valid Nigerian phone number')
    ])
    ussd_code = models.CharField(max_length=50, blank=True)
    
    # Transaction details
    ussd_reference = models.CharField(max_length=100, blank=True)
    session_id = models.CharField(max_length=100, blank=True)
    
    # Status
    code_generated = models.BooleanField(default=False)
    payment_confirmed = models.BooleanField(default=False)
    confirmation_time = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Charity USSD Payment"
        verbose_name_plural = "Charity USSD Payments"
    
    def __str__(self):
        return f"USSD {self.get_bank_code_display()} - {self.donation.reference}"
    
    def generate_ussd_code(self):
        """Generate USSD code for payment"""
        # This would integrate with actual USSD gateway
        # For now, we'll generate a sample code
        account_number = "3125678901"  # Ministry account
        amount = int(self.donation.amount)
        
        if self.bank_code == '737':  # GTBank
            self.ussd_code = f"*737*1*{account_number}*{amount}#"
        elif self.bank_code == '919':  # UBA
            self.ussd_code = f"*919*3*{account_number}*{amount}#"
        elif self.bank_code == '966':  # Zenith
            self.ussd_code = f"*966*1*{account_number}*{amount}#"
        elif self.bank_code == '901':  # Access
            self.ussd_code = f"*901*1*{account_number}*{amount}#"
        else:
            self.ussd_code = f"*{self.bank_code}*1*{account_number}*{amount}#"
        
        self.code_generated = True
        self.save()
        return self.ussd_code


class CharityDonationReceipt(models.Model):
    """Model for donation receipts"""
    donation = models.OneToOneField(CharityDonation, on_delete=models.CASCADE, related_name='receipt')
    receipt_number = models.CharField(max_length=50, unique=True)
    
    # Receipt details
    issued_date = models.DateTimeField(auto_now_add=True)
    tax_deductible_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # PDF generation
    pdf_generated = models.BooleanField(default=False)
    pdf_file = models.FileField(upload_to='receipts/', blank=True, null=True)
    
    # Email tracking
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Charity Donation Receipt"
        verbose_name_plural = "Charity Donation Receipts"
    
    def __str__(self):
        return f"Receipt {self.receipt_number} - {self.donation.reference}"
    
    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = f"RCP-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        if not self.tax_deductible_amount:
            self.tax_deductible_amount = self.donation.amount
        super().save(*args, **kwargs)
