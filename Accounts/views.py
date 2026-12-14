import cv2
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.core.files.storage import FileSystemStorage
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import cache_control

from Accounts.models import CourseAttendance, ExtendedUser
from Course.models import Course_m
from Faculty.models import Faculty
from Home.face_engine import encode_rgb_image, load_image_rgb, resolve_media_path
from Home.views import invalidate_recognition_cache


def base_template(request):
    """Select the dashboard base template for the authenticated user."""
    return "admin_panel.html"


def _students_queryset():
    return ExtendedUser.objects.filter(
        Q(user_role__isnull=True) | Q(user_role="") | Q(user_role="Student")
    ).order_by("-id")


def home(request):
    if not request.user.is_authenticated:
        return redirect("login")

    today = timezone.localdate()
    recent_attendance = (
        CourseAttendance.objects.select_related("student", "course")
        .order_by("-time")[:10]
    )
    return render(
        request,
        "home.html",
        {
            "BaseTemplate": base_template(request),
            "total_courses": Course_m.objects.count(),
            "total_students": _students_queryset().count(),
            "total_faculty": Faculty.objects.count(),
            "today_attendance_count": CourseAttendance.objects.filter(
                time__date=today
            ).count(),
            "total_attendance_count": CourseAttendance.objects.count(),
            "recent_attendance": recent_attendance,
            "courses": Course_m.objects.all().order_by("course_name"),
        },
    )


def register(request):
    course_data = Course_m.objects.all().order_by("course_name")
    is_admin_flow = request.user.is_authenticated and request.user.is_active
    context = {"CourseData": course_data}
    if is_admin_flow:
        context["BaseTemplate"] = base_template(request)
        context["StudentsData"] = _students_queryset()

    template_name = "add_user.html" if is_admin_flow else "registration.html"

    if request.method != "POST":
        return render(request, template_name, context)

    email = (request.POST.get("email") or "").strip()
    name = (request.POST.get("name") or "").strip()
    student_id = (request.POST.get("student_id") or "").strip() or None
    username = (
        (request.POST.get("username") or "").strip()
        or (f"student_{student_id}" if student_id else "")
        or email
    )

    if not username or not email or not name:
        messages.error(request, "Name and Email are required.")
        return render(request, template_name, context)

    if not is_admin_flow:
        password1 = request.POST.get("password1") or ""
        password2 = request.POST.get("password2") or ""
        if not password1 or password1 != password2:
            messages.error(request, "Passwords do not match.")
            return render(request, template_name, context)
    else:
        password1 = None

    if User.objects.filter(username=username).exists():
        messages.error(request, "Username or Student ID has already been registered.")
        return render(request, template_name, context)

    if ExtendedUser.objects.filter(email=email).exists():
        messages.error(request, "Email has already been registered.")
        return render(request, template_name, context)

    image_path = None
    face_warning = False
    image_file = request.FILES.get("image")
    if image_file is not None:
        fs = FileSystemStorage()
        image_path = fs.save(image_file.name, image_file)
        resolved = resolve_media_path(image_path, settings.BASE_DIR, settings.MEDIA_ROOT)
        if resolved:
            rgb = load_image_rgb(resolved)
            if rgb is None or encode_rgb_image(rgb, num_jitters=1) is None:
                face_warning = True

    user = User.objects.create_user(username=username, email=email, password=password1)
    extended_user = ExtendedUser(
        user_role=request.POST.get("user_role") or ("Student" if is_admin_flow else None),
        name=name,
        email=email,
        image=image_path,
        student_id=student_id,
        course_name=request.POST.get("course_name"),
        semester_name=request.POST.get("semester_name"),
        user=user,
    )
    extended_user.save()
    invalidate_recognition_cache()

    if is_admin_flow:
        if face_warning:
            messages.warning(
                request,
                f"Student '{name}' was saved, but no clear face was detected in the uploaded image. Consider uploading a front-facing photo.",
            )
        else:
            messages.success(request, f"Student '{name}' registered successfully!")
        context["StudentsData"] = _students_queryset()
        return render(request, "add_user.html", context)
    return redirect("/accounts/login")


def delete_student(request, id):
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    student = get_object_or_404(ExtendedUser, id=id)
    student_name = student.name
    linked_user = student.user
    student.delete()
    if linked_user and not linked_user.is_superuser and linked_user.id != request.user.id:
        linked_user.delete()
    invalidate_recognition_cache()
    messages.success(request, f"Student '{student_name}' removed.")
    return redirect("accounts:add_user")


def student_photo(request, id):
    """Serve any student photo (including HEIC) as a browser-compatible JPEG thumbnail."""
    student = get_object_or_404(ExtendedUser, id=id)
    resolved = resolve_media_path(student.image, settings.BASE_DIR, settings.MEDIA_ROOT)
    if not resolved:
        raise Http404("Student photo not found.")

    rgb = load_image_rgb(resolved, max_dim=320)
    if rgb is None:
        raise Http404("Unreadable student photo.")

    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        raise Http404("Could not encode thumbnail.")
    return HttpResponse(buf.tobytes(), content_type="image/jpeg")


def login_view(request):
    if request.user.is_authenticated:
        return redirect("homepage")

    if request.method == "POST":
        identifier = (request.POST.get("email") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=identifier, password=password)

        # Allow logging in with email address as well as username
        if user is None and "@" in identifier:
            matched_user = User.objects.filter(email__iexact=identifier).first()
            if matched_user is not None:
                user = authenticate(
                    request, username=matched_user.username, password=password
                )

        if user is not None:
            login(request, user)
            return redirect("homepage")
        messages.error(request, "Invalid username/email or password.")
    return render(request, "login.html", {})


def update_profile(request):
    if not (request.user.is_authenticated and request.user.is_active):
        return redirect("login")

    profile_data = ExtendedUser.objects.filter(user_id=request.user.id).first()
    if profile_data is None:
        default_name = request.user.get_full_name() or request.user.username
        default_email = request.user.email or f"{request.user.username}@local.invalid"
        profile_data = ExtendedUser(
            user=request.user,
            user_role="Admin",
            name=default_name,
            email=default_email,
        )

    if request.method == "POST":
        name = (request.POST.get("name") or "").strip()
        email = (request.POST.get("email") or "").strip()
        password = (request.POST.get("password") or "").strip()

        if not name or not email:
            messages.error(request, "Name and Email are required.")
        elif (
            ExtendedUser.objects.filter(email=email)
            .exclude(user_id=request.user.id)
            .exists()
        ):
            messages.error(request, "That email is already used by another account.")
        else:
            user_obj = User.objects.get(id=request.user.id)
            user_obj.email = email
            if password:
                user_obj.set_password(password)
            user_obj.save()
            if password:
                update_session_auth_hash(request, user_obj)

            ExtendedUser.objects.update_or_create(
                user=user_obj,
                defaults={
                    "name": name,
                    "email": email,
                    "user_role": profile_data.user_role or "Admin",
                },
            )
            profile_data = ExtendedUser.objects.get(user=user_obj)
            messages.success(request, "Profile updated successfully!")

    return render(
        request,
        "update_profile.html",
        {"ProfileData": profile_data, "BaseTemplate": base_template(request)},
    )


@cache_control(no_cache=True, must_revalidate=True)
def logout_view(request):
    logout(request)
    return redirect("/")
