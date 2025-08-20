from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView
from django.contrib import messages
from django.views.decorators.http import require_POST
import json
from django.http import JsonResponse
from .models import Book, BookCategory, BookReview
from .forms import BookReviewForm

class BookListView(ListView):
    model = Book
    template_name = 'books/book_list.html'
    context_object_name = 'books'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Book.objects.filter(is_available=True)
        category_slug = self.kwargs.get('category_slug')
        
        if category_slug:
            category = get_object_or_404(BookCategory, slug=category_slug)
            queryset = queryset.filter(category=category)
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = BookCategory.objects.all()
        context['featured_books'] = Book.objects.filter(is_featured=True, is_available=True)[:4]
        
        # Add category to context if we're filtering by category
        category_slug = self.kwargs.get('category_slug')
        if category_slug:
            context['current_category'] = get_object_or_404(BookCategory, slug=category_slug)
            
        return context

class BookDetailView(DetailView):
    model = Book
    template_name = 'books/book_detail.html'
    context_object_name = 'book'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['related_books'] = Book.objects.filter(
            category=self.object.category, 
            is_available=True
        ).exclude(id=self.object.id)[:4]
        context['reviews'] = self.object.reviews.filter(is_approved=True)
        context['review_form'] = BookReviewForm()
        return context
    
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = BookReviewForm(request.POST)
        
        if form.is_valid():
            review = form.save(commit=False)
            review.book = self.object
            
            # If user is authenticated, associate review with user
            if request.user.is_authenticated:
                review.name = request.user.get_full_name() or request.user.username
                review.email = request.user.email
                
            review.save()
            messages.success(request, 'Your review has been submitted and is awaiting approval.')
            return redirect('book_detail', slug=self.object.slug)
        
        context = self.get_context_data(object=self.object)
        context['review_form'] = form
        return self.render_to_response(context)

class BookCategoryListView(ListView):
    model = BookCategory
    template_name = 'books/category_list.html'
    context_object_name = 'categories'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add book count for each category
        for category in context['categories']:
            category.book_count = Book.objects.filter(category=category, is_available=True).count()
        return context

def featured_books_view(request):
    featured_books = Book.objects.filter(is_featured=True, is_available=True)
    return render(request, 'books/featured_books.html', {
        'featured_books': featured_books,
        'categories': BookCategory.objects.all()
    })

# Add to cart views and other functions
def cart_add(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    quantity = int(request.POST.get('quantity', 1))
    
    # Get or create cart in session
    cart = request.session.get('cart', {})
    
    # Update quantity if book already in cart, otherwise add it
    if str(book_id) in cart:
        cart[str(book_id)]['quantity'] += quantity
    else:
        cart[str(book_id)] = {
            'quantity': quantity,
            'price': str(book.price)
        }
    
    # Save updated cart to session
    request.session['cart'] = cart
    
    return redirect('cart')

def cart_remove(request, book_id):
    cart = request.session.get('cart', {})
    
    if str(book_id) in cart:
        del cart[str(book_id)]
        request.session['cart'] = cart
    
    return redirect('cart')

def cart_view(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    
    for book_id, item_data in cart.items():
        book = get_object_or_404(Book, id=book_id)
        quantity = item_data['quantity']
        price = float(item_data['price'])
        subtotal = price * quantity
        total += subtotal
        
        cart_items.append({
            'book': book,
            'quantity': quantity,
            'price': price,
            'subtotal': subtotal
        })
    
    return render(request, 'payments/cart.html', {
        'cart_items': cart_items,
        'total': total
    })

@require_POST
def cart_add_ajax(request):
    """Add a book to the cart via AJAX"""
    try:
        # Print request body for debugging
        print("Request body:", request.body)
        
        # Parse JSON data from request body
        data = json.loads(request.body)
        book_id = data.get('book_id')
        quantity = int(data.get('quantity', 1))
        
        # Get the book
        book = get_object_or_404(Book, id=book_id)
        
        # Get or create cart in session
        cart = request.session.get('cart', {})
        
        # Update quantity if book already in cart, otherwise add it
        if str(book_id) in cart:
            cart[str(book_id)]['quantity'] += quantity
        else:
            cart[str(book_id)] = {
                'quantity': quantity,
                'price': str(book.price)
            }
        
        # Save updated cart to session
        request.session['cart'] = cart
        request.session.modified = True
        
        # Calculate total items in cart
        cart_count = sum(item['quantity'] for item in cart.values())
        
        # Calculate total price
        cart_total = sum(float(item['price']) * item['quantity'] for item in cart.values())
        
        return JsonResponse({
            'success': True,
            'cart_count': cart_count,
            'cart_total': cart_total,
            'message': f'{book.title} added to cart'
        })
        
    except Exception as e:
        print("Error in cart_add_ajax:", str(e))
        return JsonResponse({
            'success': False,
            'error': str(e)
        })
