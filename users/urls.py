from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('profile/change-password/', views.change_password, name='change_password'),
    path('my-rentals/', views.my_rentals, name='my_rentals'),
    path('my-rentals/<int:rental_id>/return/', views.return_book, name='return_book'),
    path('my-rentals/<int:rental_id>/extend/', views.extend_rental, name='extend_rental'),
    path('my-purchases/', views.my_purchases, name='my_purchases'),
    path('history/', views.history, name='history'),
    path('favorites/', views.favorites, name='favorites'),
    path('favorites/add/<int:book_id>/', views.add_to_favorites, name='add_to_favorites'),
    path('favorites/remove/<int:book_id>/', views.remove_from_favorites, name='remove_from_favorites'),
    path('login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        redirect_authenticated_user=True
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(
        next_page='book_list'
    ), name='logout'),
]