from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta

from .forms import (
    UserRegistrationForm, 
    UserProfileForm, 
    UserLoginForm,
    PasswordChangeForm
)
from books.models import Rental, Purchase, Book


def register(request):
    if request.user.is_authenticated:
        return redirect('book_list')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Автоматически входим после регистрации
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}! Регистрация успешна.')
            
            # Перенаправляем на страницу, с которой пришли, или на главную
            next_url = request.GET.get('next', 'book_list')
            return redirect(next_url)
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = UserRegistrationForm()
    
    context = {
        'form': form,
        'title': 'Регистрация',
    }
    
    return render(request, 'registration/register.html', context)


@login_required
def profile(request):
    from books.models import Rental, Purchase
    from django.utils import timezone
    
    active_rentals = Rental.objects.filter(
        user=request.user, 
        is_returned=False,
        end_date__gte=timezone.now()
    ).count()
    
    overdue_rentals = Rental.objects.filter(
        user=request.user,
        is_returned=False,
        end_date__lt=timezone.now()
    ).count()
    
    total_rentals = Rental.objects.filter(user=request.user).count()
    total_purchases = Purchase.objects.filter(user=request.user).count()
    
    recent_rentals = Rental.objects.filter(
        user=request.user
    ).select_related('book').order_by('-start_date')[:5]
    
    recent_purchases = Purchase.objects.filter(
        user=request.user
    ).select_related('book').order_by('-purchase_date')[:5]
    
    reminders = Rental.objects.filter(
        user=request.user,
        is_returned=False,
        reminder_sent=True
    ).select_related('book').order_by('end_date')
    
    context = {
        'active_rentals': active_rentals,
        'overdue_rentals': overdue_rentals,
        'total_rentals': total_rentals,
        'total_purchases': total_purchases,
        'recent_rentals': recent_rentals,
        'recent_purchases': recent_purchases,
        'user_reminders': reminders,
        'reminders_count': reminders.count(),
    }
    
    return render(request, 'users/profile.html', context)


@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль успешно обновлен!')
            return redirect('profile')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме.')
    else:
        form = UserProfileForm(instance=request.user)
    
    context = {
        'form': form,
        'title': 'Редактирование профиля',
    }
    
    return render(request, 'users/edit_profile.html', context)


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.POST)
        if form.is_valid():
            user = request.user
            old_password = form.cleaned_data['old_password']
            
            # Проверяем старый пароль
            if user.check_password(old_password):
                user.set_password(form.cleaned_data['new_password1'])
                user.save()
                # Обновляем сессию, чтобы пользователь не разлогинился
                update_session_auth_hash(request, user)
                messages.success(request, 'Пароль успешно изменен!')
                return redirect('profile')
            else:
                messages.error(request, 'Неверный текущий пароль.')
    else:
        form = PasswordChangeForm()
    
    context = {
        'form': form,
        'title': 'Смена пароля',
    }
    
    return render(request, 'users/change_password.html', context)


@login_required
def my_rentals(request):
    status_filter = request.GET.get('status', 'all')
    
    rentals = Rental.objects.filter(user=request.user).select_related('book')
    
    if status_filter == 'active':
        rentals = rentals.filter(is_returned=False, end_date__gte=timezone.now())
    elif status_filter == 'overdue':
        rentals = rentals.filter(is_returned=False, end_date__lt=timezone.now())
    elif status_filter == 'returned':
        rentals = rentals.filter(is_returned=True)
    
    rentals = rentals.order_by('-start_date')
    
    context = {
        'rentals': rentals,
        'status_filter': status_filter,
        'current_date': timezone.now(),
    }
    
    return render(request, 'users/my_rentals.html', context)


@login_required
def return_book(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id, user=request.user)
    
    if rental.is_returned:
        messages.warning(request, 'Эта книга уже возвращена')
        return redirect('my_rentals')
    
    if request.method == 'POST':
        rental.is_returned = True
        rental.save()
        
        # Возвращаем книгу в доступные
        book = rental.book
        book.status = 'available'
        book.save()
        
        messages.success(request, f'Книга "{book.title}" успешно возвращена!')
        return redirect('my_rentals')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'users/return_book.html', context)


@login_required
def extend_rental(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id, user=request.user)
    
    if rental.is_returned:
        messages.warning(request, 'Нельзя продлить возвращенную аренду')
        return redirect('my_rentals')
    
    if rental.end_date < timezone.now():
        messages.warning(request, 'Нельзя продлить просроченную аренду. Пожалуйста, верните книгу.')
        return redirect('my_rentals')
    
    if request.method == 'POST':
        extension_days = request.POST.get('extension_days', '0')
        
        try:
            extension_days = int(extension_days)
        except ValueError:
            messages.error(request, 'Неверное количество дней')
            return redirect('extend_rental', rental_id=rental_id)
        
        allowed_extensions = [14, 30, 90]
        
        if extension_days in allowed_extensions:
            rental.end_date = rental.end_date + timedelta(days=extension_days)
            rental.reminder_sent = False
            rental.save()
            
            if extension_days == 14:
                period = '2 недели'
            elif extension_days == 30:
                period = 'месяц'
            elif extension_days == 90:
                period = '3 месяца'
            else:
                period = f'{extension_days} дней'
            
            messages.success(
                request, 
                f'Аренда продлена на {period}. Новая дата окончания: {rental.end_date.strftime("%d.%m.%Y")}'
            )
            return redirect('my_rentals')
        else:
            messages.error(request, 'Неверный срок продления')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'users/extend_rental.html', context)


@login_required
def my_purchases(request):
    purchases = Purchase.objects.filter(
        user=request.user
    ).select_related('book').order_by('-purchase_date')
    
    context = {
        'purchases': purchases,
    }
    
    return render(request, 'users/my_purchases.html', context)


@login_required
def history(request):
    rentals = Rental.objects.filter(
        user=request.user
    ).select_related('book').order_by('-start_date')
    
    purchases = Purchase.objects.filter(
        user=request.user
    ).select_related('book').order_by('-purchase_date')
    
    operations = []
    
    for rental in rentals:
        operations.append({
            'type': 'rental',
            'date': rental.start_date,
            'book': rental.book,
            'status': 'returned' if rental.is_returned else 'active',
            'details': f'Аренда на {rental.get_duration_display()}',
            'end_date': rental.end_date,
        })
    
    for purchase in purchases:
        operations.append({
            'type': 'purchase',
            'date': purchase.purchase_date,
            'book': purchase.book,
            'status': 'completed',
            'details': f'Покупка за {purchase.price} ₽',
        })
    
    operations.sort(key=lambda x: x['date'], reverse=True)
    
    context = {
        'operations': operations,
        'total_rentals': rentals.count(),
        'total_purchases': purchases.count(),
    }
    
    return render(request, 'users/history.html', context)


@login_required
def favorites(request):
    messages.info(request, 'Функция избранного находится в разработке')
    return redirect('book_list')


@login_required
def add_to_favorites(request, book_id):
    messages.info(request, 'Функция добавления в избранное находится в разработке')
    return redirect('book_detail', book_id=book_id)


@login_required
def remove_from_favorites(request, book_id):
    messages.info(request, 'Функция удаления из избранного находится в разработке')
    return redirect('favorites')