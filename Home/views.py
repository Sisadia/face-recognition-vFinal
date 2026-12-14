import base64
import csv
import json
import logging
import threading
import time

import cv2
import numpy as np
from django.conf import settings
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from Accounts.models import CourseAttendance, ExtendedUser
from Course.models import Course_m
from Home.face_engine import (
    AttendanceConsensusTracker,
    FaceRecognitionEngine,
    StudentGalleryItem,
    resolve_media_path,
)

logger = logging.getLogger(__name__)

# Per-session consensus trackers and cached engine instance for low-latency browser frames
_ENGINE_LOCK = threading.Lock()
_CACHED_ENGINE: FaceRecognitionEngine | None = None
_CACHED_GALLERY_SIGNATURE: tuple | None = None
_SESSION_TRACKERS: dict[str, AttendanceConsensusTracker] = {}


def invalidate_recognition_cache() -> None:
    """Clear the in-memory recognition engine cache after student enrollment changes."""
    global _CACHED_ENGINE, _CACHED_GALLERY_SIGNATURE
    with _ENGINE_LOCK:
        _CACHED_ENGINE = None
        _CACHED_GALLERY_SIGNATURE = None


def home(request):
    courses = Course_m.objects.all().order_by("course_name")
    enrolled_students_count = len(getAllStudentsInfo())
    today_attendance_count = CourseAttendance.objects.filter(
        time__date=timezone.localdate()
    ).count()
    return render(
        request,
        "Home/homedashboard.html",
        {
            "CourseData": courses,
            "enrolled_students_count": enrolled_students_count,
            "today_attendance_count": today_attendance_count,
        },
    )


def report(request):
    course_id = (request.GET.get("course_id") or "").strip()
    std_pk = (request.GET.get("student_id") or "").strip()
    student_code = (request.GET.get("student_code") or "").strip()
    date_filter = (request.GET.get("date") or "").strip()

    attendance_qs = CourseAttendance.objects.select_related("student", "course").order_by(
        "-time"
    )
    if course_id.isdigit():
        attendance_qs = attendance_qs.filter(course_id=int(course_id))
    if std_pk.isdigit():
        attendance_qs = attendance_qs.filter(student_id=int(std_pk))
    if student_code:
        attendance_qs = attendance_qs.filter(
            student__student_id__icontains=student_code
        )
    if date_filter:
        attendance_qs = attendance_qs.filter(time__date=date_filter)

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="attendance_report.csv"'
        writer = csv.writer(response)
        writer.writerow(["Student ID", "Student Name", "Course", "Date", "Time"])
        for record in attendance_qs:
            local_dt = timezone.localtime(record.time)
            writer.writerow(
                [
                    record.student.student_id or record.student_id,
                    record.student.name,
                    record.course.course_name,
                    local_dt.strftime("%Y-%m-%d"),
                    local_dt.strftime("%I:%M:%S %p"),
                ]
            )
        return response

    students = ExtendedUser.objects.filter(
        Q(user_role__isnull=True) | Q(user_role="") | Q(user_role="Student")
    ).order_by("name")

    return render(
        request,
        "Home/report.html",
        {
            "courses": Course_m.objects.all().order_by("course_name"),
            "students": students,
            "attendanceData": attendance_qs,
            "selected_course_id": course_id,
            "selected_student_id": std_pk,
            "selected_student_code": student_code,
            "selected_date": date_filter,
        },
    )


def markAttendance(std_id, course_id):
    student = get_object_or_404(ExtendedUser, id=std_id)
    course = get_object_or_404(Course_m, course_id=course_id)
    record = CourseAttendance(student=student, course=course, time=timezone.now())
    record.save()
    return record


def getAllStudentsInfo():
    """Return gallery items for all enrolled users that have a readable image file."""
    students = ExtendedUser.objects.exclude(image__isnull=True).exclude(image="")
    gallery_items = []
    for obj in students:
        resolved = resolve_media_path(obj.image, settings.BASE_DIR, settings.MEDIA_ROOT)
        if not resolved:
            continue
        gallery_items.append(
            StudentGalleryItem(
                id=obj.id,
                name=obj.name,
                image_paths=(resolved,),
                student_code=obj.student_id or "",
            )
        )
    return gallery_items


def isAttendanceGiven(std_id, course_id, target_date=None):
    """Check whether attendance has already been recorded for this student & course today."""
    day = target_date or timezone.localdate()
    return CourseAttendance.objects.filter(
        student_id=std_id,
        course_id=course_id,
        time__date=day,
    ).exists()


def _build_engine():
    return FaceRecognitionEngine(
        threshold=getattr(settings, "FACE_MATCH_THRESHOLD", 0.51),
        detect_scale=getattr(settings, "FACE_DETECT_SCALE", 0.5),
        encode_full_res=True,
        enforce_threshold=True,
        enroll_jitters=getattr(settings, "FACE_ENROLL_JITTERS", 5),
        cache_path=getattr(settings, "FACE_EMBEDDING_CACHE_PATH", None),
    )


def _get_ready_engine() -> tuple[FaceRecognitionEngine, int]:
    """Return an initialized FaceRecognitionEngine, reusing the in-memory gallery when unchanged."""
    global _CACHED_ENGINE, _CACHED_GALLERY_SIGNATURE
    gallery_items = getAllStudentsInfo()
    signature = tuple((item.id, item.name, item.image_paths) for item in gallery_items)

    with _ENGINE_LOCK:
        if _CACHED_ENGINE is not None and _CACHED_GALLERY_SIGNATURE == signature:
            return _CACHED_ENGINE, len(_CACHED_ENGINE.known_ids)

        engine = _build_engine()
        enrolled_count = engine.build_gallery(gallery_items, use_cache=True)
        _CACHED_ENGINE = engine
        _CACHED_GALLERY_SIGNATURE = signature
        return engine, enrolled_count


def openCamera(request):
    """Render the live in-browser webcam face recognition attendance page."""
    if request.method != "GET":
        return redirect("home")

    course_id = (request.GET.get("course_id") or "").strip()
    if not course_id.isdigit():
        messages.error(request, "Please select a valid course before starting detection.")
        return redirect("home")

    course = Course_m.objects.filter(course_id=int(course_id)).first()
    if course is None:
        messages.error(request, "Selected course was not found.")
        return redirect("home")

    engine, enrolled_count = _get_ready_engine()
    if enrolled_count == 0:
        messages.error(
            request,
            "No enrolled student faces could be loaded. Register at least one student with a clear face photo first.",
        )
        return redirect("home")

    today_records = (
        CourseAttendance.objects.filter(
            course=course,
            time__date=timezone.localdate(),
        )
        .select_related("student")
        .order_by("-time")
    )

    return render(
        request,
        "Home/detect.html",
        {
            "course": course,
            "enrolled_count": enrolled_count,
            "threshold": engine.threshold,
            "required_frames": getattr(settings, "FACE_CONSENSUS_FRAMES", 5),
            "today_records": today_records,
        },
    )


@require_POST
def recognize_frame_api(request):
    """Process a single browser webcam frame and return face matches + attendance updates."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    course_id_raw = str(payload.get("course_id") or "").strip()
    image_data = payload.get("image") or ""
    session_key = str(payload.get("session_id") or request.session.session_key or "default")

    if not course_id_raw.isdigit():
        return JsonResponse({"error": "Invalid course_id."}, status=400)
    course_pk = int(course_id_raw)
    if not Course_m.objects.filter(course_id=course_pk).exists():
        return JsonResponse({"error": "Course not found."}, status=404)

    if not image_data:
        return JsonResponse({"error": "Missing image frame."}, status=400)

    # Decode base64 JPEG/PNG data URL into BGR numpy array
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]
    try:
        raw_bytes = base64.b64decode(image_data)
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        frame_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    except Exception:
        return JsonResponse({"error": "Could not decode image frame."}, status=400)

    if frame_bgr is None or frame_bgr.size == 0:
        return JsonResponse({"error": "Empty or corrupted frame."}, status=400)

    engine, enrolled_count = _get_ready_engine()
    if enrolled_count == 0:
        return JsonResponse({"error": "No enrolled students available."}, status=400)

    required_frames = getattr(settings, "FACE_CONSENSUS_FRAMES", 5)
    tracker_key = f"{session_key}:{course_pk}"
    tracker = _SESSION_TRACKERS.get(tracker_key)
    if tracker is None or tracker.required_frames != required_frames:
        tracker = AttendanceConsensusTracker(required_frames=required_frames)
        _SESSION_TRACKERS[tracker_key] = tracker

    t0 = time.perf_counter()
    matches = engine.recognize_bgr(frame_bgr)
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    known_in_frame = {
        m.student_id for m in matches if m.is_known and m.student_id is not None
    }
    confirmed_ids = tracker.update(known_in_frame)

    newly_marked = []
    for sid in confirmed_ids:
        if not isAttendanceGiven(sid, course_pk):
            rec = markAttendance(sid, course_pk)
            newly_marked.append(
                {
                    "student_id": rec.student.student_id or str(rec.student_id),
                    "name": rec.student.name,
                    "time": timezone.localtime(rec.time).strftime("%I:%M:%S %p"),
                }
            )

    marked_today_qs = (
        CourseAttendance.objects.filter(
            course_id=course_pk,
            time__date=timezone.localdate(),
        )
        .select_related("student")
        .order_by("-time")
    )
    marked_ids = set()
    marked_today = []
    for rec in marked_today_qs:
        marked_ids.add(rec.student_id)
        marked_today.append(
            {
                "id": rec.student_id,
                "student_code": rec.student.student_id or str(rec.student_id),
                "name": rec.student.name,
                "time": timezone.localtime(rec.time).strftime("%I:%M:%S %p"),
            }
        )

    serialized_matches = []
    for m in matches:
        top, right, bottom, left = m.box
        streak = tracker._streaks.get(m.student_id, 0) if m.student_id else 0
        serialized_matches.append(
            {
                "student_id": m.student_id,
                "name": m.name,
                "distance": round(m.distance, 3),
                "is_known": m.is_known,
                "already_marked": (m.student_id in marked_ids) if m.student_id else False,
                "streak": min(streak, required_frames),
                "required_frames": required_frames,
                "box": {"top": top, "right": right, "bottom": bottom, "left": left},
            }
        )

    return JsonResponse(
        {
            "matches": serialized_matches,
            "newly_marked": newly_marked,
            "marked_today": marked_today,
            "latency_ms": latency_ms,
            "frame_width": int(frame_bgr.shape[1]),
            "frame_height": int(frame_bgr.shape[0]),
        }
    )
