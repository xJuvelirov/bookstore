from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="Категория")
    description = models.TextField(blank=True, verbose_name="Описание")
    
    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
    
    def __str__(self):
        return self.name

class Book(models.Model):
    STATUS_CHOICES = [
        ('available', 'Доступна'),
        ('rented', 'Арендована'),
        ('sold', 'Продана'),
        ('unavailable', 'Недоступна')
    ]
    
    title = models.CharField(max_length=200, verbose_name="Название")
    author = models.CharField(max_length=200, verbose_name="Автор")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория")
    year = models.IntegerField(verbose_name="Год написания")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    rental_price_2weeks = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Аренда на 2 недели")
    rental_price_month = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Аренда на месяц")
    rental_price_3months = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Аренда на 3 месяца")
    description = models.TextField(verbose_name="Описание")
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True, verbose_name="Обложка")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name="Статус")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Книга"
        verbose_name_plural = "Книги"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.author}"

class Rental(models.Model):
    DURATION_CHOICES = [
        ('2weeks', '2 недели'),
        ('1month', '1 месяц'),
        ('3months', '3 месяца'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    duration = models.CharField(max_length=20, choices=DURATION_CHOICES, verbose_name="Срок аренды")
    start_date = models.DateTimeField(default=timezone.now, verbose_name="Дата начала")
    end_date = models.DateTimeField(verbose_name="Дата окончания")
    is_returned = models.BooleanField(default=False, verbose_name="Возвращена")
    reminder_sent = models.BooleanField(default=False, verbose_name="Напоминание отправлено")
    
    class Meta:
        verbose_name = "Аренда"
        verbose_name_plural = "Аренды"
    
    def save(self, *args, **kwargs):
        if not self.end_date:
            if self.duration == '2weeks':
                self.end_date = self.start_date + timezone.timedelta(weeks=2)
            elif self.duration == '1month':
                self.end_date = self.start_date + timezone.timedelta(days=30)
            elif self.duration == '3months':
                self.end_date = self.start_date + timezone.timedelta(days=90)
        super().save(*args, **kwargs)

class Purchase(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    purchase_date = models.DateTimeField(auto_now_add=True, verbose_name="Дата покупки")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    
    class Meta:
        verbose_name = "Покупка"
        verbose_name_plural = "Покупки"