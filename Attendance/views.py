from django.shortcuts import render

from Accounts.models import CourseAttendance, ExtendedUser


def attendance_show(request):
    attendance_list = CourseAttendance.objects.select_related("student", "course").order_by(
        "-time"
    )
    extendeduserdata = ExtendedUser.objects.all()
    return render(
        request,
        "Attendance/main.html",
        {
            "attendance_list": attendance_list,
            "extendeduserdata": extendeduserdata,
        },
    )
