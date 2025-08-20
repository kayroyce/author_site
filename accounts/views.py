from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from .forms import UserRegisterForm, UserUpdateForm, ProfileUpdateForm, LoginForm

@login_required
def profile_view(request):
    """View for user profile page"""
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            
            # Update profile fields
            profile = request.user.profile
            profile.phone = request.POST.get('phone', '')
            profile.bio = request.POST.get('bio', '')
            profile.subscribe_newsletter = 'subscribe_newsletter' in request.POST
            profile.save()
            
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)
    
    # Get pending orders (not delivered or cancelled)
    pending_orders = Order.objects.filter(
        user=request.user,
        status__in=['PENDING', 'PROCESSING', 'PAID', 'SHIPPED']
    ).order_by('-created_at')
    
    # Get completed orders (delivered or cancelled)
    completed_orders_list = Order.objects.filter(
        user=request.user,
        status__in=['DELIVERED', 'CANCELLED', 'REFUNDED']
    ).order_by('-created_at')
    
    # Paginate completed orders
    paginator = Paginator(completed_orders_list, 10)  # Show 10 orders per page
    page = request.GET.get('page')
    completed_orders = paginator.get_page(page)
    
    # Payment analysis data
    total_spent = Order.objects.filter(
        user=request.user,
        status__in=['PAID', 'SHIPPED', 'DELIVERED']
    ).aggregate(total=Sum('total_amount'))['total'] or 0
    
    total_orders = Order.objects.filter(
        user=request.user,
        status__in=['PAID', 'SHIPPED', 'DELIVERED']
    ).count()
    
    average_order_value = Order.objects.filter(
        user=request.user,
        status__in=['PAID', 'SHIPPED', 'DELIVERED']
    ).aggregate(avg=Avg('total_amount'))['avg'] or 0
    
    # Payment methods breakdown
    payment_methods = Payment.objects.filter(
        order__user=request.user,
        status='COMPLETED'
    ).values('payment_method').annotate(
        count=Count('id'),
        name=models.F('payment_method')
    ).order_by('-count')
    
    # Monthly spending
    monthly_spending = Order.objects.filter(
        user=request.user,
        status__in=['PAID', 'SHIPPED', 'DELIVERED']
    ).annotate(
        month=TruncMonth('created_at')
    ).values('month').annotate(
        amount=Sum('total_amount')
    ).order_by('month')
    
    # Format month names
    for item in monthly_spending:
        item['month'] = item['month'].strftime('%b %Y')
    
    # Most purchased categories (assuming books have categories)
    from books.models import Book
    categories = Order.objects.filter(
        user=request.user,
        status__in=['PAID', 'SHIPPED', 'DELIVERED']
    ).values(
        'items__book__category'
    ).annotate(
        count=Count('items__book__category'),
        name=models.F('items__book__category')
    ).order_by('-count')[:5]
    
    # Recent orders for activity feed
    recent_orders = Order.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    context = {
        'form': form,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'total_spent': total_spent,
        'total_orders': total_orders,
        'average_order_value': average_order_value,
        'payment_methods': payment_methods,
        'monthly_spending': monthly_spending,
        'categories': categories,
        'recent_orders': recent_orders,
    }
    return render(request, 'accounts/profile.html', context)


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Your account has been created! You are now logged in.')
            return redirect('profile')
    else:
        form = UserRegisterForm()
    return render(request, 'registration/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect('profile')
            else:
                messages.error(request, "Invalid username or password.")
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = LoginForm()
    return render(request, 'registration/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')

@login_required
def profile(request):
    if request.method == 'POST':
        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, f'Your account has been updated!')
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)
    
    context = {
        'u_form': u_form,
        'p_form': p_form
    }
    return render(request, 'accounts/profile.html', context)

@login_required
def orders(request):
    orders = request.user.orders.all().order_by('-created_at')
    status = request.GET.get('status')
    
    if status and status != 'all':
        orders = orders.filter(status=status)
    
    context = {
        'orders': orders
    }
    return render(request, 'accounts/orders.html', context)

@login_required
def email_preferences(request):
    if request.method == 'POST':
        profile = request.user.profile
        profile.email_devotionals = 'email_devotionals' in request.POST
        profile.email_new_books = 'email_new_books' in request.POST
        profile.email_promotions = 'email_promotions' in request.POST
        profile.save()
        messages.success(request, 'Email preferences updated successfully!')
    return redirect('profile')

@login_required
def delete_account(request):
    if request.method == 'POST':
        password = request.POST.get('password_confirm')
        if request.user.check_password(password):
            user = request.user
            user.delete()
            messages.success(request, 'Your account has been permanently deleted.')
            return redirect('home')
        else:
            messages.error(request, 'Incorrect password. Account deletion failed.')
    return redirect('profile')