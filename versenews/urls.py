from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.views.generic import TemplateView

from news.sitemaps import ArticleSitemap, CategorySitemap, StaticSitemap
from news.google_news_sitemap import google_news_sitemap
from news.feeds import LatestArticlesFeed, LatestArticlesAtom, CategoryFeed

# ── Sitemap registry ──────────────────────────────────────────────
sitemaps = {
    'articles':   ArticleSitemap,
    'categories': CategorySitemap,
    'static':     StaticSitemap,
}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls', namespace='accounts')),
    path('news/', include('news.urls', namespace='news')),
    path('ckeditor5/', include('django_ckeditor_5.urls')),

    # ── SEO ───────────────────────────────────────────────────────
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps},
         name='django.contrib.sitemaps.views.sitemap'),
    path('news-sitemap.xml', google_news_sitemap, name='google_news_sitemap'),
    path('robots.txt', TemplateView.as_view(
        template_name='robots.txt',
        content_type='text/plain',
    ), name='robots_txt'),

    # ── RSS / Atom Feeds ──────────────────────────────────────────
    path('feeds/rss/',              LatestArticlesFeed(), name='feed_rss'),
    path('feeds/atom/',             LatestArticlesAtom(), name='feed_atom'),
    path('feeds/category/<slug:slug>/', CategoryFeed(),  name='feed_category'),

    path('', include('core.urls', namespace='core')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Custom error handlers
handler404 = 'core.views.error_404'
handler500 = 'core.views.error_500'

# Custom admin site header
admin.site.site_header = 'Verse News Administration'
admin.site.site_title  = 'Verse News Admin'
admin.site.index_title = 'Welcome to Verse News Admin'
