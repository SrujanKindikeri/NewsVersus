from django.urls import path
from . import views

app_name = 'news'

urlpatterns = [
    # ── Public listing & utilities ─────────────────────────────────
    path('',                               views.article_list,    name='article_list'),
    path('category/<slug:slug>/',          views.category_detail, name='category'),
    path('tag/<slug:tag_slug>/',           views.tag_detail,      name='tag'),

    # ── Newsroom (all newsroom/ paths MUST come before the article slug catch-all) ──
    path('newsroom/',                      views.dashboard,        name='dashboard'),
    path('newsroom/create/',               views.article_create,   name='article_create'),
    path('newsroom/notifications/',        views.notifications,    name='notifications'),
    path('newsroom/my/drafts/',            views.my_drafts,        name='my_drafts'),
    path('newsroom/my/pending/',           views.my_pending,       name='my_pending'),
    path('newsroom/my/approved/',          views.my_approved,      name='my_approved'),
    path('newsroom/my/published/',         views.my_published,     name='my_published'),
    path('newsroom/my/rejected/',          views.my_rejected,      name='my_rejected'),
    # Editor/Admin – all-articles status views
    path('newsroom/all/pending/',          views.all_pending,      name='all_pending'),
    path('newsroom/all/approved/',         views.all_approved,     name='all_approved'),
    path('newsroom/all/published/',        views.all_published,    name='all_published'),
    path('newsroom/all/rejected/',         views.all_rejected,     name='all_rejected'),
    path('newsroom/review/',               views.review_queue,     name='review_queue'),
    path('newsroom/review/<slug:slug>/',   views.article_review,   name='article_review'),
    path('newsroom/<slug:slug>/edit/',     views.article_edit,     name='article_edit'),
    path('newsroom/<slug:slug>/delete/',   views.article_delete,   name='article_delete'),
    path('newsroom/<slug:slug>/submit/',   views.article_submit,   name='article_submit'),
    path('newsroom/<slug:slug>/archive/',  views.article_archive,  name='article_archive'),

    # ── Public search & author pages ──────────────────────────────
    path('search/',                        views.search_page,      name='search'),
    path('author/<str:username>/',         views.author_page,      name='author'),

    # ── Analytics dashboard (editor/admin) ────────────────────────
    path('newsroom/analytics/',            views.analytics_dashboard, name='analytics'),

    # ── Public article detail – slug catch-all MUST be last ───────
    path('<slug:slug>/',                   views.article_detail,   name='article_detail'),
]
