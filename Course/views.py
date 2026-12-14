from django.contrib import messages
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import ExtendedUser
from Accounts.views import base_template
from Course.models import Course_m


def add_course(request):
    """Insert a new course into the database."""
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    user_data = ExtendedUser.objects.all()
    course_data = Course_m.objects.all().order_by("-course_id")
    context = {
        "UserData": user_data,
        "CourseData": course_data,
        "BaseTemplate": base_template(request),
    }

    if request.method == "POST":
        course_name = (request.POST.get("course_name") or "").strip()
        course_code = (request.POST.get("course_code") or "").strip() or None
        semester_name = (request.POST.get("semester_name") or "").strip() or None

        if not course_name:
            messages.error(request, "Please Fill Required Fields!!")
            return render(request, "course_mgmt.html", context)

        if Course_m.objects.filter(course_name=course_name).exists():
            messages.error(request, "Course Already Declared!!")
            return render(request, "course_mgmt.html", context)

        try:
            Course_m.objects.create(
                course_name=course_name,
                course_code=course_code,
                semester_name=semester_name,
            )
            messages.success(request, "Course Inserted Successfully!!")
        except IntegrityError:
            messages.error(request, "Course Name or Code Already Exists!!")

    return render(request, "course_mgmt.html", context)


def update_course(request, id):
    """Update an existing course record."""
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    if request.method == "POST":
        course = get_object_or_404(Course_m, course_id=id)
        course_name = (request.POST.get("course_name") or "").strip()
        course_code = (request.POST.get("course_code") or "").strip() or None
        semester_name = (request.POST.get("semester_name") or "").strip() or None

        if not course_name:
            messages.error(request, "Please Fill Required Fields!!")
            return redirect("/course/add")

        if Course_m.objects.filter(course_name=course_name).exclude(course_id=id).exists():
            messages.error(request, "Course Already Declared!!")
            return redirect("/course/add")

        course.course_name = course_name
        course.course_code = course_code
        course.semester_name = semester_name
        try:
            course.save()
            messages.success(request, "Course Updated Successfully!!")
        except IntegrityError:
            messages.error(request, "Course Code Already Exists!!")

    return redirect("/course/add")


def delete_course(request, id):
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    Course_m.objects.filter(course_id=id).delete()
    messages.success(request, "Course Deleted Successfully!!")
    return redirect("/course/add")


def search_course(request, id):
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    course = get_object_or_404(Course_m, course_id=id)
    return render(
        request,
        "course_mgmt.html",
        {
            "UserData": ExtendedUser.objects.all(),
            "CourseData": Course_m.objects.all().order_by("-course_id"),
            "CourseSearch": course,
            "BaseTemplate": base_template(request),
        },
    )
