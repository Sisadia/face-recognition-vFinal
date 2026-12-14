from django.urls import path
from . import views

urlpatterns = [
    path("add/", views.allocate_subject, name="add"),
    path("delete/<int:id>/", views.delete_faculty, name="delete"),
]
