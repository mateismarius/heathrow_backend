from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="auth-login"),
    path("logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("me/", views.MeView.as_view(), name="auth-me"),
    path("change-password/", views.ChangePasswordView.as_view(), name="auth-change-password"),
    path("users/", views.UserListCreateView.as_view(), name="user-list"),
    path("users/<uuid:pk>/", views.UserDetailView.as_view(), name="user-detail"),
    path("supplier-tokens/", views.SupplierTokenListCreateView.as_view(), name="supplier-token-list"),
    path("supplier-tokens/<uuid:pk>/", views.SupplierTokenDetailView.as_view(), name="supplier-token-detail"),
    path("supplier-tokens/verify/", views.SupplierTokenVerifyView.as_view(), name="supplier-token-verify"),
]
