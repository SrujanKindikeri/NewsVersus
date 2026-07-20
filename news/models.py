from django.db import models
from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django_ckeditor_5.fields import CKEditor5Field
from taggit.managers import TaggableManager


# ─────────────────────────────────────────────────────────────────
#  Category
# ─────────────────────────────────────────────────────────────────
class Category(models.Model):
    ICON_CHOICES = [
        ('bi-building-fill',     'Politics'),
        ('bi-cpu-fill',          'Technology'),
        ('bi-briefcase-fill',    'Business'),
        ('bi-flask-fill',        'Science'),
        ('bi-music-note-beamed', 'Culture'),
        ('bi-trophy-fill',       'Sports'),
        ('bi-globe',             'World'),
        ('bi-heart-pulse-fill',  'Health'),
        ('bi-camera-fill',       'Media'),
        ('bi-mortarboard-fill',  'Education'),
    ]

    name        = models.CharField(max_length=100, unique=True)
    slug        = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon        = models.CharField(max_length=60, choices=ICON_CHOICES, default='bi-globe')
    color       = models.CharField(max_length=7, default='#2563eb')
    parent      = models.ForeignKey('self', null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='children')
    order       = models.PositiveSmallIntegerField(default=0)
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('news:category', kwargs={'slug': self.slug})

    @property
    def article_count(self):
        return self.articles.filter(status=Article.Status.PUBLISHED).count()


# ─────────────────────────────────────────────────────────────────
#  Article
# ─────────────────────────────────────────────────────────────────
class Article(models.Model):

    class Status(models.TextChoices):
        DRAFT          = 'draft',          'Draft'
        PENDING_REVIEW = 'pending_review', 'Pending Review'
        APPROVED       = 'approved',       'Approved'
        PUBLISHED      = 'published',      'Published'
        REJECTED       = 'rejected',       'Rejected'
        ARCHIVED       = 'archived',       'Archived'

    # Content
    title    = models.CharField(max_length=250)
    slug     = models.SlugField(max_length=270, unique=True, blank=True)
    subtitle = models.CharField(max_length=300, blank=True)
    excerpt  = models.TextField(max_length=500)
    body     = CKEditor5Field('Body', config_name='default')

    # Media
    featured_image         = models.ImageField(upload_to='articles/featured/%Y/%m/', blank=True, null=True)
    featured_image_caption = models.CharField(max_length=250, blank=True)
    featured_image_credit  = models.CharField(max_length=150, blank=True)

    # Taxonomy
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='articles')
    tags     = TaggableManager(blank=True)

    # People
    author      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name='authored_articles')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='reviewed_articles')

    # Workflow
    status           = models.CharField(max_length=20, choices=Status.choices,
                                        default=Status.DRAFT, db_index=True)
    rejection_reason = models.TextField(blank=True)
    editor_note      = models.TextField(blank=True,
                                        help_text='Private note from editor to author')

    # Dates
    publish_date = models.DateTimeField(null=True, blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    # Flags
    is_breaking    = models.BooleanField(default=False)
    is_featured    = models.BooleanField(default=False)
    allow_comments = models.BooleanField(default=True)

    # Metrics
    views_count = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ['-publish_date', '-created_at']
        indexes  = [
            models.Index(fields=['status', 'publish_date']),
            models.Index(fields=['category', 'status']),
            models.Index(fields=['author', 'status']),
        ]

    def __str__(self):
        return self.title

    def _generate_unique_slug(self):
        base = slugify(self.title)
        slug, n = base, 1
        while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
            slug = f'{base}-{n}'
            n += 1
        return slug

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._generate_unique_slug()
        if self.status == self.Status.PUBLISHED and not self.publish_date:
            self.publish_date = timezone.now()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('news:article_detail', kwargs={'slug': self.slug})

    # ── Status helpers ──────────────────────────────────────
    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    @property
    def is_draft(self):
        return self.status == self.Status.DRAFT

    @property
    def is_pending(self):
        return self.status == self.Status.PENDING_REVIEW

    @property
    def is_rejected(self):
        return self.status == self.Status.REJECTED

    @property
    def status_colour(self):
        return {
            'draft':          'secondary',
            'pending_review': 'warning',
            'approved':       'success',
            'published':      'primary',
            'rejected':       'danger',
            'archived':       'dark',
        }.get(self.status, 'secondary')

    # ── Permission helpers ──────────────────────────────────
    def can_be_edited_by(self, user):
        """Admins/editors can always edit; reporters only own draft/rejected."""
        if user.role in ('admin', 'editor'):
            return True
        if user.role == 'staff_reporter' and self.author == user:
            return self.status in (self.Status.DRAFT, self.Status.REJECTED)
        return False

    def can_be_deleted_by(self, user):
        """Admins can delete anything; reporters only own drafts."""
        if user.role == 'admin':
            return True
        if user.role == 'staff_reporter' and self.author == user:
            return self.status == self.Status.DRAFT
        return False

    def can_be_submitted_by(self, user):
        """Author can submit their own draft/rejected articles."""
        return (self.author == user and
                self.status in (self.Status.DRAFT, self.Status.REJECTED))

    def can_be_reviewed_by(self, user):
        """Only editors and admins can review."""
        return user.role in ('admin', 'editor')

    def can_be_published_by(self, user):
        return user.role in ('admin', 'editor')

    def can_be_archived_by(self, user):
        return user.role in ('admin', 'editor')

    def increment_views(self):
        Article.objects.filter(pk=self.pk).update(views_count=models.F('views_count') + 1)


# ─────────────────────────────────────────────────────────────────
#  Gallery Image
# ─────────────────────────────────────────────────────────────────
class ArticleImage(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='gallery_images')
    image   = models.ImageField(upload_to='articles/gallery/%Y/%m/')
    caption = models.CharField(max_length=250, blank=True)
    credit  = models.CharField(max_length=150, blank=True)
    order   = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f'Image #{self.order} – {self.article.title}'


# ─────────────────────────────────────────────────────────────────
#  Workflow History  (audit log)
# ─────────────────────────────────────────────────────────────────
class WorkflowEvent(models.Model):
    """Immutable audit record every time an article's status changes."""

    article    = models.ForeignKey(Article, on_delete=models.CASCADE,
                                   related_name='workflow_events')
    actor      = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, related_name='workflow_actions')
    from_status = models.CharField(max_length=20, blank=True)
    to_status   = models.CharField(max_length=20)
    note        = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.article} → {self.to_status} by {self.actor}'


# ─────────────────────────────────────────────────────────────────
#  Newsroom Notification
# ─────────────────────────────────────────────────────────────────
class Notification(models.Model):

    class Kind(models.TextChoices):
        SUBMITTED  = 'submitted',  'Article Submitted'
        APPROVED   = 'approved',   'Article Approved'
        REJECTED   = 'rejected',   'Article Rejected'
        PUBLISHED  = 'published',  'Article Published'
        EDITED     = 'edited',     'Article Edited by Editor'

    recipient   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                    related_name='notifications')
    article     = models.ForeignKey(Article, on_delete=models.CASCADE,
                                    related_name='notifications')
    kind        = models.CharField(max_length=20, choices=Kind.choices)
    message     = models.CharField(max_length=300)
    is_read     = models.BooleanField(default=False)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.kind}] → {self.recipient}: {self.article}'


# ─────────────────────────────────────────────────────────────────
#  Analytics – daily article view log
# ─────────────────────────────────────────────────────────────────
class ArticleDailyView(models.Model):
    """
    Tracks per-article view counts broken down by date.
    One row per (article, date) pair; incremented atomically.
    Used for trending charts and analytics dashboard.
    """
    article    = models.ForeignKey(Article, on_delete=models.CASCADE,
                                   related_name='daily_views')
    date       = models.DateField(db_index=True)
    view_count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('article', 'date')
        ordering        = ['-date', '-view_count']
        verbose_name    = 'Article Daily View'
        verbose_name_plural = 'Article Daily Views'

    def __str__(self):
        return f'{self.article.title} – {self.date} ({self.view_count})'

    @classmethod
    def record(cls, article_id):
        """Atomically increment today's view count for the given article."""
        today = timezone.now().date()
        cls.objects.update_or_create(
            article_id=article_id,
            date=today,
            defaults={},
        )
        cls.objects.filter(article_id=article_id, date=today).update(
            view_count=models.F('view_count') + 1
        )
