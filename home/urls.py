from django.contrib.auth import views as auth_views
from django.urls import path

from .views import HomeView, UserCreateView

app_name = "home"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("register/", UserCreateView.as_view(), name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
]
