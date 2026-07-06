from django import forms
from books.models import Rental, Book, Category


class RentalManagementForm(forms.ModelForm):
    
    class Meta:
        model = Rental
        fields = ['user', 'book', 'duration', 'start_date', 'end_date', 'is_returned', 'reminder_sent']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'book': forms.Select(attrs={'class': 'form-select'}),
            'duration': forms.Select(attrs={'class': 'form-select'}),
            'start_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'end_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'is_returned': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'reminder_sent': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'user': 'Пользователь',
            'book': 'Книга',
            'duration': 'Срок аренды',
            'start_date': 'Дата начала',
            'end_date': 'Дата окончания',
            'is_returned': 'Возвращена',
            'reminder_sent': 'Напоминание отправлено',
        }


class BulkReminderForm(forms.Form):
    
    days_before = forms.IntegerField(
        initial=3,
        min_value=1,
        max_value=30,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 1,
            'max': 30
        }),
        label='Отправить напоминание за N дней до окончания'
    )
    
    subject = forms.CharField(
        initial='Напоминание о возврате книги',
        widget=forms.TextInput(attrs={
            'class': 'form-control'
        }),
        label='Тема письма'
    )
    
    message_template = forms.CharField(
    widget=forms.Textarea(attrs={
        'class': 'form-control',
        'rows': 5
    }),
    label='Шаблон сообщения',
    help_text='Используйте {username}, {book_title}, {end_date} для подстановки',
    initial='Уважаемый {username}!\n\n'
           'Срок аренды книги "{book_title}" истекает {end_date}.\n'
           'Пожалуйста, верните книгу или продлите аренду.\n\n'
           'С уважением, SynergyStore'
)
    
    send_test = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Отправить тестовое письмо администратору',
        help_text='Рекомендуется сначала проверить шаблон'
    )


class AdminBookFilterForm(forms.Form):
    
    STATUS_CHOICES = [
        ('', 'Все статусы'),
        ('available', 'Доступна'),
        ('rented', 'Арендована'),
        ('sold', 'Продана'),
        ('unavailable', 'Недоступна'),
    ]
    
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label='Все категории',
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по названию или автору'
        })
    )