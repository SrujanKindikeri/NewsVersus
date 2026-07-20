from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone

from .models import Category, Article, ArticleImage, WorkflowEvent, Notification


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display        = ('name', 'icon', 'parent', 'article_count', 'order', 'is_active')
    list_editable       = ('order', 'is_active')
    list_filter         = ('is_active', 'parent')
    search_fields       = ('name',)
    prepopulated_fields = {'slug': ('name',)}

    def article_count(self, obj):
        return obj.article_count
    article_count.short_description = 'Published'


class ArticleImageInline(admin.TabularInline):
    model  = ArticleImage
    extra  = 1
    fields = ('image', 'caption', 'credit', 'order')


class WorkflowEventInline(admin.TabularInline):
    model           = WorkflowEvent
    extra           = 0
    readonly_fields = ('actor', 'from_status', 'to_status', 'note', 'created_at')
    can_delete      = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display        = ('title', 'category', 'author', 'status_badge',
                           'is_featured', 'is_breaking', 'views_count', 'publish_date')
    list_filter         = ('status', 'category', 'is_featured', 'is_breaking')
    search_fields       = ('title', 'subtitle', 'excerpt', 'author__username')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields     = ('views_count', 'created_at', 'updated_at')
    date_hierarchy      = 'publish_date'
    inlines             = [ArticleImageInline, WorkflowEventInline]
    raw_id_fields       = ('author', 'reviewed_by')

    fieldsets = (
        ('Content',  {'fields': ('title', 'slug', 'subtitle', 'excerpt', 'body')}),
        ('Media',    {'fields': ('featured_image', 'featured_image_caption', 'featured_image_credit')}),
        ('Taxonomy', {'fields': ('category', 'tags')}),
        ('People',   {'fields': ('author', 'reviewed_by')}),
        ('Workflow', {'fields': ('status', 'rejection_reason', 'editor_note', 'publish_date')}),
        ('Flags',    {'fields': ('is_breaking', 'is_featured', 'allow_comments')}),
        ('Metrics',  {'fields': ('views_count', 'created_at', 'updated_at')}),
    )

    def status_badge(self, obj):
        colours = {
            'draft':          '#6b7280',
            'pending_review': '#d97706',
            'approved':       '#059669',
            'published':      '#2563eb',
            'rejected':       '#dc2626',
            'archived':       '#9ca3af',
        }
        c = colours.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;'
            'border-radius:12px;font-size:11px;">{}</span>',
            c, obj.get_status_display(),
        )
    status_badge.short_description = 'Status'

    def approve_articles(self, request, queryset):
        from .workflow import approve_article
        for a in queryset.filter(status=Article.Status.PENDING_REVIEW):
            approve_article(a, request.user)
    approve_articles.short_description = 'Approve selected articles'

    def publish_articles(self, request, queryset):
        from .workflow import publish_article
        for a in queryset.filter(status__in=[Article.Status.APPROVED, Article.Status.PENDING_REVIEW]):
            publish_article(a, request.user)
    publish_articles.short_description = 'Publish selected articles'

    actions = ['approve_articles', 'publish_articles']


@admin.register(WorkflowEvent)
class WorkflowEventAdmin(admin.ModelAdmin):
    list_display  = ('article', 'actor', 'from_status', 'to_status', 'created_at')
    list_filter   = ('to_status',)
    search_fields = ('article__title', 'actor__username')
    readonly_fields = ('article', 'actor', 'from_status', 'to_status', 'note', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display  = ('recipient', 'kind', 'article', 'is_read', 'created_at')
    list_filter   = ('kind', 'is_read')
    search_fields = ('recipient__username', 'article__title')
    readonly_fields = ('recipient', 'article', 'kind', 'message', 'created_at')
