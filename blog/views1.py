from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.views.generic import ListView, DetailView
from .models import MorningDose, BlogPost, Testimonials, PrayerRequest, ContactMessage, FAQ, Category
from books.models import Book
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.db.models import Q
from .models import MorningDose, Testimony, PrayerRequest, FAQ
from .forms import PrayerRequestForm, TestimonyForm, ContactForm
from books.models import Book
import calendar
from collections import defaultdict


def home(request):
    # Get today's morning dose
    today = timezone.now().date()
    try:
        today_dose = MorningDose.objects.filter(created_at__date=today).first()
    except:
        today_dose = None
    
    # Get recent morning doses
    try:
        recent_doses = MorningDose.objects.order_by('-created_at')[:3]
    except:
        recent_doses = None
    
    # Get recent blog posts
    try:
        recent_posts = BlogPost.objects.filter(published=True).order_by('-created_at')[:3]
    except:
        recent_posts = None
    
    # Get featured book
    try:
        featured_book = Book.objects.filter(featured=True).first()
        if not featured_book:
            featured_book = Book.objects.first()
    except:
        featured_book = None
    
    # Get popular books
    try:
        popular_books = Book.objects.filter(available=True).order_by('-sales')[:4]
    except:
        popular_books = None
   
   # Get approved testimonials
    try:
        testimonials = Testimonies.objects.filter(status='approved', permission_to_share=True).order_by('-created_at')[:3]
    except:
        testimonials = None

    context = {
        'today_dose': today_dose,
        'recent_doses': recent_doses,
        'recent_posts': recent_posts,
        'featured_book': featured_book,
        'popular_books': popular_books,
        'testimonials': testimonials,
    }
    
    return render(request, 'blog/home.html', context)


'''class HomeView(ListView):
    model = MorningDose
    template_name = 'blog/home.html'
    context_object_name = 'morning_doses'
    paginate_by = 5
    
    def get_queryset(self):
        return MorningDose.objects.filter(published=True)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['latest_posts'] = BlogPost.objects.filter(published=True)[:3]
        context['testimonials'] = Testimonial.objects.filter(active=True)[:3]
        return context '''

class MorningDoseDetailView(DetailView):
    model = MorningDose
    template_name = 'blog/morning_dose_detail.html'
    context_object_name = 'morning_dose'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recent_doses'] = MorningDose.objects.filter(published=True).exclude(id=self.object.id)[:3]
        return context


class MorningDoseListView(ListView):
    model = MorningDose
    template_name = 'blog/morning_dose_list.html'
    context_object_name = 'morning_doses'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = MorningDose.objects.all().order_by('-created_at')
        
        # Filter by month if provided
        month = self.request.GET.get('month')
        if month:
            queryset = queryset.filter(created_at__month=month)
            
        # Filter by year if provided
        year = self.request.GET.get('year')
        if year:
            queryset = queryset.filter(created_at__year=year)
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['today'] = timezone.now().strftime('%Y-%m-%d')
        context['selected_month'] = self.request.GET.get('month', '')
        context['selected_year'] = self.request.GET.get('year', '')
        
        # Get all years that have devotionals
        years = MorningDose.objects.dates('created_at', 'year')
        context['years'] = [date.year for date in years]
        
        return context


def morning_dose_today(request):
    today = timezone.now().date()
    try:
        # Try to get the devotional published today
        morning_dose = MorningDose.objects.filter(
            published=True, 
            created_at__year=today.year,
            created_at__month=today.month,
            created_at__day=today.day
        ).first()
        
        # If no devotional for today, get the most recent one
        if not morning_dose:
            morning_dose = MorningDose.objects.filter(published=True).order_by('-created_at').first()
        
        # Use the existing detail view's context and template
        return morning_dose_detail(request, morning_dose.slug) if morning_dose else render(request, 'blog/no_devotional.html')
    except:
        # Fallback if there are no devotionals at all
        return render(request, 'blog/no_devotional.html', {'message': "Today's devotional is not available yet. Please check back later."})

# Add the archive view function
def morning_dose_archive(request):
    # Get devotionals grouped by year and month
    years = MorningDose.objects.filter(published=True).dates('created_at', 'year', order='DESC')
    archive_data = {}
    
    for year in years:
        months = MorningDose.objects.filter(
            published=True, 
            created_at__year=year.year
        ).dates('created_at', 'month', order='DESC')
        
        archive_data[year.year] = {}
        for month in months:
            devotionals = MorningDose.objects.filter(
                published=True,
                created_at__year=month.year,
                created_at__month=month.month
            ).order_by('-created_at')
            
            archive_data[year.year][month.month] = {
                'name': month.strftime('%B'),
                'devotionals': devotionals
            }
    
    context = {
        'archive_data': archive_data,
    }
    return render(request, 'blog/morning_dose_archive.html', context)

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
    testimonials = Testimonials.objects.filter(active=True)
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

'''
def prayer_requests(request):
    """View for prayer requests page"""
    if request.method == 'POST':
        # Process the prayer request form
        name = request.POST.get('name')
        email = request.POST.get('email')
        prayer_request = request.POST.get('prayer_request')
        
        # Here you would typically save to database or send email
        # For now, just show a success message
        messages.success(request, "Your prayer request has been submitted. We will be praying for you.")
        return redirect('prayer_requests')
    
    return render(request, 'blog/prayer_requests.html')

def testimonials(request):
    """View for testimonials page"""
    if request.method == 'POST':
        # Process the testimonial form
        name = request.POST.get('name')
        email = request.POST.get('email')
        testimonial = request.POST.get('testimonial')
        
        # Here you would typically save to database or send for approval
        messages.success(request, "Thank you for sharing your testimony. It has been submitted for review.")
        return redirect('testimonials')
    
    # In a real application, you would fetch testimonials from the database
    testimonials = [
        {
            'name': 'Sarah Johnson',
            'content': 'Pastor Kay\'s morning devotionals have transformed my daily spiritual routine. I now start each day with renewed purpose and clarity.',
            'date': 'April 15, 2025'
        },
        {
            'name': 'Michael Thompson',
            'content': 'The Power of Purpose book changed my life. I finally understand my calling and have found the courage to pursue it.',
            'date': 'March 22, 2025'
        },
        {
            'name': 'Rebecca Adeyemi',
            'content': 'Pastor Olawale\'s teachings are practical, insightful, and deeply rooted in scripture. His ministry has been a blessing to our entire family.',
            'date': 'February 8, 2025'
        }
    ]
    
    return render(request, 'blog/testimonials.html', {'testimonials': testimonials})

def faq(request):
    """View for FAQ page"""
    # In a real application, you would fetch FAQs from the database
    faqs = [
        {
            'question': 'How can I receive the daily Morning Dose devotionals?',
            'answer': 'You can subscribe to our email list to receive the Morning Dose devotionals directly in your inbox every morning. Simply enter your email in the subscription form at the bottom of any page.'
        },
        {
            'question': 'Are Pastor Kolawole\'s books available in digital format?',
            'answer': 'Yes, most of our books are available in both physical and digital formats. You can purchase eBooks directly from our website or through major eBook retailers.'
        },
        {
            'question': 'How can I support the ministry?',
            'answer': 'There are several ways to support the ministry: through prayers, donations, purchasing books, or volunteering. Visit our "Support Ministry" page for more details.'
        },
        {
            'question': 'Does Pastor Kolawole accept speaking engagements?',
            'answer': 'Yes, Pastor Kolawole is available for speaking engagements, conferences, and retreats. Please contact us through the Contact page with details of your event.'
        },
        {
            'question': 'How can I join a small group or Bible study?',
            'answer': 'We have several small groups and Bible studies that meet regularly. Check our Events page for schedules or contact us for more information.'
        }
    ]
    
    return render(request, 'blog/faq.html', {'faqs': faqs}) '''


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
    testimonies = Testimonials.objects.filter(status='approved', permission_to_share=True)
    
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