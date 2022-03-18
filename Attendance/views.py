from django.http import HttpResponseRedirect
from django.shortcuts import render
from Accounts.models import Attendance, ExtendedUser

from .filters import AttendanceFilter

# Create your views here.



def attendance_show(request):
    attendance_list = Attendance.objects.all()
    extendeduserdata = ExtendedUser.objects.all()
    print(attendance_list)
    print(extendeduserdata)
    return render(request,'Attendance/main.html',{"attendance_list": attendance_list},{"extendeduserdata":extendeduserdata})
   