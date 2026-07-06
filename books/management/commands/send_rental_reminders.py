from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
from books.models import Rental


class Command(BaseCommand):
    help = 'Автоматическая отправка напоминаний об окончании аренды книг'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=3,
            help='Отправить напоминания за N дней до окончания (по умолчанию 3)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Тестовый запуск без реальной отправки'
        )
    
    def handle(self, *args, **options):
        days_before = options['days']
        dry_run = options['dry_run']
        
        target_date = timezone.now() + timedelta(days=days_before)
        
        upcoming_rentals = Rental.objects.filter(
            is_returned=False,
            reminder_sent=False,
            end_date__lte=target_date,
            end_date__gte=timezone.now()
        ).select_related('user', 'book')
        
        total = upcoming_rentals.count()
        
        if total == 0:
            self.stdout.write(self.style.SUCCESS('Нет аренд, требующих напоминания.'))
            return
        
        self.stdout.write(f'Найдено {total} аренд для напоминания:')
        
        sent_count = 0
        error_count = 0
        
        for rental in upcoming_rentals:
            subject = f'[SynergyStore] Напоминание о возврате книги'
            message = (
                f'Уважаемый {rental.user.username}!\n\n'
                f'Срок аренды книги "{rental.book.title}" истекает '
                f'{rental.end_date.strftime("%d.%m.%Y")}.\n\n'
                f'Пожалуйста, верните книгу или продлите аренду '
                f'в личном кабинете на сайте.\n\n'
                f'С уважением,\nSynergyStore'
            )
            
            if dry_run:
                self.stdout.write(
                    f'  [DRY RUN] Напоминание для {rental.user.username} '
                    f'({rental.user.email}) - книга: {rental.book.title}'
                )
                sent_count += 1
            else:
                try:
                    send_mail(
                        subject,
                        message,
                        settings.DEFAULT_FROM_EMAIL,
                        [rental.user.email],
                        fail_silently=False,
                    )
                    
                    rental.reminder_sent = True
                    rental.save()
                    
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  ✓ Напоминание отправлено: {rental.user.username} '
                            f'({rental.user.email}) - {rental.book.title}'
                        )
                    )
                    sent_count += 1
                    
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(
                            f'  ✗ Ошибка отправки для {rental.user.username}: {str(e)}'
                        )
                    )
                    error_count += 1
        
        self.stdout.write('')
        self.stdout.write(f'Успешно отправлено: {sent_count}')
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f'Ошибок: {error_count}'))
        self.stdout.write(self.style.SUCCESS('Готово!'))