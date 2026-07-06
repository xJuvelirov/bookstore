from django import forms

class StarRatingWidget(forms.Widget):
    
    template_name = 'widgets/star_rating.html'
    
    def __init__(self, attrs=None, max_rating=5):
        super().__init__(attrs)
        self.max_rating = max_rating
    
    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['max_rating'] = self.max_rating
        context['stars'] = range(1, self.max_rating + 1)
        return context


class PriceRangeWidget(forms.MultiWidget):
    
    def __init__(self, attrs=None):
        widgets = [
            forms.NumberInput(attrs={'placeholder': 'От', 'class': 'form-control'}),
            forms.NumberInput(attrs={'placeholder': 'До', 'class': 'form-control'})
        ]
        super().__init__(widgets, attrs)
    
    def decompress(self, value):
        if value:
            return [value[0], value[1]]
        return [None, None]


class YearRangeWidget(forms.MultiWidget):
    
    def __init__(self, attrs=None):
        widgets = [
            forms.NumberInput(attrs={
                'placeholder': 'Год от',
                'class': 'form-control',
                'min': 1000,
                'max': 2026
            }),
            forms.NumberInput(attrs={
                'placeholder': 'Год до',
                'class': 'form-control',
                'min': 1000,
                'max': 2026
            })
        ]
        super().__init__(widgets, attrs)
    
    def decompress(self, value):
        if value:
            return [value[0], value[1]]
        return [None, None]