"""
news/tests.py
─────────────
Unit & integration tests for the news app.
Covers: models, article CRUD, workflow transitions, views (public + newsroom),
        permissions, category/tag pages, search, analytics, notifications.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import Article, Category, ArticleImage, WorkflowEvent, Notification, ArticleDailyView
from . import workflow

User = get_user_model()


# ─────────────────────────────────────────────────────────────────
#  Helpers / Mixins
# ─────────────────────────────────────────────────────────────────

def make_category(name='Tech', **kwargs):
    return Category.objects.create(name=name, **kwargs)


def make_article(author, category, status=Article.Status.DRAFT, **kwargs):
    defaults = {
        'title':   'Test Article Title That Is Long Enough',
        'excerpt': 'A test excerpt that is definitely longer than thirty characters total.',
        'body':    '<p>Body content.</p>',
        'status':  status,
    }
    defaults.update(kwargs)
    if status == Article.Status.PUBLISHED and 'publish_date' not in defaults:
        defaults['publish_date'] = timezone.now()
    article = Article(author=author, category=category, **defaults)
    article.save()
    return article


# ─────────────────────────────────────────────────────────────────
#  Model Tests
# ─────────────────────────────────────────────────────────────────

class CategoryModelTests(TestCase):

    def test_slug_auto_generated(self):
        cat = make_category('World News')
        self.assertEqual(cat.slug, 'world-news')

    def test_slug_not_overwritten_on_save(self):
        cat = make_category('Sports')
        original_slug = cat.slug
        cat.save()
        self.assertEqual(cat.slug, original_slug)

    def test_str_representation(self):
        cat = make_category('Politics')
        self.assertEqual(str(cat), 'Politics')

    def test_get_absolute_url(self):
        cat = make_category('Science')
        self.assertIn('science', cat.get_absolute_url())

    def test_article_count_counts_only_published(self):
        reporter = User.objects.create_user('cnt_reporter', password='pass', role='staff_reporter')
        cat = make_category('Health')
        make_article(reporter, cat, status=Article.Status.PUBLISHED)
        make_article(reporter, cat, status=Article.Status.DRAFT,
                     title='Draft one that is long enough', excerpt='Draft excerpt that is definitely long enough here.')
        self.assertEqual(cat.article_count, 1)


class ArticleModelTests(TestCase):

    def setUp(self):
        self.reporter = User.objects.create_user('art_reporter', password='pass', role='staff_reporter')
        self.editor   = User.objects.create_user('art_editor',   password='pass', role='editor')
        self.cat      = make_category()

    def test_slug_auto_generated(self):
        a = make_article(self.reporter, self.cat)
        self.assertTrue(len(a.slug) > 0)

    def test_unique_slug_on_collision(self):
        a1 = make_article(self.reporter, self.cat, title='Collision Title Long Enough')
        a2 = make_article(self.reporter, self.cat, title='Collision Title Long Enough')
        self.assertNotEqual(a1.slug, a2.slug)

    def test_publish_date_set_on_publish(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        self.assertIsNone(a.publish_date)
        a.status = Article.Status.PUBLISHED
        a.save()
        self.assertIsNotNone(a.publish_date)

    def test_status_helpers(self):
        draft = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        self.assertTrue(draft.is_draft)
        self.assertFalse(draft.is_published)

    def test_can_be_edited_by_reporter_own_draft(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        self.assertTrue(a.can_be_edited_by(self.reporter))

    def test_cannot_be_edited_by_reporter_pending(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW)
        self.assertFalse(a.can_be_edited_by(self.reporter))

    def test_editor_can_edit_any_article(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW)
        self.assertTrue(a.can_be_edited_by(self.editor))

    def test_can_be_deleted_by_reporter_own_draft(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        self.assertTrue(a.can_be_deleted_by(self.reporter))

    def test_cannot_be_deleted_by_reporter_published(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PUBLISHED)
        self.assertFalse(a.can_be_deleted_by(self.reporter))

    def test_increment_views(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PUBLISHED)
        a.increment_views()
        a.refresh_from_db()
        self.assertEqual(a.views_count, 1)

    def test_get_absolute_url(self):
        a = make_article(self.reporter, self.cat)
        url = a.get_absolute_url()
        self.assertTrue(url.startswith('/news/'))


# ─────────────────────────────────────────────────────────────────
#  Workflow Tests
# ─────────────────────────────────────────────────────────────────

class WorkflowTests(TestCase):

    def setUp(self):
        self.reporter = User.objects.create_user('wf_reporter', password='pass', role='staff_reporter')
        self.editor   = User.objects.create_user('wf_editor',   password='pass', role='editor',
                                                  is_active=True)
        self.cat      = make_category('WF Cat')

    def test_submit_for_review(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        workflow.submit_for_review(a, self.reporter)
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.PENDING_REVIEW)
        self.assertTrue(WorkflowEvent.objects.filter(article=a, to_status='pending_review').exists())

    def test_approve_article(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW)
        workflow.approve_article(a, self.editor)
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.APPROVED)
        self.assertEqual(a.reviewed_by, self.editor)
        notif = Notification.objects.filter(
            article=a, kind=Notification.Kind.APPROVED, recipient=self.reporter
        )
        self.assertTrue(notif.exists())

    def test_reject_article(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW)
        workflow.reject_article(a, self.editor, reason='Needs more sources.')
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.REJECTED)
        self.assertEqual(a.rejection_reason, 'Needs more sources.')
        self.assertTrue(
            Notification.objects.filter(article=a, kind=Notification.Kind.REJECTED).exists()
        )

    def test_publish_article(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.APPROVED)
        workflow.publish_article(a, self.editor)
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.PUBLISHED)
        self.assertIsNotNone(a.publish_date)
        self.assertTrue(
            Notification.objects.filter(article=a, kind=Notification.Kind.PUBLISHED).exists()
        )

    def test_archive_article(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PUBLISHED)
        workflow.archive_article(a, self.editor)
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.ARCHIVED)

    def test_revert_to_draft(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW)
        workflow.revert_to_draft(a, self.editor)
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.DRAFT)


# ─────────────────────────────────────────────────────────────────
#  Public View Tests
# ─────────────────────────────────────────────────────────────────

class PublicViewTests(TestCase):

    def setUp(self):
        self.client   = Client()
        self.reporter = User.objects.create_user('pub_reporter', password='pass', role='staff_reporter')
        self.cat      = make_category('Public Cat')
        self.article  = make_article(
            self.reporter, self.cat,
            status=Article.Status.PUBLISHED,
            title='Published Test Article That Is Long',
        )

    def test_article_list_loads(self):
        resp = self.client.get(reverse('news:article_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.article.title)

    def test_article_detail_loads(self):
        resp = self.client.get(self.article.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.article.title)

    def test_article_detail_increments_views(self):
        self.client.get(self.article.get_absolute_url())
        self.article.refresh_from_db()
        self.assertEqual(self.article.views_count, 1)

    def test_draft_article_hidden_from_public(self):
        draft = make_article(
            self.reporter, self.cat,
            status=Article.Status.DRAFT,
            title='Draft Article Hidden From Public View',
            excerpt='A test excerpt that is definitely longer than thirty characters total.',
        )
        resp = self.client.get(draft.get_absolute_url())
        self.assertEqual(resp.status_code, 404)

    def test_category_detail_loads(self):
        resp = self.client.get(reverse('news:category', kwargs={'slug': self.cat.slug}))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.cat.name)

    def test_author_page_loads(self):
        resp = self.client.get(
            reverse('news:author', kwargs={'username': self.reporter.username})
        )
        self.assertEqual(resp.status_code, 200)

    def test_search_page_loads(self):
        resp = self.client.get(reverse('news:search'))
        self.assertEqual(resp.status_code, 200)

    def test_search_returns_results(self):
        resp = self.client.get(reverse('news:search') + '?q=Published+Test')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.article.title)

    def test_search_no_results(self):
        resp = self.client.get(reverse('news:search') + '?q=xyznotexistingquery')
        self.assertEqual(resp.status_code, 200)


# ─────────────────────────────────────────────────────────────────
#  Newsroom / Dashboard View Tests
# ─────────────────────────────────────────────────────────────────

class DashboardViewTests(TestCase):

    def setUp(self):
        self.client   = Client()
        self.reporter = User.objects.create_user('dash_reporter', password='pass', role='staff_reporter')
        self.editor   = User.objects.create_user('dash_editor',   password='pass', role='editor')
        self.viewer   = User.objects.create_user('dash_viewer',   password='pass', role='viewer')
        self.cat      = make_category('Dash Cat')

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse('news:dashboard'))
        self.assertRedirects(resp, '/accounts/login/?next=/news/newsroom/')

    def test_dashboard_requires_writer_role(self):
        self.client.force_login(self.viewer)
        resp = self.client.get(reverse('news:dashboard'))
        self.assertRedirects(resp, reverse('core:home'))

    def test_dashboard_accessible_to_reporter(self):
        self.client.force_login(self.reporter)
        resp = self.client.get(reverse('news:dashboard'))
        self.assertEqual(resp.status_code, 200)

    def test_dashboard_accessible_to_editor(self):
        self.client.force_login(self.editor)
        resp = self.client.get(reverse('news:dashboard'))
        self.assertEqual(resp.status_code, 200)


class ArticleCRUDTests(TestCase):
    """Test article create, edit, delete in the newsroom."""

    def setUp(self):
        self.client   = Client()
        self.reporter = User.objects.create_user('crud_reporter', password='pass', role='staff_reporter')
        self.editor   = User.objects.create_user('crud_editor',   password='pass', role='editor')
        self.cat      = make_category('CRUD Cat')

    def test_create_article_page_loads(self):
        self.client.force_login(self.reporter)
        resp = self.client.get(reverse('news:article_create'))
        self.assertEqual(resp.status_code, 200)

    def test_create_article_saves_as_draft(self):
        self.client.force_login(self.reporter)
        data = {
            'title':    'My Brand New Article That Is Long',
            'subtitle': '',
            'excerpt':  'A test excerpt that is definitely longer than thirty characters total.',
            'body':     '<p>Body content here.</p>',
            'category': self.cat.pk,
            'tags':     '',
            'is_breaking':    False,
            'allow_comments': True,
            'featured_image_caption': '',
            'featured_image_credit':  '',
            '_action': 'save_draft',
            # Formset management form (ArticleImageFormSet prefix = 'gallery_images')
            'gallery_images-TOTAL_FORMS':   '0',
            'gallery_images-INITIAL_FORMS': '0',
            'gallery_images-MIN_NUM_FORMS': '0',
            'gallery_images-MAX_NUM_FORMS': '20',
        }
        resp = self.client.post(reverse('news:article_create'), data)
        self.assertTrue(Article.objects.filter(
            title='My Brand New Article That Is Long',
            status=Article.Status.DRAFT,
        ).exists(), msg=f'Response status: {resp.status_code}')

    def test_editor_can_publish_directly(self):
        self.client.force_login(self.editor)
        data = {
            'title':    'Editor Published Article Long Enough',
            'subtitle': '',
            'excerpt':  'A test excerpt that is definitely longer than thirty characters total.',
            'body':     '<p>Body content here.</p>',
            'category': self.cat.pk,
            'tags':     '',
            'is_breaking':    False,
            'is_featured':    False,
            'allow_comments': True,
            'featured_image_caption': '',
            'featured_image_credit':  '',
            '_action': 'publish',
            # Formset management form
            'gallery_images-TOTAL_FORMS':   '0',
            'gallery_images-INITIAL_FORMS': '0',
            'gallery_images-MIN_NUM_FORMS': '0',
            'gallery_images-MAX_NUM_FORMS': '20',
        }
        resp = self.client.post(reverse('news:article_create'), data)
        self.assertTrue(Article.objects.filter(
            title='Editor Published Article Long Enough',
            status=Article.Status.PUBLISHED,
        ).exists(), msg=f'Response status: {resp.status_code}')

    def test_delete_own_draft(self):
        article = make_article(self.reporter, self.cat, status=Article.Status.DRAFT)
        self.client.force_login(self.reporter)
        resp = self.client.post(
            reverse('news:article_delete', kwargs={'slug': article.slug})
        )
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())

    def test_cannot_delete_others_article(self):
        other = User.objects.create_user('other_reporter', password='pass', role='staff_reporter')
        article = make_article(other, self.cat, status=Article.Status.DRAFT)
        self.client.force_login(self.reporter)
        resp = self.client.post(
            reverse('news:article_delete', kwargs={'slug': article.slug})
        )
        self.assertTrue(Article.objects.filter(pk=article.pk).exists())


class ReviewQueueTests(TestCase):
    """Test editorial review queue."""

    def setUp(self):
        self.client   = Client()
        self.reporter = User.objects.create_user('rq_reporter', password='pass', role='staff_reporter')
        self.editor   = User.objects.create_user('rq_editor',   password='pass', role='editor')
        self.cat      = make_category('Review Cat')

    def test_review_queue_requires_editor(self):
        self.client.force_login(self.reporter)
        resp = self.client.get(reverse('news:review_queue'))
        self.assertRedirects(resp, reverse('news:dashboard'))

    def test_review_queue_loads_for_editor(self):
        self.client.force_login(self.editor)
        resp = self.client.get(reverse('news:review_queue'))
        self.assertEqual(resp.status_code, 200)

    def test_review_queue_shows_pending_articles(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW,
                         title='Pending Article In Queue For Editor Review')
        self.client.force_login(self.editor)
        resp = self.client.get(reverse('news:review_queue'))
        self.assertContains(resp, a.title)

    def test_approve_via_review_view(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW,
                         title='Article To Be Approved By Editor Now')
        self.client.force_login(self.editor)
        resp = self.client.post(
            reverse('news:article_review', kwargs={'slug': a.slug}),
            {'decision': 'approve', 'note': ''},
        )
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.APPROVED)

    def test_reject_requires_reason(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW,
                         title='Article That Will Be Rejected Without Reason')
        self.client.force_login(self.editor)
        # Reject without a reason — should stay pending
        resp = self.client.post(
            reverse('news:article_review', kwargs={'slug': a.slug}),
            {'decision': 'reject', 'rejection_reason': '', 'note': ''},
        )
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.PENDING_REVIEW)

    def test_reject_with_reason_succeeds(self):
        a = make_article(self.reporter, self.cat, status=Article.Status.PENDING_REVIEW,
                         title='Article That Will Be Rejected With A Good Reason')
        self.client.force_login(self.editor)
        self.client.post(
            reverse('news:article_review', kwargs={'slug': a.slug}),
            {'decision': 'reject', 'rejection_reason': 'Needs citations.', 'note': ''},
        )
        a.refresh_from_db()
        self.assertEqual(a.status, Article.Status.REJECTED)
        self.assertEqual(a.rejection_reason, 'Needs citations.')


# ─────────────────────────────────────────────────────────────────
#  Analytics Model Tests
# ─────────────────────────────────────────────────────────────────

class ArticleDailyViewTests(TestCase):

    def setUp(self):
        self.reporter = User.objects.create_user('adv_reporter', password='pass', role='staff_reporter')
        self.cat      = make_category('ADV Cat')
        self.article  = make_article(self.reporter, self.cat, status=Article.Status.PUBLISHED,
                                     title='Analytics Daily View Test Article Long Title')

    def test_record_creates_entry(self):
        ArticleDailyView.record(self.article.pk)
        from django.utils import timezone
        today = timezone.now().date()
        entry = ArticleDailyView.objects.filter(article=self.article, date=today)
        self.assertTrue(entry.exists())
        self.assertEqual(entry.first().view_count, 1)

    def test_record_increments_existing(self):
        ArticleDailyView.record(self.article.pk)
        ArticleDailyView.record(self.article.pk)
        from django.utils import timezone
        today = timezone.now().date()
        entry = ArticleDailyView.objects.get(article=self.article, date=today)
        self.assertEqual(entry.view_count, 2)


# ─────────────────────────────────────────────────────────────────
#  SEO / Feed / Sitemap Tests
# ─────────────────────────────────────────────────────────────────

class FeedTests(TestCase):

    def setUp(self):
        self.client   = Client()
        self.reporter = User.objects.create_user('feed_reporter', password='pass', role='staff_reporter')
        self.cat      = make_category('Feed Cat')
        make_article(self.reporter, self.cat, status=Article.Status.PUBLISHED,
                     title='RSS Feed Article Long Enough For Test')

    def test_rss_feed_loads(self):
        resp = self.client.get(reverse('feed_rss'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('application/rss+xml', resp['Content-Type'])

    def test_atom_feed_loads(self):
        resp = self.client.get(reverse('feed_atom'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('application/atom+xml', resp['Content-Type'])

    def test_category_feed_loads(self):
        resp = self.client.get(
            reverse('feed_category', kwargs={'slug': self.cat.slug})
        )
        self.assertEqual(resp.status_code, 200)

    def test_sitemap_loads(self):
        resp = self.client.get('/sitemap.xml')
        self.assertEqual(resp.status_code, 200)

    def test_google_news_sitemap_loads(self):
        resp = self.client.get('/news-sitemap.xml')
        self.assertEqual(resp.status_code, 200)

    def test_robots_txt_loads(self):
        resp = self.client.get('/robots.txt')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('User-agent', resp.content.decode())


# ─────────────────────────────────────────────────────────────────
#  Core App Tests
# ─────────────────────────────────────────────────────────────────

class CoreViewTests(TestCase):

    def setUp(self):
        self.client = Client()

    def test_home_page_loads(self):
        resp = self.client.get(reverse('core:home'))
        self.assertEqual(resp.status_code, 200)

    def test_about_page_loads(self):
        resp = self.client.get(reverse('core:about'))
        self.assertEqual(resp.status_code, 200)

    def test_contact_page_loads(self):
        resp = self.client.get(reverse('core:contact'))
        self.assertEqual(resp.status_code, 200)

    def test_contact_form_submission(self):
        resp = self.client.post(reverse('core:contact'), {
            'name':    'Test User',
            'email':   'test@example.com',
            'subject': 'Test Subject',
            'message': 'This is a test message with enough content.',
        })
        self.assertRedirects(resp, reverse('core:contact'))

    def test_newsletter_subscribe(self):
        resp = self.client.post(reverse('core:newsletter_subscribe'), {
            'email': 'subscriber@example.com',
        })
        from core.models import NewsletterSubscriber
        self.assertTrue(
            NewsletterSubscriber.objects.filter(email='subscriber@example.com').exists()
        )

    def test_newsletter_subscribe_duplicate(self):
        """Subscribing the same email twice should not error."""
        data = {'email': 'dup@example.com'}
        self.client.post(reverse('core:newsletter_subscribe'), data)
        resp = self.client.post(reverse('core:newsletter_subscribe'), data)
        # Should not raise — just redirect
        self.assertIn(resp.status_code, [200, 302])

    def test_404_page(self):
        resp = self.client.get('/this-path-absolutely-does-not-exist-xyz/')
        self.assertEqual(resp.status_code, 404)
