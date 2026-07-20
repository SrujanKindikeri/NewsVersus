"""
management command: seed_data
─────────────────────────────
Creates default categories and demo users for each role.

Usage:
    python manage.py seed_data
    python manage.py seed_data --no-users   (categories only)
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()

CATEGORIES = [
    {'name': 'Politics',    'icon': 'bi-building-fill',     'color': '#dc2626', 'order': 1},
    {'name': 'Technology',  'icon': 'bi-cpu-fill',          'color': '#2563eb', 'order': 2},
    {'name': 'Business',    'icon': 'bi-briefcase-fill',    'color': '#059669', 'order': 3},
    {'name': 'Science',     'icon': 'bi-flask-fill',        'color': '#7c3aed', 'order': 4},
    {'name': 'Culture',     'icon': 'bi-music-note-beamed', 'color': '#d97706', 'order': 5},
    {'name': 'Sports',      'icon': 'bi-trophy-fill',       'color': '#0891b2', 'order': 6},
    {'name': 'World',       'icon': 'bi-globe',             'color': '#6d28d9', 'order': 7},
    {'name': 'Health',      'icon': 'bi-heart-pulse-fill',  'color': '#e11d48', 'order': 8},
]

DEMO_USERS = [
    {
        'username':   'admin_user',
        'email':      'admin@versenews.com',
        'password':   'Admin@1234',
        'first_name': 'Admin',
        'last_name':  'User',
        'role':       'admin',
        'is_staff':   True,
        'is_superuser': True,
    },
    {
        'username':   'editor_user',
        'email':      'editor@versenews.com',
        'password':   'Editor@1234',
        'first_name': 'Emma',
        'last_name':  'Editor',
        'role':       'editor',
        'is_staff':   False,
    },
    {
        'username':   'reporter_user',
        'email':      'reporter@versenews.com',
        'password':   'Reporter@1234',
        'first_name': 'Ryan',
        'last_name':  'Reporter',
        'role':       'staff_reporter',
        'is_staff':   False,
    },
    {
        'username':   'viewer_user',
        'email':      'viewer@versenews.com',
        'password':   'Viewer@1234',
        'first_name': 'Vera',
        'last_name':  'Viewer',
        'role':       'viewer',
        'is_staff':   False,
    },
]


class Command(BaseCommand):
    help = 'Seeds the database with default categories and demo users.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-users',
            action='store_true',
            help='Skip creating demo users.',
        )

    def handle(self, *args, **options):
        self._seed_categories()
        if not options['no_users']:
            self._seed_users()
        self.stdout.write(self.style.SUCCESS('\n✓ Seed complete.'))

    def _seed_categories(self):
        from news.models import Category
        self.stdout.write('\nSeeding categories...')
        created = 0
        for data in CATEGORIES:
            _, was_created = Category.objects.get_or_create(
                name=data['name'],
                defaults={
                    'icon':     data['icon'],
                    'color':    data['color'],
                    'order':    data['order'],
                    'is_active': True,
                }
            )
            if was_created:
                created += 1
                self.stdout.write(f"  + {data['name']}")
            else:
                self.stdout.write(f"  = {data['name']} (exists)")
        self.stdout.write(
            self.style.SUCCESS(f'  → {created} categories created.')
        )

    def _seed_users(self):
        self.stdout.write('\nSeeding demo users...')
        created = 0
        for data in DEMO_USERS:
            if User.objects.filter(username=data['username']).exists():
                self.stdout.write(f"  = {data['username']} (exists)")
                continue

            user = User.objects.create_user(
                username=data['username'],
                email=data['email'],
                password=data['password'],
                first_name=data['first_name'],
                last_name=data['last_name'],
            )
            user.role         = data['role']
            user.is_staff     = data.get('is_staff', False)
            user.is_superuser = data.get('is_superuser', False)
            user.save()
            created += 1
            self.stdout.write(f"  + {data['username']}  [{data['role']}]")

        self.stdout.write(self.style.SUCCESS(f'  → {created} users created.'))
        if created:
            self.stdout.write('\n  Demo credentials:')
            for d in DEMO_USERS:
                self.stdout.write(
                    f"    {d['role']:16} | {d['username']:20} | {d['password']}"
                )
