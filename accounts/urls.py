from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('profile/edit/', views.profile_update_view, name='profile_update'),
    # Admin: user role management
    path('users/', views.user_management, name='user_management'),
    path('users/<int:pk>/role/', views.user_role_update, name='user_role_update'),
    # Password reset
    path('password-reset/', views.VNPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', views.VNPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password-reset/confirm/<uidb64>/<token>/',
         views.VNPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset/complete/', views.VNPasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
