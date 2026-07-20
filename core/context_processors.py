"""
core/context_processors.py
──────────────────────────
Injects site-wide SEO and branding variables into every template context.
All values pull from settings (configured via .env).
"""
from django.conf import settings


def seo_settings(request):
    """
    Provides SEO and site-identity variables to all templates:
      - site_name        → used in og:site_name, <title> suffix, JSON-LD
      - site_domain      → used for absolute URLs in OG images, JSON-LD
      - site_description → default meta description and OG description
      - site_twitter     → Twitter @handle for twitter:site / twitter:creator
      - ga_id            → Google Analytics 4 Measurement ID (empty = disabled)
    """
    return {
        'site_name':        getattr(settings, 'SITE_NAME',        'Verse News'),
        'site_domain':      getattr(settings, 'SITE_DOMAIN',      'versenews.com'),
        'site_description': getattr(settings, 'SITE_DESCRIPTION', 'Independent journalism.'),
        'site_twitter':     getattr(settings, 'SITE_TWITTER',     '@VerseNews'),
        'ga_id':            getattr(settings, 'GOOGLE_ANALYTICS_ID', ''),
    }
