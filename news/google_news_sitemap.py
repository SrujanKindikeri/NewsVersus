"""
news/google_news_sitemap.py  –  Google News XML Sitemap
Serves /news-sitemap.xml with articles published in the last 2 days.

Google News sitemap spec:
  https://developers.google.com/search/docs/crawling-indexing/sitemaps/news-sitemap
"""
from django.http import HttpResponse
from django.utils import timezone
from django.conf import settings
from datetime import timedelta

from .models import Article


def google_news_sitemap(request):
    """
    Renders a Google News-compliant sitemap XML.
    Only includes articles published within the last 48 hours,
    which is the Google News indexing window.
    """
    cutoff   = timezone.now() - timedelta(days=2)
    articles = (
        Article.objects
        .filter(
            status=Article.Status.PUBLISHED,
            publish_date__gte=cutoff,
            publish_date__lte=timezone.now(),
        )
        .select_related('author', 'category')
        .prefetch_related('tags')
        .order_by('-publish_date')[:1000]
    )

    site_domain = getattr(settings, 'SITE_DOMAIN', 'example.com')
    site_name   = getattr(settings, 'SITE_NAME',   'Verse News')
    base_url    = f'https://{site_domain}'

    xml_parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:news="http://www.google.com/schemas/sitemap-news/0.9"',
        '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]

    for article in articles:
        pub_date = article.publish_date.strftime('%Y-%m-%dT%H:%M:%S+00:00')
        abs_url  = base_url + article.get_absolute_url()
        title    = _escape_xml(article.title)
        pub_name = _escape_xml(site_name)

        # Keywords from tags (Google News accepts comma-separated keywords)
        tags         = ', '.join(t.name for t in article.tags.all()[:10])
        keywords_xml = (
            f'      <news:keywords>{_escape_xml(tags)}</news:keywords>\n'
            if tags else ''
        )

        entry = (
            f'  <url>\n'
            f'    <loc>{abs_url}</loc>\n'
            f'    <news:news>\n'
            f'      <news:publication>\n'
            f'        <news:name>{pub_name}</news:name>\n'
            f'        <news:language>en</news:language>\n'
            f'      </news:publication>\n'
            f'      <news:publication_date>{pub_date}</news:publication_date>\n'
            f'      <news:title>{title}</news:title>\n'
            f'{keywords_xml}'
            f'    </news:news>\n'
        )

        # Optional featured image block (image sitemap extension)
        if article.featured_image:
            img_url     = base_url + article.featured_image.url
            img_caption = _escape_xml(article.featured_image_caption or article.title)
            entry += (
                f'    <image:image>\n'
                f'      <image:loc>{img_url}</image:loc>\n'
                f'      <image:caption>{img_caption}</image:caption>\n'
                f'    </image:image>\n'
            )

        entry += '  </url>'
        xml_parts.append(entry)

    xml_parts.append('</urlset>')

    content = '\n'.join(xml_parts)
    return HttpResponse(content, content_type='application/xml; charset=utf-8')


def _escape_xml(text: str) -> str:
    """Escape the five reserved XML characters."""
    return (
        str(text)
        .replace('&',  '&amp;')
        .replace('<',  '&lt;')
        .replace('>',  '&gt;')
        .replace('"',  '&quot;')
        .replace("'",  '&apos;')
    )
