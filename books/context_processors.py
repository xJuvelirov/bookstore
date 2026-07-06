from datetime import datetime
from django.utils import timezone

def global_context(request):
    context = {
        'now': datetime.now(),
        'site_name': 'BookStore',
    }
    
    if request.user.is_authenticated:
        from books.models import Rental
        
        context['active_rentals_count'] = Rental.objects.filter(
            user=request.user,
            is_returned=False,
            end_date__gte=timezone.now()
        ).count()
        
        context['overdue_rentals_count'] = Rental.objects.filter(
            user=request.user,
            is_returned=False,
            end_date__lt=timezone.now()
        ).count()
        
        context['reminders_count'] = Rental.objects.filter(
            user=request.user,
            is_returned=False,
            reminder_sent=True
        ).count()
        
        context['user_reminders'] = Rental.objects.filter(
            user=request.user,
            is_returned=False,
            reminder_sent=True
        ).select_related('book').order_by('end_date')
    
    return context