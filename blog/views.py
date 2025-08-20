from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.decorators import login_required
import calendar
from calendar import month_name
from collections import defaultdict
from itertools import groupby
from django.core.paginator import Paginator
from django.views.generic import ListView, DetailView
from django.db.models import Q
from .models import MorningDose, Testimony, PrayerRequest, FAQ, BlogPost, Category, ContactMessage
from .models import OutreachProgram, OutreachEvent, OutreachMedia, OutreachGallery
from books.models import Book

def home(request):
    # Get today's morning dose
    today = timezone.now().date()
    try:
        today_dose = MorningDose.objects.filter(
            published=True  # Changed from is_published to published
        ).latest('created_at')
    except MorningDose.DoesNotExist:
        today_dose = None
    
    # Get recent morning doses (excluding today)
    recent_doses = MorningDose.objects.filter(
        published=True  # Changed from is_published to published
    ).order_by('-created_at')[:3]
    
    # Get recent blog posts
    try:
        recent_posts = BlogPost.objects.filter(status='published').order_by('-created_at')[:3]
    except:
        recent_posts = None
    
    # Get featured book
    try:
        featured_book = Book.objects.filter(is_featured=True).first()
    except:
        featured_book = None
    
    # Get popular books
    try:
        popular_books = Book.objects.filter(is_popular=True).order_by('-created_at')[:4]
    except:
        popular_books = None
    
    # Get approved testimonials
    testimonials = Testimony.objects.filter(status='approved', permission_to_share=True).order_by('-created_at')[:3]
    
    context = {
        'today_dose': today_dose,
        'recent_doses': recent_doses,
        'recent_posts': recent_posts,
        'featured_book': featured_book,
        'popular_books': popular_books,
        'testimonials': testimonials,
    }
    
    return render(request, 'blog/home.html', context)

def morning_dose_detail(request, dose_id):
    # Updated to use dose_id parameter
    morning_dose = get_object_or_404(
        MorningDose, 
        id=dose_id,
        published=True
    )
    
    # Get previous and next devotionals
    previous_devotional = MorningDose.objects.filter(
        created_at__lt=morning_dose.created_at,
        published=True
    ).order_by('-created_at').first()
    
    next_devotional = MorningDose.objects.filter(
        created_at__gt=morning_dose.created_at,
        published=True
    ).order_by('created_at').first()
    
    context = {
        'devotional': morning_dose,
        'previous': previous_devotional,
        'next': next_devotional,
    }
    return render(request, 'blog/morning_dose_detail.html', context)

'''def morning_dose_today(request):
    today = timezone.now().date()
    try:
        latest = MorningDose.objects.filter(
            published=True  # Changed from is_published to published
        ).latest('created_at')
        return redirect('morning_dose_detail', slug=latest.slug)
    except MorningDose.DoesNotExist:
        return render(request, 'blog/no_devotional.html')'''

def morning_dose_today(request):
    today = timezone.now().date()
    try:
        latest = MorningDose.objects.filter(
            published=True
        ).latest('created_at')
        # Use ID instead of slug for the redirect
        return redirect('morning_dose_detail', dose_id=latest.id)
    except MorningDose.DoesNotExist:
        return render(request, 'blog/no_devotional.html')

@login_required
def morning_dose_list(request):
    # Get all published morning doses
    devotionals = MorningDose.objects.filter(published=True).order_by('-created_at')
    
    # Filter by audio if requested
    audio_filter = request.GET.get('audio')
    if audio_filter == 'yes':
        doses = doses.exclude(audio_file='')
    elif audio_filter == 'no':
        doses = doses.filter(audio_file='')
    
    # Paginate the results
    paginator = Paginator(devotionals, 6)  
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'devotionals': devotionals,
        'page_obj': page_obj,
        'audio_filter': audio_filter,
    }
    return render(request, 'blog/morning_dose_list.html', context)

@login_required
def morning_dose_archive(request):
    # Get filters from query params
    selected_year = request.GET.get('year')
    selected_month = request.GET.get('month')
    
    # Get all published devotionals
    devotionals = MorningDose.objects.filter(published=True).order_by('-created_at')
    
    # Get all years that have devotionals
    years = sorted(set(devotional.created_at.year for devotional in devotionals), reverse=True)
    
    # Initialize month counts (for sidebar)
    month_counts = {}
    for year in years:
        year_devotionals = [d for d in devotionals if d.created_at.year == year]
        month_counts[year] = len(year_devotionals)
    
    # Apply filters if provided
    if selected_year:
        devotionals = [d for d in devotionals if d.created_at.year == int(selected_year)]
        
        # If a month is selected, filter by month as well
        if selected_month:
            devotionals = [d for d in devotionals if d.created_at.month == int(selected_month)]
            
        # For the selected year, count devotionals by month
        month_data = {}
        for month_num in range(1, 13):
            month_devotionals = [d for d in devotionals if d.created_at.month == month_num]
            month_data[month_num] = len(month_devotionals)
    else:
        month_data = None
    
    # Group devotionals by month for display
    archive = {}
    if devotionals:
        # Group by month-year
        for devotional in devotionals:
            month_year = devotional.created_at.strftime('%B %Y')
            if month_year not in archive:
                archive[month_year] = []
            archive[month_year].append(devotional)
            
            # Add has_audio attribute
            devotional.has_audio = bool(devotional.audio_file)
    
    # Generate list of months for the sidebar
    months = [(month_name[i], i) for i in range(1, 13)]
    
    context = {
        'archive': archive,
        'years': years,
        'months': months,
        'selected_year': selected_year,
        'selected_month': selected_month,
        'month_counts': month_counts,
        'month_data': month_data,
    }
    
    return render(request, 'blog/morning_dose_archive.html', context)

# Keep the rest of your views as they were
def prayer_requests(request):
    """View for prayer requests page"""
    if request.method == 'POST':
        # Process the prayer request form
        name = request.POST.get('name')
        email = request.POST.get('email')
        prayer_request = request.POST.get('prayer_request')
        is_private = request.POST.get('private', False) == 'on'
        
        # Save to database
        PrayerRequest.objects.create(
            name=name,
            email=email,
            request_text=prayer_request,
            is_private=is_private
        )
        
        messages.success(request, "Your prayer request has been submitted. We will be praying for you.")
        return redirect('prayer_requests')
    
    return render(request, 'blog/prayer_requests.html')

def testimonials(request):
    """View for testimonials page"""
    if request.method == 'POST':
        # Process the testimonial form
        name = request.POST.get('name')
        email = request.POST.get('email')
        testimonial_text = request.POST.get('testimonial')
        category = request.POST.get('category', 'general')
        permission = request.POST.get('permission', False) == 'on'
        
        # Save to database
        Testimony.objects.create(
            name=name,
            email=email,
            content=testimonial_text,
            category=category,
            permission_to_share=permission
        )
        
        messages.success(request, "Thank you for sharing your testimony. It has been submitted for review.")
        return redirect('testimonials')
    
    # Get approved testimonials from the database
    testimonials = Testimony.objects.filter(status='approved', permission_to_share=True).order_by('-created_at')
    
    return render(request, 'blog/testimonials.html', {'testimonials': testimonials})

def faq(request):
    """View for FAQ page"""
    # Get FAQs from the database
    faqs = FAQ.objects.all().order_by('category', 'order')
    popular_faqs = FAQ.objects.filter(is_popular=True)
    
    # Group FAQs by category
    categories = {}
    for faq_item in faqs:
        category = faq_item.get_category_display()
        if category not in categories:
            categories[category] = []
        categories[category].append(faq_item)
    
    context = {
        'faqs': faqs,
        'popular_faqs': popular_faqs,
        'categories': categories
    }
    
    return render(request, 'blog/faq.html', context)

def contact(request):
    """View for contact page"""
    if request.method == 'POST':
        # Process the contact form
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Save to database
        ContactMessage.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message
        )
        
        messages.success(request, "Your message has been sent. We will get back to you soon.")
        return redirect('contact')
    
    return render(request, 'blog/contact.html')

def donation(request):
    """View for the donation page"""
    context = {}
    return render(request, 'payments/donation.html', context)


class BlogPostListView(ListView):
    model = BlogPost
    template_name = 'blog/blog_post_list.html'
    context_object_name = 'posts'
    paginate_by = 10
    
    def get_queryset(self):
        return BlogPost.objects.filter(published=True)

class BlogPostDetailView(DetailView):
    model = BlogPost
    template_name = 'blog/blog_post_detail.html'
    context_object_name = 'post'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['related_posts'] = BlogPost.objects.filter(
            category=self.object.category, 
            published=True
        ).exclude(id=self.object.id)[:3]
        return context

class CategoryDetailView(DetailView):
    model = Category
    template_name = 'blog/category_detail.html'
    context_object_name = 'category'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['posts'] = BlogPost.objects.filter(
            category=self.object,
            published=True
        )
        return context

def about_view(request):
    testimonials = Testimony.objects.filter(permission_to_share=True)
    return render(request, 'blog/about.html', {'testimonials': testimonials})

def contact_view(request):
    return render(request, 'blog/contact.html')


# Add this to your existing blog/views.py file

def search_view(request):
    query = request.GET.get('q', '')
    
    if query:
        # Search in morning doses
        morning_doses = MorningDose.objects.filter(
            Q(title__icontains=query) | 
            Q(body__icontains=query) | 
            Q(daily_verse__icontains=query) |
            Q(bible_passage__icontains=query)
        ).distinct()
        
        # Search in blog posts
        blog_posts = BlogPost.objects.filter(
            Q(title__icontains=query) | 
            Q(content__icontains=query)
        ).distinct()
        
        # Search in books
        books = Book.objects.filter(
            Q(title__icontains=query) | 
            Q(description__icontains=query) |
            Q(author__icontains=query)
        ).distinct()
    else:
        morning_doses = MorningDose.objects.none()
        blog_posts = BlogPost.objects.none()
        books = Book.objects.none()
    
    context = {
        'query': query,
        'morning_doses': morning_doses,
        'blog_posts': blog_posts,
        'books': books,
        'total_results': len(morning_doses) + len(blog_posts) + len(books)
    }
    
    return render(request, 'blog/search_results.html', context)

def newsletter_view(request):
    return render(request, 'blog/newsletter_signup.html')

def prayer_requests(request):
    """View for prayer requests page"""
    if request.method == 'POST':
        # Process the prayer request form
        name = request.POST.get('name')
        email = request.POST.get('email')
        prayer_request = request.POST.get('prayer_request')
        is_private = request.POST.get('private', False) == 'on'
        
        # Save to database
        PrayerRequest.objects.create(
            name=name,
            email=email,
            request_text=prayer_request,
            is_private=is_private
        )
        
        messages.success(request, "Your prayer request has been submitted. We will be praying for you.")
        return redirect('prayer_requests')
    
    return render(request, 'blog/prayer_requests.html')

def testimonials(request):
    """View for testimonials page"""
    if request.method == 'POST':
        # Process the testimonial form
        name = request.POST.get('name')
        email = request.POST.get('email')
        image = request.POST.get('image')
        position = request.POST.get('position')
        testimonial_text = request.POST.get('testimonial')
        category = request.POST.get('category', 'general')
        permission = request.POST.get('permission', False) == 'on'
        
        # Save to database
        Testimony.objects.create(
            name=name,
            email=email,
            image=image,
            position=position,
            content=testimonial_text,
            category=category,
            permission_to_share=permission
        )
        
        messages.success(request, "Thank you for sharing your testimony. It has been submitted for review.")
        return redirect('testimonials')
    
    # Get approved testimonials from the database
    testimonies = Testimony.objects.filter(status='approved', permission_to_share=True)
    
    return render(request, 'blog/testimonials.html', {'testimonials': testimonials})

def faq(request):
    """View for FAQ page"""
    # Get FAQs from the database
    faqs = FAQ.objects.all().order_by('category', 'order')
    popular_faqs = FAQ.objects.filter(is_popular=True)
    
    # Group FAQs by category
    categories = {}
    for faq_item in faqs:
        category = faq_item.get_category_display()
        if category not in categories:
            categories[category] = []
        categories[category].append(faq_item)
    
    context = {
        'faqs': faqs,
        'popular_faqs': popular_faqs,
        'categories': categories
    }
    
    return render(request, 'blog/faq.html', context)

def contact(request):
    """View for contact page"""
    if request.method == 'POST':
        # Process the contact form
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Save to database
        ContactMessage.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message
        )
        
        messages.success(request, "Your message has been sent. We will get back to you soon.")
        return redirect('contact')
    
    return render(request, 'blog/contact.html')

def outreach(request):
    """View for outreach programs page"""
    # Get all active outreach programs
    programs = OutreachProgram.objects.filter(is_active=True).order_by('order', 'name')
    
    # Get featured galleries
    featured_galleries = OutreachGallery.objects.filter(is_featured=True, is_public=True)[:3]
    
    # Get upcoming events
    upcoming_events = OutreachEvent.objects.filter(
        event_date__gte=timezone.now().date(),
        status='scheduled'
    ).order_by('event_date')[:5]
    
    # Get featured media
    featured_media = OutreachMedia.objects.filter(is_featured=True, is_public=True).order_by('-capture_date')[:8]
    
    context = {
        'programs': programs,
        'featured_galleries': featured_galleries,
        'upcoming_events': upcoming_events,
        'featured_media': featured_media,
    }
    return render(request, 'blog/outreach.html', context)

def outreach_detail(request, slug):
    """View for outreach program detail page"""
    # Get the outreach program
    program = get_object_or_404(OutreachProgram, slug=slug, is_active=True)
    
    # Get upcoming events for this program
    upcoming_events = program.outreachevent_set.filter(
        event_date__gte=timezone.now().date(),
        status='scheduled'
    ).order_by('event_date')
    
    # Get past events for this program
    past_events = program.outreachevent_set.filter(
        Q(event_date__lt=timezone.now().date()) | Q(status='completed')
    ).order_by('-event_date')[:5]
    
    # Get media for this program
    media = program.outreachmedia_set.filter(is_public=True).order_by('-capture_date')
    
    context = {
        'program': program,
        'upcoming_events': upcoming_events,
        'past_events': past_events,
        'media': media,
    }
    return render(request, 'blog/outreach_detail.html', context)

def outreach_gallery(request, slug=None):
    """View for outreach galleries"""
    if slug:
        # Show specific gallery
        gallery = get_object_or_404(OutreachGallery, slug=slug, is_public=True)
        media_items = gallery.media_items.filter(is_public=True).order_by('-capture_date')
        
        context = {
            'gallery': gallery,
            'media_items': media_items,
        }
        return render(request, 'blog/outreach_gallery_detail.html', context)
    else:
        # Show all galleries
        galleries = OutreachGallery.objects.filter(is_public=True).order_by('-is_featured', '-created_at')
        
        context = {
            'galleries': galleries,
        }
        return render(request, 'blog/outreach_galleries.html', context)

def outreach_media(request):
    """View for all outreach media"""
    # Get filter parameters
    program_slug = request.GET.get('program')
    media_type = request.GET.get('type')
    
    # Base queryset
    media_items = OutreachMedia.objects.filter(is_public=True)
    
    # Apply filters
    if program_slug:
        media_items = media_items.filter(program__slug=program_slug)
    
    if media_type in ['image', 'video']:
        media_items = media_items.filter(media_type=media_type)
    
    # Order by date
    media_items = media_items.order_by('-capture_date')
    
    # Get all programs for filter dropdown
    programs = OutreachProgram.objects.filter(is_active=True)
    
    context = {
        'media_items': media_items,
        'programs': programs,
        'selected_program': program_slug,
        'selected_type': media_type,
    }
    return render(request, 'blog/outreach_media.html', context)