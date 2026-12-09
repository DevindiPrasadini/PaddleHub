from django import forms
from .models import Enquiry

class EnquiryForm(forms.ModelForm):

    class Meta:
        model = Enquiry
        fields = ['name', 'email', 'subject', 'message']

        widgets = {
            'name' : forms.TextInput(attrs={
                'placeholder' : 'Your full name'
            }),
            'email' : forms.EmailInput(attrs={
                'placeholder' : 'Your email address'
            }),
            'message' : forms.Textarea(attrs={
                'placeholder' : 'Write your enquiry here...',
                'rows' : 5
            }),
        }