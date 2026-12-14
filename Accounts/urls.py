from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("update_profile/", views.update_profile, name="update_profile"),
    path("add_user/", views.register, name="add_user"),
    path("delete_student/<int:id>/", views.delete_student, name="delete_student"),
    path("student_photo/<int:id>/", views.student_photo, name="student_photo"),
    path("logout/", views.logout_view, name="logout"),
]
