from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Field, Submit

from .models import ContactMessage, NewsletterSubscriber


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ('name', 'email', 'subject', 'message')
        widgets = {
            'message': forms.Textarea(attrs={'rows': 6, 'placeholder': 'Your message...'}),
            'name': forms.TextInput(attrs={'placeholder': 'Your full name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'your@email.com'}),
            'subject': forms.TextInput(attrs={'placeholder': 'What is this about?'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            Field('name', css_class='mb-3'),
            Field('email', css_class='mb-3'),
            Field('subject', css_class='mb-3'),
            Field('message', css_class='mb-3'),
            Submit('submit', 'Send Message', css_class='btn btn-primary px-5'),
        )


class NewsletterForm(forms.Form):
    """Minimal form used for newsletter subscription validation."""
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'your@email.com',
            'class': 'form-control',
            'aria-label': 'Email address for newsletter',
        })
    )

    def clean_email(self):
        return self.cleaned_data['email'].lower().strip()
