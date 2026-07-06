from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.utils import timezone
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.http import JsonResponse
from datetime import timedelta
from decimal import Decimal

from books.models import Book, Category, Rental, Purchase
from books.forms import BookForm, CategoryForm
from .forms import AdminBookFilterForm


def is_admin(user):
    return user.is_authenticated and user.is_staff


@staff_member_required
def dashboard(request):
    total_books = Book.objects.count()
    available_books = Book.objects.filter(status='available').count()
    rented_books = Book.objects.filter(status='rented').count()
    sold_books = Book.objects.filter(status='sold').count()
    
    active_rentals = Rental.objects.filter(is_returned=False, end_date__gte=timezone.now()).count()
    overdue_rentals = Rental.objects.filter(is_returned=False, end_date__lt=timezone.now()).count()
    total_rentals = Rental.objects.count()
    
    total_purchases = Purchase.objects.count()
    total_revenue = Purchase.objects.aggregate(total=Sum('price'))['total'] or Decimal('0')
    
    recent_rentals = Rental.objects.select_related('user', 'book').order_by('-start_date')[:5]
    
    overdue_list = Rental.objects.filter(
        is_returned=False, 
        end_date__lt=timezone.now()
    ).select_related('user', 'book').order_by('end_date')[:5]
    
    popular_books = Book.objects.annotate(
        rental_count=Count('rental')
    ).order_by('-rental_count')[:5]
    
    context = {
        'total_books': total_books,
        'available_books': available_books,
        'rented_books': rented_books,
        'sold_books': sold_books,
        'active_rentals': active_rentals,
        'overdue_rentals': overdue_rentals,
        'total_rentals': total_rentals,
        'total_purchases': total_purchases,
        'total_revenue': total_revenue,
        'recent_rentals': recent_rentals,
        'overdue_list': overdue_list,
        'popular_books': popular_books,
    }
    
    return render(request, 'admin_panel/dashboard.html', context)


@staff_member_required
def admin_book_list(request):
    books = Book.objects.select_related('category').all()
    
    form = AdminBookFilterForm(request.GET)
    if form.is_valid():
        category = form.cleaned_data.get('category')
        status = form.cleaned_data.get('status')
        search = form.cleaned_data.get('search')
        
        if category:
            books = books.filter(category=category)
        if status:
            books = books.filter(status=status)
        if search:
            books = books.filter(
                Q(title__icontains=search) |
                Q(author__icontains=search)
            )
    
    sort_by = request.GET.get('sort', '-created_at')
    books = books.order_by(sort_by)
    
    paginator = Paginator(books, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    context = {
        'books': page_obj,
        'page_obj': page_obj,
        'form': form,
        'total_count': books.count(),
    }
    
    return render(request, 'admin_panel/books/admin_book_list.html', context)


@staff_member_required
def admin_book_add(request):
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save()
            messages.success(request, f'Книга "{book.title}" успешно добавлена!')
            return redirect('admin_book_list')
    else:
        form = BookForm()
    
    context = {
        'form': form,
        'title': 'Добавление новой книги',
        'action': 'Добавить',
    }
    
    return render(request, 'admin_panel/books/admin_book_form.html', context)


@staff_member_required
def admin_book_edit(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f'Книга "{book.title}" успешно обновлена!')
            return redirect('admin_book_list')
    else:
        form = BookForm(instance=book)
    
    context = {
        'form': form,
        'book': book,
        'title': f'Редактирование: {book.title}',
        'action': 'Сохранить',
    }
    
    return render(request, 'admin_panel/books/admin_book_form.html', context)


@staff_member_required
def admin_book_delete(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        # Проверяем, есть ли активные аренды
        active_rentals = Rental.objects.filter(book=book, is_returned=False)
        if active_rentals.exists():
            messages.error(request, f'Нельзя удалить книгу "{book.title}" - есть активные аренды')
            return redirect('admin_book_list')
        
        book_title = book.title
        book.delete()
        messages.success(request, f'Книга "{book_title}" успешно удалена!')
        return redirect('admin_book_list')
    
    context = {
        'book': book,
    }
    
    return render(request, 'admin_panel/books/admin_book_confirm_delete.html', context)


@staff_member_required
def admin_categories(request):
    categories = Category.objects.annotate(
        books_count=Count('book')
    ).all()
    
    context = {
        'categories': categories,
    }
    
    return render(request, 'admin_panel/categories/admin_categories.html', context)


@staff_member_required
def admin_category_add(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Категория "{category.name}" успешно добавлена!')
            return redirect('admin_categories')
    else:
        form = CategoryForm()
    
    context = {
        'form': form,
        'title': 'Добавление новой категории',
        'action': 'Добавить',
    }
    
    return render(request, 'admin_panel/categories/admin_category_form.html', context)


@staff_member_required
def admin_category_edit(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Категория "{category.name}" успешно обновлена!')
            return redirect('admin_categories')
    else:
        form = CategoryForm(instance=category)
    
    context = {
        'form': form,
        'category': category,
        'title': f'Редактирование: {category.name}',
        'action': 'Сохранить',
    }
    
    return render(request, 'admin_panel/categories/admin_category_form.html', context)


@staff_member_required
def admin_category_delete(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    
    if request.method == 'POST':
        # Проверяем, есть ли книги в категории
        if category.book_set.exists():
            messages.error(request, f'Нельзя удалить категорию "{category.name}" - в ней есть книги')
            return redirect('admin_categories')
        
        category_name = category.name
        category.delete()
        messages.success(request, f'Категория "{category_name}" успешно удалена!')
        return redirect('admin_categories')
    
    context = {
        'category': category,
    }
    
    return render(request, 'admin_panel/categories/admin_category_confirm_delete.html', context)