from django.db import models
from django.urls import reverse
from ckeditor.fields import RichTextField
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    
    class Meta:
        verbose_name_plural = 'Categories'
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('category_detail', args=[self.slug])

class MorningDose(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    bible_passage = models.CharField(max_length=200)
    daily_verse = models.TextField()
    body = RichTextField()
    prayer_point = RichTextField()
    author_image = models.ImageField(upload_to='morning_dose/', blank=True, null=True)
    featured_image = models.ImageField(upload_to='morning_dose/', blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    published = models.BooleanField(default=True)
    audio_file = models.FileField(upload_to='morning_dose_audio/', blank=True, null=True)
    audio_duration = models.CharField(max_length=10, blank=True, null=True, help_text="Format: MM:SS")
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Morning Dose'
        verbose_name_plural = 'Morning Doses'
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        '''return reverse('morning_dose_detail', args=[
            self.created_at.year,
            self.created_at.month,
            self.created_at.day
        ])'''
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


class Testimonials(models.Model):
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
    image = models.ImageField(upload_to='testimonials/', blank=True, null=True)
    position = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    active = models.BooleanField(default=True)
    
    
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
