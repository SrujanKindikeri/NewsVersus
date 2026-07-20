"""
news/sitemaps.py  –  XML Sitemaps for Verse News
Includes:
  ArticleSitemap   – all published articles (Google News + standard)
  CategorySitemap  – active category pages
  StaticSitemap    – home, about, contact, article list, search
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone

from .models import Article, Category


class ArticleSitemap(Sitemap):
    """
    Standard sitemap for all published articles.
    Priority scales with recency; breaking/featured articles get a boost.
    """
    protocol = 'https'
    i18n     = False

    def items(self):
        return (
            Article.objects
            .filter(status=Article.Status.PUBLISHED, publish_date__lte=timezone.now())
            .select_related('author', 'category')
            .order_by('-publish_date')
        )

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return obj.get_absolute_url()

    def priority(self, obj):
        # Featured / breaking get highest priority
        if obj.is_breaking or obj.is_featured:
            return 1.0
        # Recent articles (within 7 days) get high priority
        if obj.publish_date and (timezone.now() - obj.publish_date).days <= 7:
            return 0.9
        # Within 30 days
        if obj.publish_date and (timezone.now() - obj.publish_date).days <= 30:
            return 0.7
        return 0.5

    def changefreq(self, obj):
        if obj.publish_date and (timezone.now() - obj.publish_date).days <= 7:
            return 'daily'
        return 'weekly'


class CategorySitemap(Sitemap):
    """Sitemap for all active category pages."""
    protocol  = 'https'
    changefreq = 'daily'
    priority   = 0.8

    def items(self):
        return Category.objects.filter(is_active=True).order_by('name')

    def lastmod(self, obj):
        # Last time an article in this category was published
        latest = (
            Article.objects
            .filter(category=obj, status=Article.Status.PUBLISHED)
            .order_by('-updated_at')
            .values_list('updated_at', flat=True)
            .first()
        )
        return latest

    def location(self, obj):
        return obj.get_absolute_url()


class StaticSitemap(Sitemap):
    """Sitemap for static/non-model pages."""
    protocol  = 'https'
    changefreq = 'weekly'
    priority   = 0.6

    # (url_name, priority_override)
    _pages = [
        ('core:home',          1.0),
        ('news:article_list',  0.9),
        ('news:search',        0.5),
        ('core:about',         0.4),
        ('core:contact',       0.3),
    ]

    def items(self):
        return self._pages

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]
