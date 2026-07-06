from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Count, Sum, Avg
from django.http import JsonResponse
from datetime import timedelta

from books.models import Rental, Book

from .forms import RentalManagementForm, BulkReminderForm


@staff_member_required
def admin_rentals_list(request):
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('search', '')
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
    
    if date_from:
        try:
            from datetime import datetime
            date_from_dt = datetime.strptime(date_from, '%Y-%m-%d')
            rentals = rentals.filter(start_date__gte=date_from_dt)
        except ValueError:
            pass
    
    if date_to:
        try:
            from datetime import datetime
            date_to_dt = datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1)
            rentals = rentals.filter(start_date__lte=date_to_dt)
        except ValueError:
            pass
    
    valid_sort_fields = [
        'start_date', '-start_date',
        'end_date', '-end_date',
        'user__username', '-user__username',
        'book__title', '-book__title',
        'id', '-id'
    ]
    if sort_by in valid_sort_fields:
        rentals = rentals.order_by(sort_by)
    else:
        rentals = rentals.order_by('-start_date')
    
    total_rentals = Rental.objects.count()
    active_rentals = Rental.objects.filter(
        is_returned=False, 
        end_date__gte=timezone.now()
    ).count()
    overdue_rentals = Rental.objects.filter(
        is_returned=False, 
        end_date__lt=timezone.now()
    ).count()
    returned_rentals = Rental.objects.filter(is_returned=True).count()
    
    paginator = Paginator(rentals, 20)
    page_number = request.GET.get('page', 1)
    
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    
    filter_params = request.GET.copy()
    if 'page' in filter_params:
        del filter_params['page']
    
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
        'filter_params': filter_params.urlencode() if filter_params else '',
        'current_date': timezone.now(),
    }
    
    return render(request, 'admin_panel/rentals/admin_rentals_list.html', context)


@staff_member_required
def admin_rental_detail(request, rental_id):
    rental = get_object_or_404(
        Rental.objects.select_related('user', 'book'), 
        id=rental_id
    )
    
    if rental.is_returned:
        status = 'returned'
        status_class = 'success'
        status_text = 'Возвращена'
    elif rental.end_date < timezone.now():
        status = 'overdue'
        status_class = 'danger'
        status_text = 'Просрочена'
    else:
        status = 'active'
        status_class = 'primary'
        status_text = 'Активна'
    
    if not rental.is_returned:
        delta = rental.end_date - timezone.now()
        days = delta.days
        
        if days < 0:
            days_text = f'Просрочено на {abs(days)} дн.'
        elif days == 0:
            hours = delta.seconds // 3600
            if hours > 0:
                days_text = f'Истекает сегодня (через {hours} ч.)'
            else:
                days_text = 'Истекает сегодня'
        else:
            days_text = f'Осталось {days} дн.'
    else:
        days_text = 'Возвращена'
    
    user_rentals = Rental.objects.filter(
        user=rental.user
    ).select_related('book').order_by('-start_date')[:10]
    
    book_rentals = Rental.objects.filter(
        book=rental.book
    ).select_related('user').order_by('-start_date')[:10]
    
    context = {
        'rental': rental,
        'status': status,
        'status_class': status_class,
        'status_text': status_text,
        'days_text': days_text,
        'user_rentals': user_rentals,
        'book_rentals': book_rentals,
    }
    
    return render(request, 'admin_panel/rentals/admin_rental_detail.html', context)


@staff_member_required
def admin_rental_edit(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if request.method == 'POST':
        form = RentalManagementForm(request.POST, instance=rental)
        if form.is_valid():
            updated_rental = form.save()
            
            book = updated_rental.book
            if updated_rental.is_returned:
                book.status = 'available'
                messages.success(request, f'Книга "{book.title}" возвращена в доступные')
            else:
                book.status = 'rented'
                messages.info(request, f'Книга "{book.title}" отмечена как арендованная')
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
        'action': 'Сохранить изменения',
    }
    
    return render(request, 'admin_panel/rentals/admin_rental_form.html', context)


@staff_member_required
def admin_return_book(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if rental.is_returned:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'Эта книга уже возвращена'
            })
        messages.warning(request, 'Эта книга уже возвращена')
        return redirect('admin_rentals_list')
    
    if request.method == 'POST':
        rental.is_returned = True
        rental.save()
        
        book = rental.book
        book.status = 'available'
        book.save()
        
        success_message = f'Книга "{book.title}" успешно возвращена!'
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': success_message,
                'rental_id': rental.id,
                'book_title': book.title
            })
        
        messages.success(request, success_message)
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'admin_panel/rentals/admin_return_confirm.html', context)


@staff_member_required
def admin_extend_rental(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if rental.is_returned:
        messages.warning(request, 'Нельзя продлить возвращенную аренду')
        return redirect('admin_rentals_list')
    
    if request.method == 'POST':
        extension_days = request.POST.get('extension_days', '0')
        
        try:
            extension_days = int(extension_days)
        except ValueError:
            messages.error(request, 'Неверное количество дней')
            return redirect('admin_extend_rental', rental_id=rental_id)
        
        allowed_extensions = [7, 14, 30, 60, 90]
        
        if extension_days in allowed_extensions:
            rental.end_date = rental.end_date + timedelta(days=extension_days)
            rental.reminder_sent = False
            rental.save()
            
            if extension_days == 7:
                period = 'неделю'
            elif extension_days == 14:
                period = '2 недели'
            elif extension_days == 30:
                period = 'месяц'
            elif extension_days == 60:
                period = '2 месяца'
            elif extension_days == 90:
                period = '3 месяца'
            else:
                period = f'{extension_days} дней'
            
            messages.success(
                request, 
                f'Аренда #{rental.id} продлена на {period}. '
                f'Новая дата окончания: {rental.end_date.strftime("%d.%m.%Y %H:%M")}'
            )
        else:
            messages.error(
                request, 
                f'Неверный срок продления. Доступные варианты: {", ".join(map(str, allowed_extensions))} дней'
            )
        
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
        'current_date': timezone.now(),
    }
    
    return render(request, 'admin_panel/rentals/admin_extend_rental.html', context)


@staff_member_required
def send_reminders(request):
    upcoming_count = Rental.objects.filter(
        is_returned=False,
        reminder_sent=False,
        end_date__gte=timezone.now()
    ).count()
    
    overdue_count = Rental.objects.filter(
        is_returned=False,
        end_date__lt=timezone.now()
    ).count()
    
    if request.method == 'POST':
        form = BulkReminderForm(request.POST)
        if form.is_valid():
            days_before = form.cleaned_data['days_before']
            subject = form.cleaned_data['subject']
            message_template = form.cleaned_data['message_template']
            send_test = form.cleaned_data['send_test']
            
            if send_test:
                test_message = message_template.format(
                    username=request.user.username,
                    book_title="Тестовая книга",
                    end_date=timezone.now().strftime("%d.%m.%Y")
                )
                
                messages.success(request, f'Тестовое письмо подготовлено для {request.user.email}')
                messages.info(request, f'Тема: {subject}')
                messages.info(request, f'Текст: {test_message}')
            else:
                target_date = timezone.now() + timedelta(days=days_before)
                upcoming_rentals = Rental.objects.filter(
                    is_returned=False,
                    reminder_sent=False,
                    end_date__lte=target_date,
                    end_date__gte=timezone.now()
                ).select_related('user', 'book')
                
                sent_count = 0
                
                for rental in upcoming_rentals:
                    rental.reminder_sent = True
                    rental.save()
                    sent_count += 1
                
                if sent_count > 0:
                    messages.success(request, f'Отмечено {sent_count} напоминаний как отправленные')
                else:
                    messages.info(request, 'Нет аренд, требующих напоминания')
            
            return redirect('admin_rentals_list')
    else:
        form = BulkReminderForm()
    
    context = {
        'form': form,
        'upcoming_count': upcoming_count,
        'overdue_count': overdue_count,
        'total_rentals': Rental.objects.count(),
        'active_rentals': Rental.objects.filter(is_returned=False).count(),
    }
    
    return render(request, 'admin_panel/rentals/send_reminders.html', context)


@staff_member_required
def admin_rentals_stats(request):
    total_stats = {
        'total_rentals': Rental.objects.count(),
        'active_rentals': Rental.objects.filter(
            is_returned=False, 
            end_date__gte=timezone.now()
        ).count(),
        'overdue_rentals': Rental.objects.filter(
            is_returned=False, 
            end_date__lt=timezone.now()
        ).count(),
        'returned_rentals': Rental.objects.filter(is_returned=True).count(),
        'reminders_sent': Rental.objects.filter(reminder_sent=True).count(),
    }
    
    duration_stats = Rental.objects.values('duration').annotate(
        count=Count('id')
    ).order_by('duration')
    
    top_users = Rental.objects.values(
        'user__username', 
        'user__email'
    ).annotate(
        rental_count=Count('id'),
        active_count=Count('id', filter=Q(is_returned=False))
    ).order_by('-rental_count')[:10]
    
    top_books = Rental.objects.values(
        'book__title', 
        'book__author'
    ).annotate(
        rental_count=Count('id'),
        currently_rented=Count('id', filter=Q(is_returned=False))
    ).order_by('-rental_count')[:10]
    
    context = {
        'total_stats': total_stats,
        'duration_stats': duration_stats,
        'top_users': top_users,
        'top_books': top_books,
    }
    
    return render(request, 'admin_panel/rentals/admin_rentals_stats.html', context)


@staff_member_required
def admin_rental_delete(request, rental_id):
    rental = get_object_or_404(Rental, id=rental_id)
    
    if request.method == 'POST':
        book = rental.book
        rental_title = f'Аренда #{rental.id}'
        
        if not rental.is_returned:
            book.status = 'available'
            book.save()
            messages.info(request, f'Книга "{book.title}" возвращена в доступные')
        
        rental.delete()
        
        messages.success(request, f'{rental_title} успешно удалена!')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': f'{rental_title} удалена',
                'book_title': book.title
            })
        
        return redirect('admin_rentals_list')
    
    context = {
        'rental': rental,
    }
    
    return render(request, 'admin_panel/rentals/admin_rental_delete.html', context)