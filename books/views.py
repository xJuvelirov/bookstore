from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Book, Category, Rental, Purchase
from django.utils import timezone
from .forms import RentalManagementForm, BulkReminderForm
from .models import Rental
from django.db.models import Q, Count
from django.http import JsonResponse
from datetime import timedelta


def is_admin(user):
    return user.is_staff

def book_list(request):
    books = Book.objects.all()
    
    category_id = request.GET.get('category')
    author = request.GET.get('author')
    year = request.GET.get('year')
    
    if category_id:
        books = books.filter(category_id=category_id)
    if author:
        books = books.filter(author__icontains=author)
    if year:
        books = books.filter(year=year)
    
    sort_by = request.GET.get('sort', '-created_at')
    books = books.order_by(sort_by)
    
    paginator = Paginator(books, 12)
    page = request.GET.get('page')
    books = paginator.get_page(page)
    
    categories = Category.objects.all()
    
    context = {
        'books': books,
        'categories': categories,
    }
    return render(request, 'books/book_list.html', context)

def book_detail(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    return render(request, 'books/book_detail.html', {'book': book})

@login_required
def rent_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        duration = request.POST.get('duration')
        
        if book.status != 'available':
            messages.error(request, 'Книга недоступна для аренды')
            return redirect('book_detail', book_id=book_id)
        
        rental = Rental.objects.create(
            user=request.user,
            book=book,
            duration=duration,
            start_date=timezone.now()
        )
        
        book.status = 'rented'
        book.save()
        
        messages.success(request, f'Книга "{book.title}" успешно арендована!')
        return redirect('my_rentals')
    
    return render(request, 'books/rent_book.html', {'book': book})

@login_required
def buy_book(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if book.status != 'available':
        messages.error(request, 'Книга недоступна для покупки')
        return redirect('book_detail', book_id=book_id)
    
    purchase = Purchase.objects.create(
        user=request.user,
        book=book,
        price=book.price
    )
    
    book.status = 'sold'
    book.save()
    
    messages.success(request, f'Книга "{book.title}" успешно куплена!')
    return redirect('my_purchases')

@login_required
def return_book(request, rental_id):
    rental = Rental.objects.get(id=rental_id, user=request.user)
    rental.is_returned = True
    rental.save()
    
    rental.book.status = 'available'
    rental.book.save()
    
    messages.success(request, 'Книга успешно возвращена!')
    return redirect('my_rentals')

@login_required
def extend_rental(request, rental_id):
    rental = Rental.objects.get(id=rental_id, user=request.user)
    
    if request.method == 'POST':
        new_duration = request.POST.get('duration')
        rental.duration = new_duration
        rental.save()
        
        messages.success(request, 'Аренда успешно продлена!')
        return redirect('my_rentals')
    
    return render(request, 'books/extend_rental.html', {'rental': rental})


@user_passes_test(is_admin)
def admin_book_list(request):
    books = Book.objects.all()
    return render(request, 'admin/books/admin_book_list.html', {'books': books})

@user_passes_test(is_admin)
def admin_book_edit(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        book.title = request.POST.get('title')
        book.author = request.POST.get('author')
        book.price = request.POST.get('price')
        book.status = request.POST.get('status')
        book.save()
        
        messages.success(request, 'Книга обновлена!')
        return redirect('admin_book_list')
    
    return render(request, 'admin/books/admin_book_edit.html', {'book': book})

def admin_book_delete(request, book_id):
    book = get_object_or_404(Book, id=book_id)

    if request.method == 'POST':
        book.delete()
        return redirect('books:list') 

    return render(request, 'books/book_confirm_delete.html', {'book': book})
    

def admin_book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('books:list')
    else:
        form = BookForm()
    
    return render(request, 'books/book_form.html', {'form': form})    

def is_admin(user):
    return user.is_authenticated and user.is_staff

@user_passes_test(is_admin)
def admin_rentals_list(request):
    status_filter = request.GET.get('status', 'all')  # all, active, overdue, returned
    search_query = request.GET.get('search', '')
    user_id = request.GET.get('user_id', '')
    book_id = request.GET.get('book_id', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    sort_by = request.GET.get('sort', '-start_date')
    
    rentals = Rental.objects.select_related('user', 'book').all()
    
    if status_filter == 'active':
        rentals = rentals.filter(is_returned=False, end_date__gte=timezone.now())
    elif status_filter == 'overdue':
        rentals = rentals.filter(is_returned=False, end_date__lt=timezone.now())
    elif status_filter == 'returned':
        rentals = rentals.filter(is_returned=True)
    
    if search_query:
        rentals = rentals.filter(
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(book__title__icontains=search_query) |
            Q(book__author__icontains=search_query)
        )
    
    if user_id:
        rentals = rentals.filter(user_id=user_id)
    
    if book_id:
        rentals = rentals.filter(book_id=book_id)
    
    if date_from:
        rentals = rentals.filter(start_date__gte=date_from)
    if date_to:
        rentals = rentals.filter(start_date__lte=date_to)
    
    valid_sort_fields = [
        'start_date', '-start_date',
        'end_date', '-end_date',
        'user__username', '-user__username',
        'book__title', '-book__title',
        'duration', '-duration'
    ]
    if sort_by not in valid_sort_fields:
        sort_by = '-start_date'
    rentals = rentals.order_by(sort_by)
    
    total_rentals = rentals.count()
    active_rentals = rentals.filter(is_returned=False, end_date__gte=timezone.now()).count()
    overdue_rentals = rentals.filter(is_returned=False, end_date__lt=timezone.now()).count()
    returned_rentals = rentals.filter(is_returned=True).count()
    
    paginator = Paginator(rentals, 20)  # По 20 записей на странице
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'rentals': page_obj,
        'page_obj': page_obj,
        'total_rentals': total_rentals,
        'active_rentals': active_rentals,
        'overdue_rentals': overdue_rentals,
        'returned_rentals': returned_rentals,
        'status_filter': status_filter,
        'search_query': search_query,
        'sort_by': sort_by,
        'current_date': timezone.now(),
    }
    
    return render(request, 'admin/rentals/admin_rentals_list.html', context)


@user_passes_test(is_admin)
def admin_rental_detail(request, rental_id):
    rental = get_object_or_404(Rental.objects.select_related('user', 'book'), id=rental_id)
    
    if rental.is_returned:
        status = 'returned'
        status_class = 'success'
    elif rental.end_date < timezone.now():
        status = 'overdue'
        status_class = 'danger'
    else:
        status = 'active'
        status_class = 'primary'
    
    if not rental.is_returned:
        remaining_days = (rental.end_date - timezone.now()).days
        if remaining_days < 0:
            remaining_days = abs(remaining_days)
            days_text = f'Просрочено на {remaining_days} дн.'
        elif remaining_days == 0:
            days_text = 'Истекает сегодня'
        else:
            days_text = f'Осталось {remaining_days} дн.'
    else:
        days_text = 'Возвращена'
    
    context = {
        'rental': rental,
        'status': status,
        'status_class': status_class,
        'days_text': days_text,
    }
    
    return render(request, 'admin/rentals/admin_rental_detail.html', context)


@user_passes_test(is_admin)
def admin_rental_edit(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if request.method == 'POST':
        form = RentalManagementForm(request.POST, instance=rental)
        if form.is_valid():
            updated_rental = form.save()
            
            if updated_rental.is_returned:
                book = updated_rental.book
                book.status = 'available'
                book.save()
                messages.success(request, f'Книга "{book.title}" возвращена в доступные')
            else:
                book = updated_rental.book
                book.status = 'rented'
                book.save()
            
            messages.success(request, f'Аренда #{rental.id} успешно обновлена!')
            return redirect('admin_rentals_list')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = RentalManagementForm(instance=rental)
    
    context = {
        'form': form,
        'rental': rental,
        'title': f'Редактирование аренды #{rental.id}',
    }
    
    return render(request, 'admin/rentals/admin_rental_form.html', context)


@user_passes_test(is_admin)
def admin_return_book(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if rental.is_returned:
        messages.warning(request, 'Эта книга уже возвращена')
        return redirect('admin_rentals_list')
    
    if request.method == 'POST':
        rental.is_returned = True
        rental.save()
        
        book = rental.book
        book.status = 'available'
        book.save()
        
        messages.success(request, f'Книга "{book.title}" успешно возвращена!')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'Книга "{book.title}" возвращена',
                'rental_id': rental.id
            })
        
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'admin/rentals/admin_return_confirm.html', context)


@user_passes_test(is_admin)
def admin_extend_rental(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if rental.is_returned:
        messages.warning(request, 'Нельзя продлить возвращенную аренду')
        return redirect('admin_rentals_list')
    
    if request.method == 'POST':
        extension_days = int(request.POST.get('extension_days', 0))
        
        if extension_days in [7, 14, 30, 90]:
            rental.end_date = rental.end_date + timedelta(days=extension_days)
            rental.reminder_sent = False  # Сбрасываем флаг напоминания
            rental.save()
            
            messages.success(
                request, 
                f'Аренда #{rental.id} продлена на {extension_days} дней. Новая дата окончания: {rental.end_date.strftime("%d.%m.%Y")}'
            )
        else:
            messages.error(request, 'Неверный срок продления')
        
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'admin/rentals/admin_extend_rental.html', context)


@user_passes_test(is_admin)
def send_reminders(request):
    if request.method == 'POST':
        form = BulkReminderForm(request.POST)
        if form.is_valid():
            days_before = form.cleaned_data['days_before']
            subject = form.cleaned_data['subject']
            message_template = form.cleaned_data['message_template']
            send_test = form.cleaned_data['send_test']
            
            target_date = timezone.now() + timedelta(days=days_before)
            upcoming_rentals = Rental.objects.filter(
                is_returned=False,
                reminder_sent=False,
                end_date__lte=target_date,
                end_date__gte=timezone.now()
            ).select_related('user', 'book')
            
            sent_count = 0
            
            if send_test:
                test_message = message_template.format(
                    username=request.user.username,
                    book_title="Тестовая книга",
                    end_date=timezone.now().strftime("%d.%m.%Y")
                )
                # send_mail(subject, test_message, settings.EMAIL_HOST_USER, [request.user.email])
                messages.info(request, f'Тестовое письмо отправлено на {request.user.email}')
            else:
                for rental in upcoming_rentals:
                    try:
                        message = message_template.format(
                            username=rental.user.username,
                            book_title=rental.book.title,
                            end_date=rental.end_date.strftime("%d.%m.%Y")
                        )
                        
                        # send_mail(
                        #     subject,
                        #     message,
                        #     settings.EMAIL_HOST_USER,
                        #     [rental.user.email],
                        #     fail_silently=False
                        # )
                        
                        rental.reminder_sent = True
                        rental.save()
                        sent_count += 1
                        
                    except Exception as e:
                        messages.error(request, f'Ошибка при отправке напоминания для аренды #{rental.id}: {str(e)}')
                
                if sent_count > 0:
                    messages.success(request, f'Успешно отправлено {sent_count} напоминаний')
                else:
                    messages.info(request, 'Нет аренд, требующих напоминания')
            
            return redirect('admin_rentals_list')
    else:
        form = BulkReminderForm()
    
    upcoming_count = Rental.objects.filter(
        is_returned=False,
        reminder_sent=False,
        end_date__gte=timezone.now()
    ).count()
    
    overdue_count = Rental.objects.filter(
        is_returned=False,
        end_date__lt=timezone.now()
    ).count()
    
    context = {
        'form': form,
        'upcoming_count': upcoming_count,
        'overdue_count': overdue_count,
    }
    
    return render(request, 'admin/rentals/send_reminders.html', context)


@user_passes_test(is_admin)
def admin_rentals_stats(request):
    total_stats = {
        'total_rentals': Rental.objects.count(),
        'active_rentals': Rental.objects.filter(is_returned=False, end_date__gte=timezone.now()).count(),
        'overdue_rentals': Rental.objects.filter(is_returned=False, end_date__lt=timezone.now()).count(),
        'returned_rentals': Rental.objects.filter(is_returned=True).count(),
    }
    
    duration_stats = Rental.objects.values('duration').annotate(
        count=Count('id')
    ).order_by('duration')
    
    top_users = Rental.objects.values(
        'user__username', 'user__email'
    ).annotate(
        rental_count=Count('id')
    ).order_by('-rental_count')[:10]
    
    top_books = Rental.objects.values(
        'book__title', 'book__author'
    ).annotate(
        rental_count=Count('id')
    ).order_by('-rental_count')[:10]
    
    last_year = timezone.now() - timedelta(days=365)
    monthly_stats = Rental.objects.filter(
        start_date__gte=last_year
    ).extra(
        select={'month': "DATE_TRUNC('month', start_date)"}
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    context = {
        'total_stats': total_stats,
        'duration_stats': duration_stats,
        'top_users': top_users,
        'top_books': top_books,
        'monthly_stats': monthly_stats,
    }
    
    return render(request, 'admin/rentals/admin_rentals_stats.html', context)


@user_passes_test(is_admin)
def admin_rental_delete(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if request.method == 'POST':
        book = rental.book
        
        if not rental.is_returned:
            book.status = 'available'
            book.save()
        
        rental_title = f'Аренда #{rental.id}'
        rental.delete()
        
        messages.success(request, f'{rental_title} успешно удалена!')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'{rental_title} удалена'
            })
        
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'admin/rentals/admin_rental_delete.html', context)

@user_passes_test(is_admin)
def send_reminders(request):
    today = timezone.now()
    upcoming_rentals = Rental.objects.filter(
        end_date__lte=today + timezone.timedelta(days=3),
        is_returned=False,
        reminder_sent=False
    )
    
    for rental in upcoming_rentals:
        subject = 'Напоминание об окончании аренды книги'
        message = f'Уважаемый {rental.user.username}!\n\n'
        message += f'Срок аренды книги "{rental.book.title}" истекает {rental.end_date.strftime("%d.%m.%Y")}.\n'
        message += 'Пожалуйста, верните книгу или продлите аренду.'
        
        # send_mail(subject, message, 'noreply@bookstore.com', [rental.user.email])
        
        rental.reminder_sent = True
        rental.save()
    
    messages.success(request, f'Отправлено {upcoming_rentals.count()} напоминаний')
    return redirect('admin_book_list')

@login_required
def my_rentals(request):
    rentals = Rental.objects.filter(user=request.user, is_returned=False)
    return render(request, 'users/my_rentals.html', {'rentals': rentals})

@login_required
def my_purchases(request):
    purchases = Purchase.objects.filter(user=request.user)
    return render(request, 'users/my_purchases.html', {'purchases': purchases})