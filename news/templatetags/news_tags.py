from django import template
from django.db.models import Count, Q
from django.utils import timezone

from news.models import Article, Category, Notification

register = template.Library()


# ── Dict/permission filters ──────────────────────────────────────

@register.filter(name='get_item')
def get_item(dictionary, key):
    if isinstance(dictionary, dict):
        return dictionary.get(key, 0)
    return 0


@register.filter(name='can_edit')
def can_edit(article, user):
    return article.can_be_edited_by(user)


@register.filter(name='can_delete')
def can_delete(article, user):
    return article.can_be_deleted_by(user)


@register.filter(name='can_submit')
def can_submit(article, user):
    return article.can_be_submitted_by(user)


# ── Sidebar / notification badges ────────────────────────────────

@register.simple_tag(takes_context=True)
def unread_notifications(context):
    request = context.get('request')
    if request and request.user.is_authenticated:
        return Notification.objects.filter(recipient=request.user, is_read=False).count()
    return 0


@register.simple_tag(takes_context=True)
def pending_review_count(context):
    request = context.get('request')
    if request and request.user.is_authenticated and request.user.can_publish:
        return Article.objects.filter(status=Article.Status.PENDING_REVIEW).count()
    return 0


# ── Public page data ─────────────────────────────────────────────

@register.simple_tag
def get_categories():
    return Category.objects.filter(is_active=True).annotate(
        pub_count=Count('articles', filter=Q(articles__status='published'))
    )


@register.simple_tag
def get_featured_articles(count=3):
    return (Article.objects
            .filter(status=Article.Status.PUBLISHED, is_featured=True,
                    publish_date__lte=timezone.now())
            .select_related('author', 'category')
            .order_by('-publish_date')[:count])


@register.simple_tag
def get_latest_articles(count=6):
    return (Article.objects
            .filter(status=Article.Status.PUBLISHED, publish_date__lte=timezone.now())
            .select_related('author', 'category')
            .order_by('-publish_date')[:count])


# ── Status helpers ───────────────────────────────────────────────

@register.filter
def status_colour(status_value):
    """Return Bootstrap colour name for a status string."""
    return {
        'draft':          'secondary',
        'pending_review': 'warning',
        'approved':       'success',
        'published':      'primary',
        'rejected':       'danger',
        'archived':       'dark',
    }.get(status_value, 'secondary')


@register.filter
def status_icon(status_value):
    return {
        'draft':          'bi-file-earmark',
        'pending_review': 'bi-hourglass-split',
        'approved':       'bi-check-circle',
        'published':      'bi-globe',
        'rejected':       'bi-x-circle',
        'archived':       'bi-archive',
    }.get(status_value, 'bi-circle')


@register.simple_tag
def time_greeting():
    """Returns 'morning', 'afternoon', or 'evening' based on server time."""
    from django.utils import timezone as tz
    hour = tz.localtime(tz.now()).hour
    if hour < 12:
        return 'morning'
    elif hour < 17:
        return 'afternoon'
    return 'evening'


@register.filter
def status_label(status_value):
    """Human-friendly label without underscores."""
    return {
        'draft':          'Draft',
        'pending_review': 'Pending Review',
        'approved':       'Approved',
        'published':      'Published',
        'rejected':       'Rejected',
        'archived':       'Archived',
    }.get(status_value, status_value.replace('_', ' ').title())


@register.simple_tag
def get_trending_articles(count=5):
    """Articles with the most views in the last 7 days (approximated by views_count)."""
    from django.utils import timezone as tz
    from datetime import timedelta
    return (Article.objects
            .filter(
                status=Article.Status.PUBLISHED,
                publish_date__lte=tz.now(),
                publish_date__gte=tz.now() - timedelta(days=7),
            )
            .order_by('-views_count')[:count])


@register.simple_tag
def get_breaking_articles(count=5):
    """Latest breaking news articles."""
    from django.utils import timezone as tz
    return (Article.objects
            .filter(
                status=Article.Status.PUBLISHED,
                is_breaking=True,
                publish_date__lte=tz.now(),
            )
            .select_related('category')
            .order_by('-publish_date')[:count])


@register.simple_tag
def get_popular_tags(count=15):
    """Tags with the most published articles."""
    from taggit.models import Tag
    from django.db.models import Count
    return (Tag.objects
            .filter(article__status='published')
            .annotate(article_count=Count('article'))
            .order_by('-article_count')[:count])


@register.simple_tag
def get_latest_by_category(category_slug, count=3):
    """Latest published articles for a specific category."""
    from django.utils import timezone as tz
    return (Article.objects
            .filter(
                status=Article.Status.PUBLISHED,
                category__slug=category_slug,
                publish_date__lte=tz.now(),
            )
            .select_related('author', 'category')
            .order_by('-publish_date')[:count])
