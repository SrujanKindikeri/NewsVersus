"""
news.workflow
─────────────
Central service for all article state transitions.
Every status change goes through here so that audit events
and notifications are always created consistently.
"""
from django.utils import timezone

from .models import Article, WorkflowEvent, Notification


# ─────────────────────────────────────────────────────────────────
#  Internal helpers
# ─────────────────────────────────────────────────────────────────

def _record(article, actor, to_status, note=''):
    """Create a WorkflowEvent audit record."""
    WorkflowEvent.objects.create(
        article=article,
        actor=actor,
        from_status=article.status,
        to_status=to_status,
        note=note,
    )


def _notify(recipient, article, kind, message):
    """Create an in-app Notification."""
    if recipient is None:
        return
    Notification.objects.create(
        recipient=recipient,
        article=article,
        kind=kind,
        message=message,
    )


# ─────────────────────────────────────────────────────────────────
#  Transition functions
# ─────────────────────────────────────────────────────────────────

def submit_for_review(article, actor):
    """
    Reporter → submits draft/rejected article for editorial review.
    Allowed: article.can_be_submitted_by(actor)
    """
    _record(article, actor, Article.Status.PENDING_REVIEW)
    article.status = Article.Status.PENDING_REVIEW
    article.save(update_fields=['status', 'updated_at'])

    # Notify all editors/admins
    from accounts.models import User
    editors = User.objects.filter(role__in=('admin', 'editor'), is_active=True)
    for editor in editors:
        _notify(
            editor, article,
            Notification.Kind.SUBMITTED,
            f'"{article.title}" submitted for review by '
            f'{actor.get_full_name() or actor.username}.',
        )


def approve_article(article, actor, note=''):
    """
    Editor/Admin → approves. Article moves to APPROVED state.
    Ready to publish but not live yet.
    """
    _record(article, actor, Article.Status.APPROVED, note)
    article.status = Article.Status.APPROVED
    article.reviewed_by = actor
    article.rejection_reason = ''
    article.save(update_fields=['status', 'reviewed_by', 'rejection_reason', 'updated_at'])

    _notify(
        article.author, article,
        Notification.Kind.APPROVED,
        f'Your article "{article.title}" was approved by '
        f'{actor.get_full_name() or actor.username}.',
    )


def reject_article(article, actor, reason, note=''):
    """
    Editor/Admin → rejects. Reason is stored and author is notified.
    """
    _record(article, actor, Article.Status.REJECTED, note or reason)
    article.status = Article.Status.REJECTED
    article.reviewed_by = actor
    article.rejection_reason = reason
    article.save(update_fields=['status', 'reviewed_by', 'rejection_reason', 'updated_at'])

    _notify(
        article.author, article,
        Notification.Kind.REJECTED,
        f'Your article "{article.title}" was returned with feedback.',
    )


def publish_article(article, actor, publish_date=None, note=''):
    """
    Editor/Admin → publishes directly.
    """
    _record(article, actor, Article.Status.PUBLISHED, note)
    article.status = Article.Status.PUBLISHED
    article.reviewed_by = actor
    article.rejection_reason = ''
    article.publish_date = publish_date or timezone.now()
    article.save(update_fields=[
        'status', 'reviewed_by', 'rejection_reason', 'publish_date', 'updated_at'
    ])

    _notify(
        article.author, article,
        Notification.Kind.PUBLISHED,
        f'Your article "{article.title}" is now live.',
    )


def archive_article(article, actor, note=''):
    """Editor/Admin → moves published article to archived."""
    _record(article, actor, Article.Status.ARCHIVED, note)
    article.status = Article.Status.ARCHIVED
    article.save(update_fields=['status', 'updated_at'])


def revert_to_draft(article, actor, note=''):
    """
    Editor edits a pending/approved article and reverts it to draft
    so the author can make changes.
    """
    _record(article, actor, Article.Status.DRAFT, note)
    article.status = Article.Status.DRAFT
    article.save(update_fields=['status', 'updated_at'])

    _notify(
        article.author, article,
        Notification.Kind.EDITED,
        f'An editor returned "{article.title}" to draft for revisions.',
    )
