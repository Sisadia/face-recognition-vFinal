import django_filters

from Accounts.models import CourseAttendance
from Accounts.models import Attendance

class AttendanceFilter(django_filters.FilterSet):
    class Meta:
        model = CourseAttendance
        fields = '__all__'