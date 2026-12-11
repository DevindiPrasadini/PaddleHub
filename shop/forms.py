
from django import forms
from .models import Enquiry, TrialBooking



from django import forms
from .models import Enquiry, TrialBooking, Product


class EnquiryForm(forms.ModelForm):

    name = forms.CharField(
        required=True,
        error_messages={
            'required': 'Please enter your name.'
        },
        widget=forms.TextInput(attrs={
            'placeholder': 'Your full name',
            'required': 'required'
        })
    )

    email = forms.EmailField(
        required=True,
        error_messages={
            'required': 'Please enter your email address.',
            'invalid': 'Please enter a valid email address.'
        },
        widget=forms.EmailInput(attrs={
            'placeholder': 'Your email address',
            'required': 'required'
        })
    )

    class Meta:
        model = Enquiry
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'subject': forms.TextInput(attrs={
                'placeholder': 'Enquiry subject'
            }),
            'message': forms.Textarea(attrs={
                'placeholder': 'Write your message...'
            }),
        }


class ProductAdminForm(forms.ModelForm):

    class Meta:
        model = Product
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()

        construction_type = cleaned_data.get('construction_type')
        other_construction_type = cleaned_data.get(
            'other_construction_type'
        )

        if construction_type == 'Other' and not (
            other_construction_type or ''
        ).strip():
            self.add_error(
                'other_construction_type',
                'Please enter the construction type.'
            )

        if construction_type != 'Other':
            cleaned_data['other_construction_type'] = ''

        return cleaned_data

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



