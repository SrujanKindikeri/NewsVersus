from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role_badge',
                    'is_active', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    list_editable = ()
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)

    fieldsets = UserAdmin.fieldsets + (
        ('Verse News', {
            'fields': ('role', 'bio', 'avatar', 'phone'),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Verse News', {
            'fields': ('role', 'email', 'first_name', 'last_name'),
        }),
    )

    def role_badge(self, obj):
        colours = {
            'admin':           '#7c3aed',
            'editor':          '#059669',
            'staff_reporter':  '#d97706',
            'viewer':          '#475569',
        }
        c = colours.get(obj.role, '#6b7280')
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;'
            'border-radius:12px;font-size:11px;">{}</span>',
            c, obj.get_role_display(),
        )
    role_badge.short_description = 'Role'

    def assign_reporter(self, request, queryset):
        queryset.update(role='staff_reporter')
    assign_reporter.short_description = 'Set role → Staff Reporter'

    def assign_editor(self, request, queryset):
        queryset.update(role='editor')
    assign_editor.short_description = 'Set role → Editor'

    def assign_viewer(self, request, queryset):
        queryset.update(role='viewer')
    assign_viewer.short_description = 'Set role → Viewer'

    actions = ['assign_reporter', 'assign_editor', 'assign_viewer']
