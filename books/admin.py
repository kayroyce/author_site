from django.contrib import admin
from .models import BookCategory, Book, BookReview

@admin.register(BookCategory)
class BookCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'price', 'is_featured', 'is_available')
    list_filter = ('is_featured', 'is_available', 'category', 'publication_date')
    search_fields = ('title', 'author', 'description', 'isbn')
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'publication_date'

@admin.register(BookReview)
class BookReviewAdmin(admin.ModelAdmin):
    list_display = ('book', 'name', 'rating', 'created_at', 'is_approved')
    list_filter = ('rating', 'is_approved', 'created_at')
    search_fields = ('name', 'email', 'review')
    date_hierarchy = 'created_at'