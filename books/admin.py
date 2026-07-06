from django.contrib import admin
from .models import Book, Category, Rental, Purchase

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'category', 'year', 'price', 'status']
    list_filter = ['category', 'status', 'year']
    search_fields = ['title', 'author']
    actions = ['make_available', 'send_reminders_to_users']
    
    def make_available(self, request, queryset):
        queryset.update(status='available')
    make_available.short_description = "Сделать доступными"
    
    def send_reminders_to_users(self, request, queryset):
        pass
    send_reminders_to_users.short_description = "Отправить напоминания"

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']

@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    list_display = ['user', 'book', 'duration', 'start_date', 'end_date', 'is_returned']
    list_filter = ['is_returned', 'duration']

@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['user', 'book', 'purchase_date', 'price']