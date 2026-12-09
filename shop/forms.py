
from django import forms
from .models import Enquiry, TrialBooking


class EnquiryForm(forms.ModelForm):

    class Meta:
        model = Enquiry
        fields = ['name', 'email', 'subject', 'message']

        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'Your full name'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'Your email address'
            }),
            'subject': forms.TextInput(attrs={
                'placeholder': 'Enquiry subject'
            }),
            'message': forms.Textarea(attrs={
                'placeholder': 'Write your enquiry here...',
                'rows': 5
            }),
        }


class TrialBookingForm(forms.ModelForm):

    class Meta:
        model = TrialBooking
        fields = [
            'customer_name',
            'email',
            'phone',
            'product',
            'booking_date',
            'participants',
            'message'
        ]

        widgets = {
            'customer_name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Your email address'}),
            'phone': forms.TextInput(attrs={'placeholder': 'Your phone number'}),
            'booking_date': forms.DateInput(attrs={'type': 'date'}),
            'participants': forms.NumberInput(attrs={'min': 1, 'max': 10}),
            'message': forms.Textarea(attrs={
                'placeholder': 'Additional information (optional)',
                'rows': 4
            }),
        }

    def clean_participants(self):
        participants = self.cleaned_data.get('participants')

        if participants is None or participants < 1 or participants > 10:
            raise forms.ValidationError(
                "The number of participants must be between 1 and 10."
            )

        return participants



