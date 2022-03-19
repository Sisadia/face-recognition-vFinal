from django.contrib import admin
from .models import ExtendedUser,CourseAttendance
# Register your models here.

admin.site.register(ExtendedUser)
admin.site.register(CourseAttendance)
