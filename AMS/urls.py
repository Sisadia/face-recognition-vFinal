from django.contrib import admin
from django.urls import path, include
from Accounts import views as users_view
from Home import views as home_view
from Attendance import views as Attendance_view

urlpatterns = [
    path('',home_view.home,name="home"),
    path('admin/', admin.site.urls),
    path('homepage/', users_view.home, name='homepage'),
    path('login/', users_view.login_view, name='login'),
    path('accounts/', include(('Accounts.urls', 'accounts'), namespace='accounts')),
    path('course/', include(('Course.urls', 'course'), namespace='course')),
    path('faculty/', include(('Faculty.urls', 'faculty'), namespace='faculty')),
    path('detect/', home_view.openCamera, name="detect"),
    path('report/', home_view.report, name="report"),
    path('show/', Attendance_view.attendance_show,name="attendanceshow"),   
]