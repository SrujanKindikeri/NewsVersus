from django.contrib import admin
from .models import ContactMessage, NewsletterSubscriber


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display    = ('name', 'email', 'subject', 'submitted_at', 'is_read')
    list_filter     = ('is_read', 'submitted_at')
    search_fields   = ('name', 'email', 'subject')
    readonly_fields = ('name', 'email', 'subject', 'message', 'submitted_at')
    list_editable   = ('is_read',)
    ordering        = ('-submitted_at',)

    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = 'Mark selected messages as read'

    actions = ['mark_as_read']

    def has_add_permission(self, request):
        return False


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display    = ('email', 'subscribed_at', 'is_active')
    list_filter     = ('is_active',)
    search_fields   = ('email',)
    readonly_fields = ('subscribed_at',)
    list_editable   = ('is_active',)
    ordering        = ('-subscribed_at',)

    def export_emails(self, request, queryset):
        """Simple action – outputs comma-separated emails to the message bar."""
        emails = ', '.join(queryset.filter(is_active=True).values_list('email', flat=True))
        self.message_user(request, f'Active emails: {emails}')
    export_emails.short_description = 'Export active emails (copy from message bar)'

    actions = ['export_emails']
