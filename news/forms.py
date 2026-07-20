from django import forms
from django.forms import inlineformset_factory
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Field, Submit, Div, HTML, Row, Column

from .models import Article, ArticleImage, Category


class ArticleForm(forms.ModelForm):
    """Create / edit form for articles. Status is controlled separately."""

    class Meta:
        model  = Article
        fields = [
            'title', 'subtitle', 'excerpt', 'body',
            'category', 'tags',
            'featured_image', 'featured_image_caption', 'featured_image_credit',
            'is_breaking', 'is_featured', 'allow_comments',
            'publish_date',
        ]
        widgets = {
            'subtitle':    forms.TextInput(attrs={'placeholder': 'Optional sub-headline'}),
            'excerpt':     forms.Textarea(attrs={'rows': 3, 'placeholder': 'Short summary for listings…'}),
            'publish_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'featured_image_caption': forms.TextInput(attrs={'placeholder': 'Caption for featured image'}),
            'featured_image_credit':  forms.TextInput(attrs={'placeholder': 'e.g. © Reuters / Jane Doe'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields['tags'].help_text = 'Comma-separated tags'
        self.fields['publish_date'].input_formats = ['%Y-%m-%dT%H:%M']

        # Restrict category choices to active ones only
        self.fields['category'].queryset = Category.objects.filter(is_active=True)

        # Non-editors cannot set is_featured
        if user and user.role not in ('admin', 'editor'):
            self.fields.pop('is_featured', None)

        # Apply Bootstrap classes to all text/select widgets
        for field_name, field in self.fields.items():
            if hasattr(field.widget, 'attrs'):
                widget_type = field.widget.__class__.__name__
                if widget_type in ('TextInput', 'EmailInput', 'DateTimeInput', 'NumberInput', 'URLInput'):
                    field.widget.attrs.setdefault('class', 'form-control')
                elif widget_type == 'Textarea':
                    field.widget.attrs.setdefault('class', 'form-control')
                elif widget_type in ('Select', 'SelectMultiple'):
                    field.widget.attrs.setdefault('class', 'form-select')
                elif widget_type == 'CheckboxInput':
                    field.widget.attrs.setdefault('class', 'form-check-input')

        self.helper = FormHelper()
        self.helper.form_tag = False

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 10:
            raise forms.ValidationError('Title must be at least 10 characters.')
        return title

    def clean_excerpt(self):
        excerpt = self.cleaned_data['excerpt'].strip()
        if len(excerpt) < 30:
            raise forms.ValidationError('Excerpt must be at least 30 characters.')
        return excerpt


class ArticleReviewForm(forms.ModelForm):
    """Kept for Django admin use. In the newsroom UI decisions go via POST params."""

    class Meta:
        model  = Article
        fields = ['status', 'rejection_reason', 'editor_note']
        widgets = {
            'rejection_reason': forms.Textarea(attrs={'rows': 3, 'class': 'form-control',
                'placeholder': 'Required when rejecting…'}),
            'editor_note': forms.Textarea(attrs={'rows': 2, 'class': 'form-control',
                'placeholder': 'Private note to author (optional)'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].choices = [
            (Article.Status.APPROVED,  'Approve'),
            (Article.Status.REJECTED,  'Reject'),
            (Article.Status.PUBLISHED, 'Publish directly'),
        ]
        self.fields['status'].widget.attrs['class'] = 'form-select'

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('status') == Article.Status.REJECTED and not cleaned.get('rejection_reason'):
            raise forms.ValidationError('A rejection reason is required.')
        return cleaned


# ── Gallery inline formset ──────────────────────────────────
class ArticleImageForm(forms.ModelForm):
    class Meta:
        model  = ArticleImage
        fields = ['image', 'caption', 'credit', 'order']
        widgets = {
            'caption': forms.TextInput(attrs={'placeholder': 'Caption (optional)', 'class': 'form-control form-control-sm'}),
            'credit':  forms.TextInput(attrs={'placeholder': 'Credit (optional)', 'class': 'form-control form-control-sm'}),
            'order':   forms.NumberInput(attrs={'min': 0, 'style': 'width:70px', 'class': 'form-control form-control-sm'}),
        }


ArticleImageFormSet = inlineformset_factory(
    Article,
    ArticleImage,
    form=ArticleImageForm,
    extra=3,
    max_num=20,
    can_delete=True,
)


class ArticleSearchForm(forms.Form):
    q        = forms.CharField(required=False, widget=forms.TextInput(
                   attrs={'placeholder': 'Search articles…', 'class': 'form-control'}))
    category = forms.ModelChoiceField(
                   queryset=Category.objects.filter(is_active=True),
                   required=False, empty_label='All Categories')
    tag      = forms.CharField(required=False, widget=forms.HiddenInput())
