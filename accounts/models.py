from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with role-based access control."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        EDITOR = 'editor', 'Editor'
        STAFF_REPORTER = 'staff_reporter', 'Staff Reporter'
        VIEWER = 'viewer', 'Viewer'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.VIEWER,
    )
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'

    # --- Role helpers ---
    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    @property
    def is_editor(self):
        return self.role == self.Role.EDITOR

    @property
    def is_staff_reporter(self):
        return self.role == self.Role.STAFF_REPORTER

    @property
    def is_viewer(self):
        return self.role == self.Role.VIEWER

    @property
    def can_publish(self):
        """Admins and Editors can publish content."""
        return self.role in (self.Role.ADMIN, self.Role.EDITOR)


    @property
    def can_write(self):
        """Admins, Editors, and Staff Reporters can write content."""
        return self.role in (self.Role.ADMIN, self.Role.EDITOR, self.Role.STAFF_REPORTER)
