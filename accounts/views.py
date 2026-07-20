from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin

from .forms import (
    LoginForm,
    RegisterForm,
    ProfileUpdateForm,
    CustomPasswordResetForm,
    CustomSetPasswordForm,
    UserRoleForm,
)
from .models import User


def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:home')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
        next_url = request.GET.get('next', 'core:home')
        return redirect(next_url)

    return render(request, 'accounts/login.html', {'form': form, 'title': 'Sign In'})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out.')
    return redirect('core:home')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('core:home')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f'Account created! Welcome to Verse News, {user.first_name}.')
        return redirect('core:home')

    return render(request, 'accounts/register.html', {'form': form, 'title': 'Create Account'})


@login_required
def profile_view(request):
    return render(request, 'accounts/profile.html', {
        'title': f'{request.user.get_full_name() or request.user.username} – Profile'
    })


@login_required
def profile_update_view(request):
    form = ProfileUpdateForm(
        request.POST or None,
        request.FILES or None,
        instance=request.user,
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Your profile has been updated.')
        return redirect('accounts:profile')

    return render(request, 'accounts/profile_update.html', {'form': form, 'title': 'Edit Profile'})


# --- Password Reset Views ---

class VNPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = 'accounts/password_reset.html'
    email_template_name = 'accounts/emails/password_reset_email.html'
    subject_template_name = 'accounts/emails/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')
    extra_context = {'title': 'Reset Password'}


class VNPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'
    extra_context = {'title': 'Reset Email Sent'}


class VNPasswordResetConfirmView(PasswordResetConfirmView):
    form_class = CustomSetPasswordForm
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')
    extra_context = {'title': 'Set New Password'}


class VNPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'
    extra_context = {'title': 'Password Reset Complete'}


# ─────────────────────────────────────────────────────────────────
#  Admin – User Role Management
# ─────────────────────────────────────────────────────────────────

@login_required
def user_management(request):
    """Admin-only view to list all users and assign roles."""
    if not request.user.role == 'admin':
        messages.error(request, 'Only admins can access user management.')
        return redirect('news:dashboard')

    users = User.objects.order_by('-date_joined').all()
    return render(request, 'accounts/user_management.html', {
        'title': 'User Management',
        'users': users,
    })


@login_required
def user_role_update(request, pk):
    """Admin-only: update a single user's role."""
    if not request.user.role == 'admin':
        messages.error(request, 'Only admins can change user roles.')
        return redirect('news:dashboard')

    target = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        form = UserRoleForm(request.POST, instance=target)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'{target.get_full_name() or target.username} is now a '
                f'{target.get_role_display()}.'
            )
        else:
            messages.error(request, 'Invalid role selection.')

    return redirect('accounts:user_management')
