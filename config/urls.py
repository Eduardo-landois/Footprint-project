from django.contrib import admin
from django.urls import include, path

from accounts import views as account_views

urlpatterns = [
    path("", account_views.home, name="home"),
    path("admin/", admin.site.urls),
    # Our account pages (signup, profile, manage users)
    path("accounts/", include("accounts.urls")),
    # Django's built-in login/logout pages
    path("accounts/", include("django.contrib.auth.urls")),
    # Log, list, edit and delete runs
    path("runs/", include("activities.urls")),
    # List and view challenges
    path("challenges/", include("challenges.urls")),
    # Personal running stats
    path("stats/", include("stats.urls")),
    # Feed of recent runs
    path("feed/", include("feed.urls")),
]
