from django import forms
from .models import Book, Category, Rental, Purchase
from django.core.validators import MinValueValidator, MaxValueValidator

class BookForm(forms.ModelForm):
    
    class Meta:
        model = Book
        fields = [
            'title', 'author', 'category', 'year', 
            'price', 'rental_price_2weeks', 'rental_price_month', 
            'rental_price_3months', 'description', 'cover_image', 'status'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название книги'
            }),
            'author': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Автор книги'
            }),
            'category': forms.Select(attrs={
                'class': 'form-select'
            }),
            'year': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1000,
                'max': 2026,
                'placeholder': 'Год написания'
            }),
            'price': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Цена покупки',
                'min': 0,
                'step': '0.01'
            }),
            'rental_price_2weeks': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Цена аренды на 2 недели',
                'min': 0,
                'step': '0.01'
            }),
            'rental_price_month': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Цена аренды на месяц',
                'min': 0,
                'step': '0.01'
            }),
            'rental_price_3months': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Цена аренды на 3 месяца',
                'min': 0,
                'step': '0.01'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Описание книги'
            }),
            'cover_image': forms.FileInput(attrs={
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            })
        }
        labels = {
            'title': 'Название',
            'author': 'Автор',
            'category': 'Категория',
            'year': 'Год написания',
            'price': 'Цена покупки (₽)',
            'rental_price_2weeks': 'Аренда на 2 недели (₽)',
            'rental_price_month': 'Аренда на месяц (₽)',
            'rental_price_3months': 'Аренда на 3 месяца (₽)',
            'description': 'Описание',
            'cover_image': 'Обложка книги',
            'status': 'Статус'
        }
    
    def clean_year(self):
        year = self.cleaned_data.get('year')
        if year < 1000 or year > 2026:
            raise forms.ValidationError('Год должен быть между 1000 и 2026')
        return year
    
    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price < 0:
            raise forms.ValidationError('Цена не может быть отрицательной')
        return price
    
    def clean(self):
        cleaned_data = super().clean()
        rental_2weeks = cleaned_data.get('rental_price_2weeks')
        rental_month = cleaned_data.get('rental_price_month')
        rental_3months = cleaned_data.get('rental_price_3months')
        
        if rental_2weeks and rental_month and rental_2weeks > rental_month:
            raise forms.ValidationError(
                'Цена аренды на 2 недели не может быть больше цены за месяц'
            )
        
        if rental_month and rental_3months and rental_month > rental_3months:
            raise forms.ValidationError(
                'Цена аренды на месяц не может быть больше цены за 3 месяца'
            )
        
        return cleaned_data


class BookSearchForm(forms.Form):
    
    SORT_CHOICES = [
        ('title', 'По названию (А-Я)'),
        ('-title', 'По названию (Я-А)'),
        ('author', 'По автору (А-Я)'),
        ('-author', 'По автору (Я-А)'),
        ('year', 'По году (возрастание)'),
        ('-year', 'По году (убывание)'),
        ('price', 'По цене (возрастание)'),
        ('-price', 'По цене (убывание)'),
        ('-created_at', 'По новизне'),
    ]
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label='Все категории',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    author = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по автору'
        })
    )
    
    year_from = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Год от'
        })
    )
    
    year_to = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Год до'
        })
    )
    
    sort_by = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial='-created_at',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    search_query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по названию...'
        })
    )


class BulkReminderForm(forms.Form):
    recipients = forms.CharField(widget=forms.Textarea, label="Список email-адресов (через запятую)")
    message = forms.CharField(widget=forms.Textarea, label="Текст напоминания")
    send_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), label="Дата отправки")

class RentalForm(forms.Form):
    
    DURATION_CHOICES = [
        ('2weeks', '2 недели'),
        ('1month', '1 месяц'),
        ('3months', '3 месяца'),
    ]
    
    duration = forms.ChoiceField(
        choices=DURATION_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        }),
        label='Выберите срок аренды'
    )
    
    agree_terms = forms.BooleanField(
        required=True,
        label='Я согласен с условиями аренды',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

class RentalManagementForm(forms.ModelForm):
    class Meta:
        model = Rental
        fields = ['book', 'user', 'start_date', 'end_date']
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }


class ExtendRentalForm(forms.Form):
    
    DURATION_CHOICES = [
        ('2weeks', 'Продлить на 2 недели'),
        ('1month', 'Продлить на 1 месяц'),
        ('3months', 'Продлить на 3 месяца'),
    ]
    
    duration = forms.ChoiceField(
        choices=DURATION_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        }),
        label='Выберите срок продления'
    )


class CategoryForm(forms.ModelForm):
    
    class Meta:
        model = Category
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название категории'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание категории'
            })
        }
        labels = {
            'name': 'Название',
            'description': 'Описание'
        }