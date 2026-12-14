from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import ExtendedUser
from Accounts.views import base_template
from Course.models import Course_m
from Faculty.models import Faculty


def allocate_subject(request):
    """Allocate a course and semester to a faculty member."""
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    if request.method == "POST":
        course_id = (request.POST.get("course_id") or "").strip()
        course_name = (request.POST.get("course_name") or "").strip()
        faculty_name = (request.POST.get("faculty_name") or "").strip()
        semester_name = (request.POST.get("semester_name") or "").strip()

        if not course_name and course_id.isdigit():
            course = Course_m.objects.filter(course_id=int(course_id)).first()
            if course is not None:
                course_name = course.course_name

        if not (course_name and faculty_name and semester_name):
            messages.error(request, "Please select a course and fill in all fields.")
        elif Faculty.objects.filter(
            faculty_name__iexact=faculty_name,
            course_name=course_name,
            semester_name__iexact=semester_name,
        ).exists():
            messages.warning(
                request,
                f"'{faculty_name}' is already allocated to '{course_name}' ({semester_name}).",
            )
        else:
            Faculty.objects.create(
                course_name=course_name,
                semester_name=semester_name,
                faculty_name=faculty_name,
            )
            messages.success(request, "Subject allocated to faculty successfully!")

    context = {
        "CourseData": Course_m.objects.all().order_by("course_name"),
        "UserData": ExtendedUser.objects.all(),
        "FacultyData": Faculty.objects.all().order_by("-id"),
        "BaseTemplate": base_template(request),
    }
    return render(request, "faculty_mgmt.html", context)


def delete_faculty(request, id):
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    record = get_object_or_404(Faculty, id=id)
    record.delete()
    messages.success(request, "Faculty allocation removed.")
    return redirect("faculty:add")
