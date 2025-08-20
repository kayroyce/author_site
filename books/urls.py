from django.urls import path
from . import views

urlpatterns = [
    path('', views.BookListView.as_view(), name='book_list'),
    path('category/<slug:category_slug>/', views.BookListView.as_view(), name='book_category'),
    path('categories/', views.BookCategoryListView.as_view(), name='book_categories'),
    path('featured/', views.featured_books_view, name='featured_books'),
    path('<slug:slug>/', views.BookDetailView.as_view(), name='book_detail'),

    #path('<int:book_id>/', views.BookDetailView.as_view(), name='book_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:book_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:book_id>/', views.cart_remove, name='cart_remove'),
    path('cart/add-ajax/', views.cart_add_ajax, name='cart_add_ajax'),
]

