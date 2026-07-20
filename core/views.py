from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .forms import ContactForm, NewsletterForm
from .models import NewsletterSubscriber


def home_view(request):
    categories_list = [
        {'name': 'Politics',    'icon': 'bi-building-fill'},
        {'name': 'Technology',  'icon': 'bi-cpu-fill'},
        {'name': 'Business',    'icon': 'bi-briefcase-fill'},
        {'name': 'Science',     'icon': 'bi-flask-fill'},
        {'name': 'Culture',     'icon': 'bi-music-note-beamed'},
        {'name': 'Sports',      'icon': 'bi-trophy-fill'},
    ]
    return render(request, 'core/home.html', {
        'title': 'Verse News – Stories Worth Telling',
        'categories_list': categories_list,
    })


def about_view(request):
    team = [
        {'name': 'Sarah Mitchell',   'title': 'Editor-in-Chief',        'initials': 'SM'},
        {'name': 'James Okafor',     'title': 'Senior News Editor',      'initials': 'JO'},
        {'name': 'Priya Sharma',     'title': 'Tech Correspondent',      'initials': 'PS'},
        {'name': 'Carlos Mendez',    'title': 'Politics Reporter',       'initials': 'CM'},
    ]
    return render(request, 'core/about.html', {'title': 'About – Verse News', 'team': team})


def contact_view(request):
    form = ContactForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            'Thank you for reaching out! We\'ll get back to you within 24 hours.'
        )
        return redirect('core:contact')

    return render(request, 'core/contact.html', {'form': form, 'title': 'Contact – Verse News'})


@require_POST
def newsletter_subscribe(request):
    """
    AJAX / form-POST endpoint for newsletter sign-up.
    Accepts both regular form POST and JSON body.
    Returns JSON response for AJAX callers; redirects for plain POST.
    """
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    form = NewsletterForm(request.POST)

    if form.is_valid():
        email = form.cleaned_data['email']
        subscriber, created = NewsletterSubscriber.objects.get_or_create(
            email=email,
            defaults={'is_active': True},
        )
        if not created and not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=['is_active'])

        if is_ajax:
            return JsonResponse({'success': True, 'message': 'You\'re subscribed!'})
        messages.success(request, 'You\'re subscribed! Welcome to Verse News.')
        return redirect(request.META.get('HTTP_REFERER', 'core:home'))

    if is_ajax:
        return JsonResponse({'success': False, 'message': 'Please enter a valid email address.'}, status=400)
    messages.error(request, 'Please enter a valid email address.')
    return redirect(request.META.get('HTTP_REFERER', 'core:home'))


# ── Custom error handlers ──────────────────────────────────────────

def error_404(request, exception=None):
    return render(request, '404.html', status=404)


def error_500(request):
    return render(request, '500.html', status=500)
