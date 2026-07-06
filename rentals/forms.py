from django import forms
from books.models import Rental


class RentalManagementForm(forms.ModelForm):
    
    class Meta:
        model = Rental
        fields = ['user', 'book', 'duration', 'is_returned']
        widgets = {
            'user': forms.Select(attrs={
                'class': 'form-select'
            }),
            'book': forms.Select(attrs={
                'class': 'form-select'
            }),
            'duration': forms.Select(attrs={
                'class': 'form-select'
            }),
            'is_returned': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }
        labels = {
            'user': 'Пользователь',
            'book': 'Книга',
            'duration': 'Срок аренды',
            'is_returned': 'Возвращена'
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
        initial='Уважаемый {username}!\n\nСрок аренды книги "{book_title}" истекает {end_date}.\nПожалуйста, верните книгу или продлите аренду.\n\nС уважением, BookStore'
    )
    
    send_test = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Отправить тестовое письмо администратору',
        help_text='Рекомендуется сначала проверить шаблон'
    )