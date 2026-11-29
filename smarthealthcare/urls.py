from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from health.admin_guard import protect_admin_login
from health.views import RateLimitedLoginView, signup_view

protect_admin_login()  # same login lock-out on the admin site

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("accounts/login/", RateLimitedLoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),  # POST only
    path("accounts/signup/", signup_view, name="signup"),
    path("", include("health.urls")),
]
