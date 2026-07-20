"""
news/feeds.py  –  RSS & Atom feeds for Verse News
Provides:
  LatestArticlesFeed   – RSS 2.0  at /feeds/rss/
  LatestArticlesAtom   – Atom 1.0 at /feeds/atom/
  CategoryFeed         – RSS per-category at /feeds/category/<slug>/
"""
from django.contrib.syndication.views import Feed
from django.utils.feedgenerator import Atom1Feed
from django.urls import reverse
from django.utils import timezone
from django.conf import settings

from .models import Article, Category


class LatestArticlesFeed(Feed):
    """RSS 2.0 feed – latest 20 published articles."""

    title       = getattr(settings, 'SITE_NAME', 'Verse News')
    description = getattr(settings, 'SITE_DESCRIPTION',
                          'Independent journalism covering politics, technology, culture and more.')
    feed_copyright = f'© {timezone.now().year} Verse News'

    def link(self):
        return reverse('news:article_list')

    def items(self):
        return (
            Article.objects
            .filter(status=Article.Status.PUBLISHED, publish_date__lte=timezone.now())
            .select_related('author', 'category')
            .prefetch_related('tags')
            .order_by('-publish_date')[:20]
        )

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_link(self, item):
        return item.get_absolute_url()

    def item_pubdate(self, item):
        return item.publish_date

    def item_updateddate(self, item):
        return item.updated_at

    def item_author_name(self, item):
        return item.author.get_full_name() or item.author.username

    def item_categories(self, item):
        tags = [t.name for t in item.tags.all()]
        return [item.category.name] + tags

    def item_enclosure_url(self, item):
        if item.featured_image:
            site_domain = getattr(settings, 'SITE_DOMAIN', 'versenews.com')
            return f'https://{site_domain}{item.featured_image.url}'
        return None

    def item_enclosure_length(self, item):
        if item.featured_image:
            try:
                return item.featured_image.size
            except Exception:
                return 0
        return None

    def item_enclosure_mime_type(self, item):
        if item.featured_image:
            name = item.featured_image.name.lower()
            if name.endswith('.png'):
                return 'image/png'
            if name.endswith('.gif'):
                return 'image/gif'
            if name.endswith('.webp'):
                return 'image/webp'
            return 'image/jpeg'
        return None


class LatestArticlesAtom(LatestArticlesFeed):
    """Atom 1.0 feed – same content as RSS, different format."""
    feed_type = Atom1Feed
    subtitle   = LatestArticlesFeed.description


class CategoryFeed(Feed):
    """RSS 2.0 feed filtered to a single category."""

    feed_copyright = f'© {timezone.now().year} Verse News'

    def get_object(self, request, slug):
        return Category.objects.get(slug=slug, is_active=True)

    def title(self, obj):
        site_name = getattr(settings, 'SITE_NAME', 'Verse News')
        return f'{obj.name} – {site_name}'

    def description(self, obj):
        return obj.description or f'Latest {obj.name} articles from Verse News.'

    def link(self, obj):
        return obj.get_absolute_url()

    def items(self, obj):
        return (
            Article.objects
            .filter(
                status=Article.Status.PUBLISHED,
                publish_date__lte=timezone.now(),
                category=obj,
            )
            .select_related('author', 'category')
            .prefetch_related('tags')
            .order_by('-publish_date')[:20]
        )

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.excerpt

    def item_link(self, item):
        return item.get_absolute_url()

    def item_pubdate(self, item):
        return item.publish_date

    def item_updateddate(self, item):
        return item.updated_at

    def item_author_name(self, item):
        return item.author.get_full_name() or item.author.username

    def item_categories(self, item):
        return [item.category.name] + [t.name for t in item.tags.all()]
