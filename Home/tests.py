from datetime import timedelta
import base64
import json
from pathlib import Path
import tempfile

import cv2
import numpy as np
from django.conf import settings
from django.contrib.auth.models import User
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from Accounts.models import CourseAttendance, ExtendedUser
from Course.models import Course_m
from Faculty.models import Faculty
from Home.face_engine import (
    AttendanceConsensusTracker,
    EmbeddingCache,
    FaceRecognitionEngine,
    StudentGalleryItem,
    resolve_media_path,
)
from Home.views import isAttendanceGiven, markAttendance


class FaceEngineUnitTests(TestCase):
    def test_open_set_threshold_rejects_unknown_embeddings(self):
        known_vec = np.zeros(128, dtype=np.float64)
        known_vec[0] = 1.0

        # Close probe (distance = 0.2) vs far unknown probe (distance = 0.85)
        close_probe = known_vec.copy()
        close_probe[1] = 0.20

        far_probe = known_vec.copy()
        far_probe[1] = 0.85

        upgraded = FaceRecognitionEngine(threshold=0.50, enforce_threshold=True)
        upgraded.load_gallery_from_embeddings([101], ["Alice"], np.vstack([known_vec]))

        sid, name, dist, is_known = upgraded.match_embedding(close_probe)
        self.assertTrue(is_known)
        self.assertEqual(sid, 101)
        self.assertEqual(name, "Alice")
        self.assertAlmostEqual(dist, 0.20, places=4)

        sid_u, name_u, dist_u, is_known_u = upgraded.match_embedding(far_probe)
        self.assertFalse(is_known_u)
        self.assertIsNone(sid_u)
        self.assertEqual(name_u, "UNKNOWN")
        self.assertAlmostEqual(dist_u, 0.85, places=4)

        # Confirm baseline behavior (enforce_threshold=False) falsely accepts unknowns
        baseline = FaceRecognitionEngine(threshold=0.50, enforce_threshold=False)
        baseline.load_gallery_from_embeddings([101], ["Alice"], np.vstack([known_vec]))
        sid_b, _, _, is_known_b = baseline.match_embedding(far_probe)
        self.assertTrue(is_known_b)
        self.assertEqual(sid_b, 101)

    def test_consensus_tracker_requires_consecutive_frames(self):
        tracker = AttendanceConsensusTracker(required_frames=3)
        self.assertEqual(tracker.update([1]), set())
        self.assertEqual(tracker.update([1]), set())
        # Drop frame -> streak resets
        self.assertEqual(tracker.update([]), set())
        self.assertEqual(tracker.update([1]), set())
        self.assertEqual(tracker.update([1]), set())
        self.assertEqual(tracker.update([1]), {1})

    def test_resolve_media_path_handles_legacy_and_missing(self):
        biden_file = Path(settings.MEDIA_ROOT) / "biden.jpg"
        if biden_file.is_file():
            self.assertEqual(
                resolve_media_path("/media/biden.jpg", settings.BASE_DIR, settings.MEDIA_ROOT),
                str(biden_file),
            )
            self.assertEqual(
                resolve_media_path("biden.jpg", settings.BASE_DIR, settings.MEDIA_ROOT),
                str(biden_file),
            )
            # Simulate a Django FieldFile whose .path raises SuspiciousFileOperation
            u = User.objects.create_user(username="legacy_media_u", email="legacy@example.com")
            ext = ExtendedUser.objects.create(
                user=u, name="Legacy", email="legacy@example.com", image="/media/biden.jpg"
            )
            self.assertEqual(
                resolve_media_path(ext.image, settings.BASE_DIR, settings.MEDIA_ROOT),
                str(biden_file),
            )
        self.assertIsNone(
            resolve_media_path("/media/does_not_exist.jpg", settings.BASE_DIR, settings.MEDIA_ROOT)
        )

    def test_embedding_cache_and_real_media_recognition(self):
        biden_file = Path(settings.MEDIA_ROOT) / "biden.jpg"
        if not biden_file.is_file():
            self.skipTest("Sample media/biden.jpg not present")

        with tempfile.TemporaryDirectory() as tmpdir:
            cache_path = Path(tmpdir) / "cache.npz"
            students = [
                StudentGalleryItem(id=1, name="Biden", image_paths=(str(biden_file),)),
            ]

            engine = FaceRecognitionEngine(
                threshold=0.51,
                detect_scale=0.5,
                encode_full_res=True,
                enroll_jitters=1,
                cache_path=cache_path,
            )
            count = engine.build_gallery(students, use_cache=True)
            self.assertEqual(count, 1)
            self.assertTrue(cache_path.is_file())

            # Warm load from cache
            cached = EmbeddingCache(cache_path).load(students, num_jitters=1)
            self.assertIsNotNone(cached)

            # Recognize Biden as known
            biden_bgr = cv2.imread(str(biden_file))
            biden_matches = engine.recognize_bgr(biden_bgr)
            self.assertTrue(any(m.is_known and m.student_id == 1 for m in biden_matches))

            # If a second distinct person image exists (e.g., yasin.png), verify UNKNOWN rejection
            other_file = Path(settings.MEDIA_ROOT) / "yasin.png"
            if other_file.is_file():
                other_bgr = cv2.imread(str(other_file))
                other_matches = engine.recognize_bgr(other_bgr)
                self.assertTrue(len(other_matches) >= 1)
                self.assertTrue(all(not m.is_known and m.name == "UNKNOWN" for m in other_matches))


class DjangoAppRegressionTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username="admin_test",
            email="admin@example.com",
            password="password123",
        )
        self.admin_ext = ExtendedUser.objects.create(
            user=self.admin_user,
            user_role="Admin",
            name="Admin User",
            email="admin@example.com",
        )
        self.student_user = User.objects.create_user(
            username="student_test",
            email="student@example.com",
        )
        self.student_ext = ExtendedUser.objects.create(
            user=self.student_user,
            user_role="Student",
            name="Alice Rahman",
            email="student@example.com",
            student_id="CSE-2020-01",
        )
        self.course = Course_m.objects.create(
            course_name="Machine Learning",
            course_code="CSE401",
            semester_name="Fall2022",
        )

    def test_daily_attendance_scoping(self):
        yesterday = timezone.now() - timedelta(days=1)
        CourseAttendance.objects.create(
            student=self.student_ext,
            course=self.course,
            time=yesterday,
        )
        # Yesterday's attendance must NOT block today's attendance
        self.assertFalse(isAttendanceGiven(self.student_ext.id, self.course.course_id))

        markAttendance(self.student_ext.id, self.course.course_id)
        self.assertTrue(isAttendanceGiven(self.student_ext.id, self.course.course_id))

    def test_report_filters_by_student_code_and_course(self):
        markAttendance(self.student_ext.id, self.course.course_id)
        resp = self.client.get(
            "/report/",
            {"student_code": "CSE-2020-01", "course_id": str(self.course.course_id)},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Alice Rahman")
        self.assertContains(resp, "CSE-2020-01")

        resp_miss = self.client.get("/report/", {"student_code": "NONEXISTENT"})
        self.assertEqual(resp_miss.status_code, 200)
        self.assertEqual(resp_miss.context["attendanceData"].count(), 0)
        self.assertNotContains(resp_miss, "CSE-2020-01")

    def test_attendance_show_endpoint_no_name_error(self):
        markAttendance(self.student_ext.id, self.course.course_id)
        resp = self.client.get("/show/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Alice Rahman")

    def test_admin_student_registration_without_username_field(self):
        self.client.force_login(self.admin_user)
        resp = self.client.post(
            "/accounts/add_user/",
            {
                "course_name": self.course.course_name,
                "semester_name": "Fall2022",
                "name": "Bob Karim",
                "student_id": "CSE-2020-02",
                "email": "bob@example.com",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(ExtendedUser.objects.filter(student_id="CSE-2020-02").exists())

    def test_faculty_allocation_accepts_course_id(self):
        self.client.force_login(self.admin_user)
        resp = self.client.post(
            "/faculty/add/",
            {
                "course_id": str(self.course.course_id),
                "faculty_name": "Dr. Hasan",
                "semester_name": "Fall2022",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(
            Faculty.objects.filter(
                faculty_name="Dr. Hasan",
                course_name="Machine Learning",
                semester_name="Fall2022",
            ).exists()
        )

    def test_course_create_and_update_preserves_code_and_semester(self):
        self.client.force_login(self.admin_user)
        resp = self.client.post(
            "/course/add/",
            {
                "course_name": "Computer Vision",
                "course_code": "CSE409",
                "semester_name": "Fall2022",
            },
        )
        self.assertEqual(resp.status_code, 200)
        created = Course_m.objects.get(course_name="Computer Vision")
        self.assertEqual(created.course_code, "CSE409")
        self.assertEqual(created.semester_name, "Fall2022")

        # Update in place without duplicating
        self.client.post(
            f"/course/update/{created.course_id}",
            {
                "course_name": "Computer Vision II",
                "course_code": "CSE410",
                "semester_name": "Spring2023",
            },
        )
        created.refresh_from_db()
        self.assertEqual(created.course_name, "Computer Vision II")
        self.assertEqual(created.course_code, "CSE410")
        self.assertEqual(Course_m.objects.filter(course_code="CSE410").count(), 1)

    def test_detect_redirects_safely_on_invalid_course(self):
        resp = self.client.get("/detect/")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], "/")

    def test_report_csv_export(self):
        markAttendance(self.student_ext.id, self.course.course_id)
        resp = self.client.get("/report/", {"export": "csv"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "text/csv")
        body = resp.content.decode("utf-8")
        self.assertIn("Student ID,Student Name,Course,Date,Time", body)
        self.assertIn("CSE-2020-01", body)
        self.assertIn("Alice Rahman", body)

    def test_dashboard_homepage_renders_live_stats(self):
        self.client.force_login(self.admin_user)
        resp = self.client.get("/homepage/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["total_courses"], 1)
        self.assertEqual(resp.context["total_students"], 1)

    def test_superuser_without_extendeduser_can_update_profile_and_stay_logged_in(self):
        su = User.objects.create_superuser(
            username="fresh_su",
            email="su@example.com",
            password="oldpassword123",
        )
        self.client.force_login(su)
        resp = self.client.post(
            "/accounts/update_profile/",
            {
                "name": "Fresh Superuser",
                "email": "su_new@example.com",
                "password": "newpassword456",
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(
            ExtendedUser.objects.filter(user=su, name="Fresh Superuser", email="su_new@example.com").exists()
        )
        # Session auth hash must be preserved (still authenticated)
        self.assertEqual(self.client.get("/homepage/").status_code, 200)

    def test_delete_student_and_faculty_and_duplicate_faculty_prevention(self):
        self.client.force_login(self.admin_user)
        # Duplicate faculty allocation should only create one record
        payload = {
            "course_id": str(self.course.course_id),
            "faculty_name": "Dr. Duplicate",
            "semester_name": "Fall2026",
        }
        self.client.post("/faculty/add/", payload)
        self.client.post("/faculty/add/", payload)
        self.assertEqual(Faculty.objects.filter(faculty_name="Dr. Duplicate").count(), 1)

        fac = Faculty.objects.get(faculty_name="Dr. Duplicate")
        del_fac = self.client.get(f"/faculty/delete/{fac.id}/")
        self.assertEqual(del_fac.status_code, 302)
        self.assertEqual(Faculty.objects.filter(id=fac.id).count(), 0)

        del_std = self.client.get(f"/accounts/delete_student/{self.student_ext.id}/")
        self.assertEqual(del_std.status_code, 302)
        self.assertFalse(ExtendedUser.objects.filter(id=self.student_ext.id).exists())

    def test_student_photo_and_live_recognize_api(self):
        biden_file = Path(settings.MEDIA_ROOT) / "biden.jpg"
        if not biden_file.is_file():
            self.skipTest("Sample media/biden.jpg not present")

        self.student_ext.image = "biden.jpg"
        self.student_ext.save()

        # Thumbnail endpoint serves valid JPEG
        photo_resp = self.client.get(f"/accounts/student_photo/{self.student_ext.id}/")
        self.assertEqual(photo_resp.status_code, 200)
        self.assertEqual(photo_resp["Content-Type"], "image/jpeg")
        self.assertGreater(len(photo_resp.content), 500)

        # /detect/?course_id=... renders browser webcam UI
        detect_resp = self.client.get("/detect/", {"course_id": str(self.course.course_id)})
        self.assertEqual(detect_resp.status_code, 200)
        self.assertContains(detect_resp, "webcam-video")

        # Send resized JPEG frame to /api/recognize/ with 2-frame consensus
        img = cv2.imread(str(biden_file))
        small = cv2.resize(img, (480, 600))
        ok, buf = cv2.imencode(".jpg", small)
        self.assertTrue(ok)
        data_url = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")

        with override_settings(FACE_CONSENSUS_FRAMES=2, FACE_ENROLL_JITTERS=1):
            for i in range(2):
                api_resp = self.client.post(
                    "/api/recognize/",
                    data=json.dumps(
                        {
                            "course_id": str(self.course.course_id),
                            "session_id": "test_api_session",
                            "image": data_url,
                        }
                    ),
                    content_type="application/json",
                )
                self.assertEqual(api_resp.status_code, 200)
                body = api_resp.json()
                self.assertTrue(any(m["is_known"] and m["student_id"] == self.student_ext.id for m in body["matches"]))
                if i == 0:
                    self.assertEqual(body["newly_marked"], [])
                else:
                    self.assertEqual(len(body["newly_marked"]), 1)

        self.assertTrue(isAttendanceGiven(self.student_ext.id, self.course.course_id))
