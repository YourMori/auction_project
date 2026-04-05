from django import forms
from django.utils import timezone
from .models import Auction
from .models import Comment

class AuctionForm(forms.ModelForm):
  class Meta:
    model = Auction
    fields = ['title', 'description', 'start_price', 'end_time', 'image']
    widgets = {
        'end_time': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
    }

  def clean_end_time(self):
    end_time = self.cleaned_data['end_time']
    if end_time <= timezone.now():
      raise forms.ValidationError("Дата окончания должна быть в будущем.")
    return end_time


class CommentForm(forms.ModelForm):
  class Meta:
    model = Comment
    fields = ['text']
    widgets = {
      'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Оставьте комментарий...'}),
    }


class DepositForm(forms.Form):
  amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)