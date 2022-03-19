from django.contrib import messages
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from Accounts.models import ExtendedUser
from Course.models import Course_m
from Faculty.models import Faculty


# For Deciding BaseTemplate For Page.
def base_template(request):
    UserRole = ExtendedUser.objects.filter(user_id = request.user.id).values('user_role')
    if UserRole[0]['user_role'] == 'Faculty':
        BaseTemplate = 'faculty_panel.html'
    elif UserRole[0]['user_role'] == 'Admin':
        BaseTemplate = 'admin_panel.html'
    return BaseTemplate

#For Allocating Subject To Respected Faculty
def allocate_subject(request):
    if request.user.is_active:
        CourseData = Course_m.objects.all()
        UserData = ExtendedUser.objects.all()
        # FacultyData = Faculty.objects.all()
        BaseTemplate = base_template(request)
        context = {'CourseData' : CourseData,'UserData' : UserData,  'BaseTemplate' : BaseTemplate}

        if request.method == 'POST':
            if request.POST.get('course_name') is not None and request.POST.get('faculty_name') is not None and request.POST.get('semester_name') is not None:
                course_name = request.POST.get('course_name')
                faculty_name = request.POST.get('faculty_name')
                semester_name = request.POST.get('semester_name')
                FacultyRecord = Faculty(course_name=course_name, semester_name=semester_name,faculty_name=faculty_name)
                FacultyRecord.save()
                messages.success(request, "Subject Allocated To Faculty Successfully!!")
                return render(request, "faculty_mgmt.html", context)
            else:
                messages.error(request, "Please Select Proper options From Dropdown!!")
                return render(request, "faculty_mgmt.html", context)
        else:
            BaseTemplate = base_template(request)
            return render(request, "faculty_mgmt.html", context)
    else:
        return redirect("/")
