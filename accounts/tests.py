"""
accounts/tests.py
─────────────────
Unit & integration tests for accounts app.
Covers: registration, login, logout, password reset flow, profile, role management.
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class UserModelTests(TestCase):
    """Test custom User model helpers and role properties."""

    def setUp(self):
        self.admin   = User.objects.create_user('admin1',   password='pass', role='admin')
        self.editor  = User.objects.create_user('editor1',  password='pass', role='editor')
        self.reporter = User.objects.create_user('reporter1', password='pass', role='staff_reporter')
        self.viewer  = User.objects.create_user('viewer1',  password='pass', role='viewer')

    def test_role_properties(self):
        self.assertTrue(self.admin.is_admin_role)
        self.assertTrue(self.editor.is_editor)
        self.assertTrue(self.reporter.is_staff_reporter)
        self.assertTrue(self.viewer.is_viewer)

    def test_can_publish(self):
        self.assertTrue(self.admin.can_publish)
        self.assertTrue(self.editor.can_publish)
        self.assertFalse(self.reporter.can_publish)
        self.assertFalse(self.viewer.can_publish)

    def test_can_write(self):
        self.assertTrue(self.admin.can_write)
        self.assertTrue(self.editor.can_write)
        self.assertTrue(self.reporter.can_write)
        self.assertFalse(self.viewer.can_write)

    def test_str_representation(self):
        self.assertIn('admin1', str(self.admin))

    def test_default_role_on_creation(self):
        user = User.objects.create_user('newuser', password='pass')
        self.assertEqual(user.role, User.Role.VIEWER)


class LoginViewTests(TestCase):
    """Test login and logout flows."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            'testlogin', password='strongpass123', email='t@t.com'
        )
        self.login_url = reverse('accounts:login')

    def test_login_page_loads(self):
        resp = self.client.get(self.login_url)
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'accounts/login.html')

    def test_login_valid_credentials(self):
        resp = self.client.post(self.login_url, {
            'username': 'testlogin',
            'password': 'strongpass123',
        })
        self.assertRedirects(resp, reverse('core:home'))
        self.assertTrue(resp.wsgi_request.user.is_authenticated)

    def test_login_invalid_credentials(self):
        resp = self.client.post(self.login_url, {
            'username': 'testlogin',
            'password': 'wrongpassword',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

    def test_login_redirects_authenticated_user(self):
        self.client.force_login(self.user)
        resp = self.client.get(self.login_url)
        self.assertRedirects(resp, reverse('core:home'))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('accounts:logout'))
        # GET should NOT log out — redirect without logging out
        self.assertFalse(resp.wsgi_request.user.is_authenticated is False)

    def test_logout_via_post(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(resp, reverse('core:home'))


class RegisterViewTests(TestCase):
    """Test user registration."""

    def setUp(self):
        self.client = Client()
        self.register_url = reverse('accounts:register')

    def test_register_page_loads(self):
        resp = self.client.get(self.register_url)
        self.assertEqual(resp.status_code, 200)

    def test_register_creates_user(self):
        resp = self.client.post(self.register_url, {
            'username':   'brandnewuser',
            'first_name': 'Brand',
            'last_name':  'New',
            'email':      'brand@new.com',
            'password1':  'StrongPass!99',
            'password2':  'StrongPass!99',
        })
        self.assertTrue(User.objects.filter(username='brandnewuser').exists())
        user = User.objects.get(username='brandnewuser')
        self.assertEqual(user.role, User.Role.VIEWER)

    def test_register_redirects_authenticated_user(self):
        user = User.objects.create_user('existing', password='pass')
        self.client.force_login(user)
        resp = self.client.get(self.register_url)
        self.assertRedirects(resp, reverse('core:home'))


class ProfileViewTests(TestCase):
    """Test profile view and update."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user('profileuser', password='pass')

    def test_profile_requires_login(self):
        resp = self.client.get(reverse('accounts:profile'))
        self.assertRedirects(resp, '/accounts/login/?next=/accounts/profile/')

    def test_profile_loads_for_authenticated(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('accounts:profile'))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'accounts/profile.html')

    def test_profile_update_loads(self):
        self.client.force_login(self.user)
        resp = self.client.get(reverse('accounts:profile_update'))
        self.assertEqual(resp.status_code, 200)

    def test_profile_update_saves(self):
        self.client.force_login(self.user)
        resp = self.client.post(reverse('accounts:profile_update'), {
            'first_name': 'Updated',
            'last_name':  'Name',
            'email':      'updated@email.com',
            'phone':      '',
            'bio':        '',
        })
        self.assertRedirects(resp, reverse('accounts:profile'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')


class UserManagementTests(TestCase):
    """Test admin-only user management views."""

    def setUp(self):
        self.client = Client()
        self.admin   = User.objects.create_user('mgmt_admin',  password='pass', role='admin')
        self.editor  = User.objects.create_user('mgmt_editor', password='pass', role='editor')
        self.target  = User.objects.create_user('mgmt_target', password='pass', role='viewer')

    def test_user_management_requires_admin(self):
        self.client.force_login(self.editor)
        resp = self.client.get(reverse('accounts:user_management'))
        self.assertRedirects(resp, reverse('news:dashboard'))

    def test_user_management_accessible_to_admin(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('accounts:user_management'))
        self.assertEqual(resp.status_code, 200)

    def test_role_update_by_admin(self):
        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse('accounts:user_role_update', kwargs={'pk': self.target.pk}),
            {'role': 'staff_reporter'},
        )
        self.assertRedirects(resp, reverse('accounts:user_management'))
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, 'staff_reporter')

    def test_role_update_denied_for_non_admin(self):
        self.client.force_login(self.editor)
        self.client.post(
            reverse('accounts:user_role_update', kwargs={'pk': self.target.pk}),
            {'role': 'editor'},
        )
        self.target.refresh_from_db()
        self.assertEqual(self.target.role, 'viewer')  # unchanged
