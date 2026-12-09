from django.urls import path
from . import views

urlpatterns = [
    path("", views.book_list_view, name="book_list"),
    path("books/<int:pk>/", views.book_detail_view, name="book_detail"),
    path("books/new/", views.book_create_view, name="book_create"),
    path("books/<int:pk>/edit/", views.book_update_view, name="book_update"),
    path("books/<int:pk>/delete/", views.book_delete_view, name="book_delete"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.CustomLoginView.as_view(), name="login"),
    path("logout/", views.CustomLogoutView.as_view(), name="logout"),
    path("profile/", views.profile_view, name="profile"),
]