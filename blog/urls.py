from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('morning-dose/', views.morning_dose_list, name='morning_dose_list'),
    path('morning-dose/today/', views.morning_dose_today, name='morning_dose_today'),
    path('morning-dose/<int:dose_id>/', views.morning_dose_detail, name='morning_dose_detail'),
    path('morning-dose/archive/', views.morning_dose_archive, name='morning_dose_archive'),
    path('prayer-requests/', views.prayer_requests, name='prayer_requests'),
    path('testimonials/', views.testimonials, name='testimonials'),
    path('faq/', views.faq, name='faq'),
    path('outreach/', views.outreach, name='outreach'),
    path('outreach/<slug:slug>/', views.outreach_detail, name='outreach_detail'),
    path('outreach/gallery/', views.outreach_gallery, name='outreach_galleries'),
    path('outreach/gallery/<slug:slug>/', views.outreach_gallery, name='outreach_gallery'),
    path('outreach/media/', views.outreach_media, name='outreach_media'),
    path('donation/', views.donation, name='donation'),
    path('contact/', views.contact, name='contact'),
    path('blog/', views.BlogPostListView.as_view(), name='blog_post_list'),
    path('blog/<slug:slug>/', views.BlogPostDetailView.as_view(), name='blog_post_detail'),
    path('category/<slug:slug>/', views.CategoryDetailView.as_view(), name='category_detail'),
    path('search/', views.search_view, name='search'),
    path('about/', views.about_view, name='about'),

    # URL pattern
    #path('morning-dose/<int:dose_id>/', views.morning_dose_detail, name='morning_dose_detail')

    # ...
]