from django.contrib import admin
from .models import ExtendedUser, Attendance
# Register your models here.

admin.site.register(ExtendedUser)
admin.site.register(Attendance)
