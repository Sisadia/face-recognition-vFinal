from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from Accounts import views as users_view
from Attendance import views as Attendance_view
from Home import views as home_view

urlpatterns = [
    path("", home_view.home, name="home"),
    path("admin/", admin.site.urls),
    path("homepage/", users_view.home, name="homepage"),
    path("login/", users_view.login_view, name="login"),
    path("accounts/", include(("Accounts.urls", "accounts"), namespace="accounts")),
    path("course/", include(("Course.urls", "course"), namespace="course")),
    path("faculty/", include(("Faculty.urls", "faculty"), namespace="faculty")),
    path("detect/", home_view.openCamera, name="detect"),
    path("api/recognize/", home_view.recognize_frame_api, name="api_recognize"),
    path("report/", home_view.report, name="report"),
    path("show/", Attendance_view.attendance_show, name="attendanceshow"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
