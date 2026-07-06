# admin_panel/urls.py
from django.urls import path
from . import views
from .rental_views import (
    admin_rentals_list,
    admin_rental_detail,
    admin_rental_edit,
    admin_return_book,
    admin_extend_rental,
    send_reminders,
    admin_rentals_stats,
    admin_rental_delete,
)

urlpatterns = [
    path('', views.dashboard, name='admin_dashboard'),
    path('books/', views.admin_book_list, name='admin_book_list'),
    path('books/add/', views.admin_book_add, name='admin_book_add'),
    path('books/<int:book_id>/edit/', views.admin_book_edit, name='admin_book_edit'),
    path('books/<int:book_id>/delete/', views.admin_book_delete, name='admin_book_delete'),
    path('rentals/', admin_rentals_list, name='admin_rentals_list'),
    path('rentals/<int:rental_id>/', admin_rental_detail, name='admin_rental_detail'),
    path('rentals/<int:rental_id>/edit/', admin_rental_edit, name='admin_rental_edit'),
    path('rentals/<int:rental_id>/return/', admin_return_book, name='admin_return_book'),
    path('rentals/<int:rental_id>/extend/', admin_extend_rental, name='admin_extend_rental'),
    path('rentals/<int:rental_id>/delete/', admin_rental_delete, name='admin_rental_delete'),
    path('rentals/stats/', admin_rentals_stats, name='admin_rentals_stats'),
    path('rentals/send-reminders/', send_reminders, name='send_reminders'),
    path('categories/', views.admin_categories, name='admin_categories'),
    path('categories/add/', views.admin_category_add, name='admin_category_add'),
    path('categories/<int:category_id>/edit/', views.admin_category_edit, name='admin_category_edit'),
    path('categories/<int:category_id>/delete/', views.admin_category_delete, name='admin_category_delete'),
]