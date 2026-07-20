"""
news.views  –  Verse News newsroom
────────────────────────────────────
Role permissions summary
  Staff Reporter : create | edit own draft/rejected | submit for review
  Editor         : all above + review | approve | reject | publish
  Admin          : everything + delete any article
  Viewer         : public read-only
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, F
from django.http import Http404, JsonResponse
from django.utils import timezone
from taggit.models import Tag

from .models import Article, Category, ArticleImage, Notification, WorkflowEvent, ArticleDailyView
from .forms import ArticleForm, ArticleImageFormSet, ArticleSearchForm
from . import workflow


# ─────────────────────────────────────────────────────────────────
#  Access-control decorators
# ─────────────────────────────────────────────────────────────────

def _writer_required(fn):
    """Must be logged in + have a writing role."""
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.can_write:
            messages.error(request, 'Newsroom access requires a Reporter, Editor, or Admin role.')
            return redirect('core:home')
        return fn(request, *args, **kwargs)
    wrapped.__name__ = fn.__name__
    return wrapped


def _reviewer_required(fn):
    """Must be logged in + be an Editor or Admin."""
    @login_required
    def wrapped(request, *args, **kwargs):
        if not request.user.can_publish:
            messages.error(request, 'Editorial review requires an Editor or Admin role.')
            return redirect('news:dashboard')
        return fn(request, *args, **kwargs)
    wrapped.__name__ = fn.__name__
    return wrapped


# ─────────────────────────────────────────────────────────────────
#  Shared helpers
# ─────────────────────────────────────────────────────────────────

def _published_qs():
    """Base queryset for all public article pages."""
    return (
        Article.objects
        .filter(status=Article.Status.PUBLISHED, publish_date__lte=timezone.now())
        .select_related('author', 'category')
        .prefetch_related('tags')
    )


def _status_counts(base_qs):
    """Dict of {status_value: count} for a given queryset."""
    return {s.value: base_qs.filter(status=s.value).count() for s in Article.Status}


def _dashboard_extras(user):
    """
    Context injected into every dashboard view.
    status_counts here is always the author's own article counts
    (used by the sidebar nav badges). Views that show all-articles
    tables override status_counts in their own ctx dict.
    """
    author_counts = _status_counts(Article.objects.filter(author=user))
    return {
        'status_counts': author_counts,
        'pending_count': Article.objects.filter(status=Article.Status.PENDING_REVIEW).count()
                         if user.can_publish else 0,
        'unread_count':  Notification.objects.filter(recipient=user, is_read=False).count(),
    }


# ─────────────────────────────────────────────────────────────────
#  Public – article list
# ─────────────────────────────────────────────────────────────────

def article_list(request):
    form       = ArticleSearchForm(request.GET)
    qs         = _published_qs()
    page_title = 'Latest News'

    if form.is_valid():
        q   = form.cleaned_data.get('q')
        cat = form.cleaned_data.get('category')
        tag = form.cleaned_data.get('tag')
        if q:
            qs = qs.filter(
                Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(subtitle__icontains=q)
            )
            page_title = f'Search: "{q}"'
        if cat:
            qs = qs.filter(category=cat)
            page_title = cat.name
        if tag:
            qs = qs.filter(tags__slug=tag)
            page_title = f'#{tag}'

    categories = Category.objects.filter(is_active=True).annotate(
        pub_count=Count('articles', filter=Q(articles__status='published'))
    )
    paginator = Paginator(qs, 12)
    page_obj  = paginator.get_page(request.GET.get('page'))

    return render(request, 'news/article_list.html', {
        'title':      page_title,
        'page_obj':   page_obj,
        'form':       form,
        'categories': categories,
    })


# ─────────────────────────────────────────────────────────────────
#  Public – article detail
# ─────────────────────────────────────────────────────────────────

def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects
               .select_related('author', 'category', 'reviewed_by')
               .prefetch_related('tags', 'gallery_images'),
        slug=slug,
    )

    # Non-published: only author or editors/admins can preview
    if not article.is_published:
        if not request.user.is_authenticated:
            raise Http404
        if not (article.author == request.user or request.user.can_publish):
            raise Http404

    if article.is_published:
        article.increment_views()
        ArticleDailyView.record(article.pk)   # ← daily analytics tracking

    related = _published_qs().filter(category=article.category).exclude(pk=article.pk)[:4]

    return render(request, 'news/article_detail.html', {
        'title':   article.title,
        'article': article,
        'related': related,
    })


# ─────────────────────────────────────────────────────────────────
#  Public – category & tag pages
# ─────────────────────────────────────────────────────────────────

def category_detail(request, slug):
    category   = get_object_or_404(Category, slug=slug, is_active=True)
    qs         = _published_qs().filter(category=category)
    categories = Category.objects.filter(is_active=True).annotate(
        pub_count=Count('articles', filter=Q(articles__status='published'))
    )
    paginator = Paginator(qs, 12)
    page_obj  = paginator.get_page(request.GET.get('page'))
    return render(request, 'news/category_detail.html', {
        'title':      category.name,
        'category':   category,
        'page_obj':   page_obj,
        'categories': categories,
    })


def tag_detail(request, tag_slug):
    tag       = get_object_or_404(Tag, slug=tag_slug)
    qs        = _published_qs().filter(tags__slug=tag_slug)
    paginator = Paginator(qs, 12)
    page_obj  = paginator.get_page(request.GET.get('page'))
    return render(request, 'news/tag_detail.html', {
        'title':    f'#{tag.name}',
        'tag':      tag,
        'page_obj': page_obj,
    })


# ─────────────────────────────────────────────────────────────────
#  Newsroom – main dashboard
# ─────────────────────────────────────────────────────────────────

@_writer_required
def dashboard(request):
    user          = request.user
    status_filter = request.GET.get('status', '')

    # Editors/Admins see all articles; reporters see only their own
    if user.can_publish:
        base_qs = (Article.objects
                   .select_related('author', 'category')
                   .order_by('-updated_at'))
    else:
        base_qs = (Article.objects
                   .filter(author=user)
                   .select_related('category')
                   .order_by('-updated_at'))

    filtered_qs = base_qs.filter(status=status_filter) if status_filter else base_qs
    paginator   = Paginator(filtered_qs, 20)
    page_obj    = paginator.get_page(request.GET.get('page'))

    count_base   = Article.objects if user.can_publish else Article.objects.filter(author=user)
    status_counts = _status_counts(count_base)

    ctx = {
        'title':          'Newsroom',
        'page_obj':       page_obj,
        'status_filter':  status_filter,
        'status_choices': Article.Status.choices,
        'status_counts':  status_counts,
        'total_count':    count_base.count(),
    }
    ctx.update(_dashboard_extras(user))
    return render(request, 'news/dashboard/index.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Newsroom – filtered my-articles views
# ─────────────────────────────────────────────────────────────────

def _my_status_view(request, status_value, label):
    qs        = (Article.objects
                 .filter(author=request.user, status=status_value)
                 .select_related('category')
                 .order_by('-updated_at'))
    paginator = Paginator(qs, 20)
    page_obj  = paginator.get_page(request.GET.get('page'))
    count_base = Article.objects.filter(author=request.user)

    ctx = {
        'title':          label,
        'active_label':   label,
        'page_obj':       page_obj,
        'status_filter':  status_value,
        'status_choices': Article.Status.choices,
        'status_counts':  _status_counts(count_base),
        'total_count':    count_base.count(),
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/index.html', ctx)


@_writer_required
def my_drafts(request):
    return _my_status_view(request, Article.Status.DRAFT, 'Drafts')


@_writer_required
def my_pending(request):
    return _my_status_view(request, Article.Status.PENDING_REVIEW, 'Pending Review')


@_writer_required
def my_published(request):
    return _my_status_view(request, Article.Status.PUBLISHED, 'Published')


@_writer_required
def my_rejected(request):
    return _my_status_view(request, Article.Status.REJECTED, 'Rejected')


@_writer_required
def my_approved(request):
    return _my_status_view(request, Article.Status.APPROVED, 'Approved')


# ─────────────────────────────────────────────────────────────────
#  Newsroom – editor all-articles filtered views
# ─────────────────────────────────────────────────────────────────

def _all_status_view(request, status_value, label):
    """Editor/Admin view of all articles filtered by a given status."""
    qs = (Article.objects
          .filter(status=status_value)
          .select_related('author', 'category')
          .order_by('-updated_at'))
    paginator = Paginator(qs, 20)
    page_obj  = paginator.get_page(request.GET.get('page'))

    ctx = {
        'title':          label,
        'active_label':   label,
        'page_obj':       page_obj,
        'status_filter':  status_value,
        'status_choices': Article.Status.choices,
        'status_counts':  _status_counts(Article.objects),
        'total_count':    Article.objects.count(),
        'is_all_view':    True,
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/index.html', ctx)


@_reviewer_required
def all_pending(request):
    return _all_status_view(request, Article.Status.PENDING_REVIEW, 'All Pending Review')


@_reviewer_required
def all_approved(request):
    return _all_status_view(request, Article.Status.APPROVED, 'All Approved')


@_reviewer_required
def all_published(request):
    return _all_status_view(request, Article.Status.PUBLISHED, 'All Published')


@_reviewer_required
def all_rejected(request):
    return _all_status_view(request, Article.Status.REJECTED, 'All Rejected')


# ─────────────────────────────────────────────────────────────────
#  Newsroom – create article
# ─────────────────────────────────────────────────────────────────

@_writer_required
def article_create(request):
    form    = ArticleForm(request.POST or None, request.FILES or None, user=request.user)
    formset = ArticleImageFormSet(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        article        = form.save(commit=False)
        article.author = request.user
        _action        = request.POST.get('_action', 'save_draft')

        if _action == 'publish' and request.user.can_publish:
            article.status       = Article.Status.PUBLISHED
            article.reviewed_by  = request.user
            article.publish_date = article.publish_date or timezone.now()
        else:
            article.status = Article.Status.DRAFT

        article.save()
        form.save_m2m()
        formset.instance = article
        formset.save()

        # Workflow event + optional submit
        if _action == 'submit' and article.can_be_submitted_by(request.user):
            workflow.submit_for_review(article, request.user)
            messages.success(request, f'"{article.title}" submitted for editorial review.')
        else:
            WorkflowEvent.objects.create(
                article=article, actor=request.user,
                from_status='', to_status=article.status,
                note='Article created.',
            )
            messages.success(request, f'"{article.title}" saved as {article.get_status_display()}.')

        return redirect('news:article_edit', slug=article.slug)

    ctx = {'title': 'New Article', 'form': form, 'formset': formset, 'action': 'Create'}
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_form.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Newsroom – edit article
# ─────────────────────────────────────────────────────────────────

@_writer_required
def article_edit(request, slug):
    article = get_object_or_404(Article, slug=slug)

    if not article.can_be_edited_by(request.user):
        messages.error(request, 'You cannot edit this article in its current state.')
        return redirect('news:dashboard')

    form    = ArticleForm(request.POST or None, request.FILES or None,
                          instance=article, user=request.user)
    formset = ArticleImageFormSet(request.POST or None, request.FILES or None,
                                  instance=article)

    if request.method == 'POST' and form.is_valid() and formset.is_valid():
        _action      = request.POST.get('_action', 'save_draft')
        prev_status  = article.status
        updated      = form.save(commit=False)

        if _action == 'publish' and request.user.can_publish:
            updated.status       = Article.Status.PUBLISHED
            updated.reviewed_by  = request.user
            updated.publish_date = updated.publish_date or timezone.now()
            updated.save()
            form.save_m2m()
            formset.save()
            WorkflowEvent.objects.create(
                article=updated, actor=request.user,
                from_status=prev_status, to_status=updated.status,
                note='Published directly from editor.',
            )
            messages.success(request, f'"{updated.title}" is now live.')

        elif _action == 'submit' and updated.can_be_submitted_by(request.user):
            # Save content first, then transition
            updated.status = Article.Status.DRAFT
            updated.save()
            form.save_m2m()
            formset.save()
            workflow.submit_for_review(updated, request.user)
            messages.success(request, f'"{updated.title}" submitted for editorial review.')

        else:
            updated.save()
            form.save_m2m()
            formset.save()
            WorkflowEvent.objects.create(
                article=updated, actor=request.user,
                from_status=prev_status, to_status=updated.status,
                note='Article content updated.',
            )
            messages.success(request, 'Changes saved.')

        return redirect('news:article_edit', slug=updated.slug)

    history = WorkflowEvent.objects.filter(article=article).select_related('actor')[:8]
    ctx = {
        'title':   f'Edit — {article.title}',
        'form':    form,
        'formset': formset,
        'article': article,
        'action':  'Update',
        'history': history,
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_form.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Newsroom – delete article
# ─────────────────────────────────────────────────────────────────

@_writer_required
def article_delete(request, slug):
    article = get_object_or_404(Article, slug=slug)

    if not article.can_be_deleted_by(request.user):
        messages.error(request, 'You do not have permission to delete this article.')
        return redirect('news:dashboard')

    if request.method == 'POST':
        title = article.title
        article.delete()
        messages.success(request, f'"{title}" has been deleted.')
        return redirect('news:dashboard')

    ctx = {'title': 'Delete Article', 'article': article}
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_confirm_delete.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Newsroom – submit for review
# ─────────────────────────────────────────────────────────────────

@_writer_required
def article_submit(request, slug):
    article = get_object_or_404(Article, slug=slug)

    if not article.can_be_submitted_by(request.user):
        messages.error(request, 'This article cannot be submitted for review right now.')
        return redirect('news:dashboard')

    if request.method == 'POST':
        workflow.submit_for_review(article, request.user)
        messages.success(request, f'"{article.title}" submitted for editorial review.')
        return redirect('news:dashboard')

    ctx = {'title': 'Submit for Review', 'article': article}
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_confirm_submit.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Editorial – review queue
# ─────────────────────────────────────────────────────────────────

@_reviewer_required
def review_queue(request):
    pending = (Article.objects
               .filter(status=Article.Status.PENDING_REVIEW)
               .select_related('author', 'category')
               .order_by('created_at'))   # oldest first = most urgent

    # Last 10 decisions made by this reviewer
    recent = (Article.objects
              .filter(
                  reviewed_by=request.user,
                  status__in=[
                      Article.Status.APPROVED,
                      Article.Status.REJECTED,
                      Article.Status.PUBLISHED,
                  ],
              )
              .select_related('author', 'category')
              .order_by('-updated_at')[:10])

    ctx = {
        'title':         'Review Queue',
        'pending':       pending,
        'recent':        recent,
        'pending_count': pending.count(),
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/review_queue.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Editorial – review single article
# ─────────────────────────────────────────────────────────────────

@_reviewer_required
def article_review(request, slug):
    article = get_object_or_404(
        Article.objects
               .select_related('author', 'category', 'reviewed_by')
               .prefetch_related('tags', 'gallery_images', 'workflow_events__actor'),
        slug=slug,
    )

    if not article.can_be_reviewed_by(request.user):
        messages.error(request, 'You do not have permission to review this article.')
        return redirect('news:review_queue')

    if request.method == 'POST':
        decision = request.POST.get('decision', '').strip()
        note     = request.POST.get('note', '').strip()

        if decision == 'approve':
            workflow.approve_article(article, request.user, note=note)
            messages.success(request, f'"{article.title}" approved.')
            return redirect('news:review_queue')

        elif decision == 'publish':
            workflow.publish_article(article, request.user, note=note)
            messages.success(request, f'"{article.title}" is now live.')
            return redirect('news:review_queue')

        elif decision == 'reject':
            reason = request.POST.get('rejection_reason', '').strip()
            if not reason:
                messages.error(request, 'Please provide a rejection reason before returning the article.')
            else:
                workflow.reject_article(article, request.user, reason=reason, note=note)
                messages.success(request, f'"{article.title}" returned to author with feedback.')
                return redirect('news:review_queue')

        elif decision == 'edit':
            return redirect('news:article_edit', slug=article.slug)

    history = article.workflow_events.select_related('actor').all()[:10]
    ctx = {
        'title':   f'Review — {article.title}',
        'article': article,
        'history': history,
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_review.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Public – Author page
# ─────────────────────────────────────────────────────────────────

def author_page(request, username):
    from accounts.models import User as AuthorUser
    author = get_object_or_404(AuthorUser, username=username, is_active=True)
    articles = _published_qs().filter(author=author)
    paginator = Paginator(articles, 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    categories = Category.objects.filter(is_active=True).annotate(
        pub_count=Count('articles', filter=Q(articles__status='published'))
    )
    return render(request, 'news/author.html', {
        'title': f'{author.get_full_name() or author.username} – Verse News',
        'author': author,
        'page_obj': page_obj,
        'article_count': articles.count(),
        'categories': categories,
    })


# ─────────────────────────────────────────────────────────────────
#  Public – Search page (dedicated)
# ─────────────────────────────────────────────────────────────────

def search_page(request):
    form = ArticleSearchForm(request.GET)
    qs = _published_qs()
    query = ''
    cat_filter = None

    if form.is_valid():
        query = form.cleaned_data.get('q', '')
        cat_filter = form.cleaned_data.get('category')
        tag = form.cleaned_data.get('tag')
        if query:
            qs = qs.filter(
                Q(title__icontains=query) |
                Q(excerpt__icontains=query) |
                Q(subtitle__icontains=query) |
                Q(body__icontains=query)
            )
        if cat_filter:
            qs = qs.filter(category=cat_filter)
        if tag:
            qs = qs.filter(tags__slug=tag)

    categories = Category.objects.filter(is_active=True).annotate(
        pub_count=Count('articles', filter=Q(articles__status='published'))
    )
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'news/search.html', {
        'title': f'Search: "{query}"' if query else 'Search',
        'form': form,
        'page_obj': page_obj,
        'query': query,
        'cat_filter': cat_filter,
        'result_count': qs.count() if query or cat_filter else None,
        'categories': categories,
    })


# ─────────────────────────────────────────────────────────────────
#  Notifications
# ─────────────────────────────────────────────────────────────────

@login_required
def notifications(request):
    qs = (Notification.objects
          .filter(recipient=request.user)
          .select_related('article', 'article__category')
          .order_by('-created_at'))

    # AJAX count endpoint used by main.js polling
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'count': qs.filter(is_read=False).count()})

    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'mark_all_read':
            qs.filter(is_read=False).update(is_read=True)
            messages.success(request, 'All notifications marked as read.')
        elif action == 'mark_read':
            nid = request.POST.get('notification_id', '')
            if nid:
                qs.filter(pk=nid, is_read=False).update(is_read=True)
        return redirect('news:notifications')

    paginator = Paginator(qs, 20)
    page_obj  = paginator.get_page(request.GET.get('page'))

    ctx = {
        'title':        'Notifications',
        'page_obj':     page_obj,
        'unread_count': qs.filter(is_read=False).count(),
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/notifications.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Analytics Dashboard  (admin / editor only)
# ─────────────────────────────────────────────────────────────────

@_reviewer_required
def analytics_dashboard(request):
    """
    Site-wide analytics visible to Editors and Admins.
    Covers:
      • Total published articles & total views
      • Top 10 most-viewed articles (all-time)
      • Daily views chart data for the last 30 days
      • Trending categories (by views in last 7 days)
      • Top authors by article count & views
      • Recent publishing activity (last 30 days)
    """
    from datetime import timedelta, date
    from django.db.models import Sum, Avg

    now   = timezone.now()
    today = now.date()
    day30 = today - timedelta(days=29)   # 30-day window
    day7  = today - timedelta(days=6)    #  7-day window

    # ── Headline numbers ────────────────────────────────────
    total_published = Article.objects.filter(status=Article.Status.PUBLISHED).count()
    total_views     = Article.objects.filter(status=Article.Status.PUBLISHED).aggregate(
        t=Sum('views_count'))['t'] or 0
    total_authors   = (Article.objects.filter(status=Article.Status.PUBLISHED)
                       .values('author').distinct().count())
    total_categories = Category.objects.filter(is_active=True).count()

    # Views this week vs last week (percentage change)
    views_this_week = (ArticleDailyView.objects
                       .filter(date__gte=day7)
                       .aggregate(t=Sum('view_count'))['t'] or 0)
    views_last_week = (ArticleDailyView.objects
                       .filter(date__gte=today - timedelta(days=13),
                               date__lt=day7)
                       .aggregate(t=Sum('view_count'))['t'] or 0)
    if views_last_week:
        views_change_pct = round((views_this_week - views_last_week) / views_last_week * 100, 1)
    else:
        views_change_pct = None

    # Published this week vs last week
    pub_this_week = Article.objects.filter(
        status=Article.Status.PUBLISHED,
        publish_date__date__gte=day7,
    ).count()

    # ── Top 10 most-viewed articles (all-time) ──────────────
    top_articles = (Article.objects
                    .filter(status=Article.Status.PUBLISHED)
                    .select_related('author', 'category')
                    .order_by('-views_count')[:10])

    # ── Daily views chart (last 30 days) ────────────────────
    daily_rows = (ArticleDailyView.objects
                  .filter(date__gte=day30, date__lte=today)
                  .values('date')
                  .annotate(total=Sum('view_count'))
                  .order_by('date'))

    # Build full 30-day series (fill gaps with 0)
    daily_map = {row['date']: row['total'] for row in daily_rows}
    chart_labels = []
    chart_values = []
    for i in range(30):
        d = day30 + timedelta(days=i)
        import sys
        # %-d strips leading zero on Linux; %#d does the same on Windows
        day_fmt = '%b %#d' if sys.platform.startswith('win') else '%b %-d'
        chart_labels.append(d.strftime(day_fmt) if hasattr(d, 'strftime') else str(d))
        chart_values.append(daily_map.get(d, 0))

    # ── Trending categories (last 7 days, by view sum) ──────
    trending_cats = (ArticleDailyView.objects
                     .filter(date__gte=day7)
                     .values('article__category__name',
                             'article__category__color',
                             'article__category__icon',
                             'article__category__slug')
                     .annotate(total_views=Sum('view_count'))
                     .order_by('-total_views')[:8])

    # ── Top authors (by total views on published articles) ──
    from django.contrib.auth import get_user_model
    User = get_user_model()
    top_authors = (Article.objects
                   .filter(status=Article.Status.PUBLISHED)
                   .values('author__username', 'author__first_name', 'author__last_name')
                   .annotate(
                       article_count=Count('id'),
                       total_views=Sum('views_count'),
                   )
                   .order_by('-total_views')[:8])

    # ── Publishing activity last 30 days ────────────────────
    pub_activity = (Article.objects
                    .filter(status=Article.Status.PUBLISHED,
                            publish_date__date__gte=day30)
                    .values('publish_date__date')
                    .annotate(count=Count('id'))
                    .order_by('publish_date__date'))
    pub_map    = {row['publish_date__date']: row['count'] for row in pub_activity}
    pub_labels = chart_labels   # reuse same 30-day dates
    pub_values = [pub_map.get(day30 + timedelta(days=i), 0) for i in range(30)]

    # ── Status breakdown ────────────────────────────────────
    status_breakdown = []
    for status in Article.Status:
        cnt = Article.objects.filter(status=status.value).count()
        status_breakdown.append({'label': status.label, 'value': status.value, 'count': cnt})

    ctx = {
        'title': 'Analytics Dashboard',
        # Headlines
        'total_published':   total_published,
        'total_views':       total_views,
        'total_authors':     total_authors,
        'total_categories':  total_categories,
        'views_this_week':   views_this_week,
        'views_last_week':   views_last_week,
        'views_change_pct':  views_change_pct,
        'pub_this_week':     pub_this_week,
        # Tables
        'top_articles':      top_articles,
        'trending_cats':     trending_cats,
        'top_authors':       top_authors,
        'status_breakdown':  status_breakdown,
        # Chart data (JSON-safe Python lists)
        'chart_labels':      chart_labels,
        'chart_values':      chart_values,
        'pub_labels':        pub_labels,
        'pub_values':        pub_values,
    }
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/analytics.html', ctx)


# ─────────────────────────────────────────────────────────────────
#  Newsroom – archive article
# ─────────────────────────────────────────────────────────────────

@_reviewer_required
def article_archive(request, slug):
    """Editor/Admin → moves a published article to ARCHIVED status."""
    article = get_object_or_404(Article, slug=slug)

    if not article.can_be_archived_by(request.user):
        messages.error(request, 'You do not have permission to archive this article.')
        return redirect('news:dashboard')

    if request.method == 'POST':
        if article.status != Article.Status.PUBLISHED:
            messages.warning(request, 'Only published articles can be archived.')
            return redirect('news:dashboard')
        workflow.archive_article(article, request.user, note='Archived via dashboard.')
        messages.success(request, f'"{article.title}" has been archived.')
        return redirect('news:dashboard')

    ctx = {'title': 'Archive Article', 'article': article}
    ctx.update(_dashboard_extras(request.user))
    return render(request, 'news/dashboard/article_confirm_archive.html', ctx)
