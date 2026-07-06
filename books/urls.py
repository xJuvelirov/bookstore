from django.urls import path
from . import views

urlpatterns = [
    path('', views.book_list, name='book_list'),
    path('book/<int:book_id>/', views.book_detail, name='book_detail'),
    path('book/<int:book_id>/rent/', views.rent_book, name='rent_book'),
    path('book/<int:book_id>/buy/', views.buy_book, name='buy_book'),
]