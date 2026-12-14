"""Face recognition engine with calibrated open-set thresholding,
full-resolution crop encoding, multi-image centroid averaging,
disk embedding caching, and multi-frame temporal consensus.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional, Sequence

import cv2
import face_recognition
import numpy as np
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

# Calibrated defaults (updated from LFW open-set validation sweep in evaluation/benchmark.py)
DEFAULT_MATCH_THRESHOLD = 0.51
DEFAULT_DETECT_SCALE = 0.5
DEFAULT_ENROLL_JITTERS = 5
DEFAULT_CONSENSUS_FRAMES = 5
DEFAULT_UPSAMPLE = 1


@dataclass(frozen=True)
class StudentGalleryItem:
    """Represents an enrolled student and their reference image path(s)."""

    id: int
    name: str
    image_paths: tuple[str, ...]
    student_code: str = ""


@dataclass(frozen=True)
class FaceMatch:
    """Recognition result for a single detected face in a video frame."""

    student_id: Optional[int]
    name: str
    distance: float
    is_known: bool
    box: tuple[int, int, int, int]  # (top, right, bottom, left) in full-res coords


def resolve_media_path(
    image_value: object,
    base_dir: Path | str,
    media_root: Path | str,
) -> Optional[str]:
    """Safely resolve a Django ImageField or stored path string to an existing file.

    Handles both standard ImageField relative names (e.g. ``biden.jpg``) and legacy
    FileSystemStorage URL strings saved in the DB (e.g. ``/media/biden.jpg``).
    """
    if not image_value:
        return None

    base_path = Path(base_dir)
    media_path = Path(media_root)
    candidates: list[Path] = []

    # 1. Try Django FieldFile.path directly if available (may raise SuspiciousFileOperation
    #    on legacy rows where '/media/foo.jpg' with a leading slash was stored in ImageField)
    try:
        field_path = getattr(image_value, "path", None)
        if field_path:
            candidates.append(Path(field_path))
    except Exception:
        pass

    raw_name = str(getattr(image_value, "name", image_value)).strip()
    if raw_name:
        cleaned = raw_name.lstrip("/")
        if cleaned.startswith("media/"):
            cleaned = cleaned[len("media/") :]
        candidates.extend(
            [
                Path(raw_name),
                media_path / cleaned,
                base_path / raw_name.lstrip("/"),
                media_path / Path(raw_name).name,
            ]
        )

    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    logger.warning("Could not resolve image file for value=%r", raw_name)
    return None


def encode_rgb_image(
    image_rgb: np.ndarray,
    num_jitters: int = 1,
    upsample: int = DEFAULT_UPSAMPLE,
    model: str = "hog",
) -> Optional[np.ndarray]:
    """Return the 128-d encoding for the largest detected face, or None if no face found."""
    locations = face_recognition.face_locations(
        image_rgb,
        number_of_times_to_upsample=upsample,
        model=model,
    )
    if not locations:
        return None

    # Pick the largest bounding box if multiple faces appear in an enrollment image
    largest_loc = max(
        locations,
        key=lambda loc: max(0, loc[2] - loc[0]) * max(0, loc[1] - loc[3]),
    )
    encodings = face_recognition.face_encodings(
        image_rgb,
        known_face_locations=[largest_loc],
        num_jitters=num_jitters,
    )
    if not encodings:
        return None
    return np.asarray(encodings[0], dtype=np.float64)


def load_image_rgb(img_path: str, max_dim: int = 1280) -> Optional[np.ndarray]:
    """Load an image as an RGB uint8 numpy array, supporting JPEG/PNG and macOS HEIC/HEIF.

    Images larger than ``max_dim`` on their longest side are proportionally resized so
    enrollment stays fast and avoids HOG scale misses on very high-megapixel phone photos.
    """
    if not img_path or not os.path.isfile(img_path):
        return None

    rgb: Optional[np.ndarray] = None

    bgr = cv2.imread(img_path)
    if bgr is not None:
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    else:
        # Fallback 1: Pillow (and pillow-heif if installed)
        try:
            try:
                import pillow_heif  # type: ignore

                pillow_heif.register_heif_opener()
            except ImportError:
                pass
            with Image.open(img_path) as pil_img:
                pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
                rgb = np.asarray(pil_img, dtype=np.uint8)
        except Exception:
            rgb = None

        # Fallback 2: macOS built-in `sips` converter for HEIC/HEIF phone photos
        if rgb is None and shutil.which("sips"):
            tmp_jpg = None
            try:
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    tmp_jpg = tmp.name
                proc = subprocess.run(
                    ["sips", "-s", "format", "jpeg", img_path, "--out", tmp_jpg],
                    capture_output=True,
                    check=False,
                )
                if proc.returncode == 0 and os.path.isfile(tmp_jpg):
                    bgr_tmp = cv2.imread(tmp_jpg)
                    if bgr_tmp is not None:
                        rgb = cv2.cvtColor(bgr_tmp, cv2.COLOR_BGR2RGB)
            except Exception as exc:  # pragma: no cover
                logger.warning("sips conversion failed for %s: %s", img_path, exc)
            finally:
                if tmp_jpg and os.path.exists(tmp_jpg):
                    try:
                        os.remove(tmp_jpg)
                    except OSError:
                        pass

    if rgb is None:
        return None

    if max_dim and max(rgb.shape[:2]) > max_dim:
        scale = max_dim / float(max(rgb.shape[:2]))
        rgb = cv2.resize(
            rgb,
            (int(round(rgb.shape[1] * scale)), int(round(rgb.shape[0] * scale))),
            interpolation=cv2.INTER_AREA,
        )
    return rgb


def compute_student_embedding(
    image_paths: Sequence[str],
    num_jitters: int = DEFAULT_ENROLL_JITTERS,
    upsample: int = DEFAULT_UPSAMPLE,
) -> Optional[np.ndarray]:
    """Compute a mean (centroid) 128-d embedding across one or more enrollment images."""
    valid_encodings: list[np.ndarray] = []
    for img_path in image_paths:
        if not img_path or not os.path.isfile(img_path):
            logger.warning("Skipping missing enrollment image: %s", img_path)
            continue
        rgb = load_image_rgb(img_path)
        if rgb is None:
            logger.warning("Skipping unreadable enrollment image: %s", img_path)
            continue
        enc = encode_rgb_image(rgb, num_jitters=num_jitters, upsample=upsample)
        if enc is None:
            logger.warning("No face detected in enrollment image: %s", img_path)
            continue
        valid_encodings.append(enc)

    if not valid_encodings:
        return None
    return np.mean(valid_encodings, axis=0)


class EmbeddingCache:
    """Persists precomputed student embeddings and invalidates automatically on file changes."""

    def __init__(self, cache_path: Path | str):
        self.cache_path = Path(cache_path)

    @staticmethod
    def _fingerprint(students: Sequence[StudentGalleryItem], num_jitters: int) -> str:
        payload = []
        for s in sorted(students, key=lambda item: item.id):
            files_meta = []
            for p in sorted(s.image_paths):
                if os.path.isfile(p):
                    st = os.stat(p)
                    files_meta.append([p, st.st_size, int(st.st_mtime_ns)])
                else:
                    files_meta.append([p, -1, -1])
            payload.append(
                {
                    "id": s.id,
                    "name": s.name,
                    "files": files_meta,
                    "num_jitters": num_jitters,
                }
            )
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8"))
        return digest.hexdigest()

    def load(
        self,
        students: Sequence[StudentGalleryItem],
        num_jitters: int,
    ) -> Optional[tuple[list[int], list[str], np.ndarray]]:
        if not self.cache_path.is_file():
            return None
        try:
            data = np.load(self.cache_path, allow_pickle=False)
            stored_fp = str(data["fingerprint"].item())
            if stored_fp != self._fingerprint(students, num_jitters):
                return None
            ids = [int(x) for x in data["ids"].tolist()]
            names = [str(x) for x in data["names"].tolist()]
            encodings = np.asarray(data["encodings"], dtype=np.float64)
            return ids, names, encodings
        except Exception as exc:  # pragma: no cover - defensive corrupt-cache guard
            logger.warning("Ignoring invalid embedding cache %s: %s", self.cache_path, exc)
            return None

    def save(
        self,
        students: Sequence[StudentGalleryItem],
        num_jitters: int,
        ids: Sequence[int],
        names: Sequence[str],
        encodings: np.ndarray,
    ) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        fp = self._fingerprint(students, num_jitters)
        np.savez(
            self.cache_path,
            fingerprint=np.array(fp),
            ids=np.asarray(ids, dtype=np.int64),
            names=np.asarray(names, dtype=str),
            encodings=np.asarray(encodings, dtype=np.float64),
        )


@dataclass
class AttendanceConsensusTracker:
    """Requires N consecutive consistent frames before confirming a student's identity.

    Prevents transient single-frame motion blur or lighting glitches from triggering
    irreversible database attendance writes.
    """

    required_frames: int = DEFAULT_CONSENSUS_FRAMES
    _streaks: dict[int, int] = field(default_factory=dict)

    def update(self, seen_student_ids: Iterable[int]) -> set[int]:
        """Advance tracker by one frame and return IDs that reached consensus."""
        current = set(seen_student_ids)
        # Reset streaks for students not observed in the current frame
        for sid in list(self._streaks.keys()):
            if sid not in current:
                del self._streaks[sid]

        confirmed: set[int] = set()
        for sid in current:
            self._streaks[sid] = self._streaks.get(sid, 0) + 1
            if self._streaks[sid] >= self.required_frames:
                confirmed.add(sid)
        return confirmed

    def reset(self) -> None:
        self._streaks.clear()


class FaceRecognitionEngine:
    """Open-set face recognition engine backed by dlib/face_recognition."""

    def __init__(
        self,
        threshold: float = DEFAULT_MATCH_THRESHOLD,
        detect_scale: float = DEFAULT_DETECT_SCALE,
        encode_full_res: bool = True,
        enforce_threshold: bool = True,
        enroll_jitters: int = DEFAULT_ENROLL_JITTERS,
        upsample: int = DEFAULT_UPSAMPLE,
        cache_path: Optional[Path | str] = None,
    ):
        self.threshold = float(threshold)
        self.detect_scale = float(detect_scale)
        self.encode_full_res = bool(encode_full_res)
        self.enforce_threshold = bool(enforce_threshold)
        self.enroll_jitters = int(enroll_jitters)
        self.upsample = int(upsample)
        self.cache = EmbeddingCache(cache_path) if cache_path else None

        self.known_ids: list[int] = []
        self.known_names: list[str] = []
        self.known_encodings: np.ndarray = np.empty((0, 128), dtype=np.float64)

    @property
    def is_ready(self) -> bool:
        return len(self.known_ids) > 0 and self.known_encodings.shape[0] > 0

    def load_gallery_from_embeddings(
        self,
        ids: Sequence[int],
        names: Sequence[str],
        encodings: Sequence[np.ndarray] | np.ndarray,
    ) -> None:
        """Directly populate gallery from precomputed embeddings (useful for tests/benchmarks)."""
        self.known_ids = [int(i) for i in ids]
        self.known_names = [str(n) for n in names]
        if len(self.known_ids) == 0:
            self.known_encodings = np.empty((0, 128), dtype=np.float64)
        else:
            self.known_encodings = np.asarray(encodings, dtype=np.float64)

    def build_gallery(
        self,
        students: Sequence[StudentGalleryItem],
        use_cache: bool = True,
    ) -> int:
        """Build (or load cached) gallery embeddings for enrolled students.

        Returns the number of successfully enrolled students.
        """
        if use_cache and self.cache is not None:
            cached = self.cache.load(students, self.enroll_jitters)
            if cached is not None:
                ids, names, encodings = cached
                self.load_gallery_from_embeddings(ids, names, encodings)
                return len(self.known_ids)

        ids: list[int] = []
        names: list[str] = []
        encodings: list[np.ndarray] = []

        for student in students:
            emb = compute_student_embedding(
                student.image_paths,
                num_jitters=self.enroll_jitters,
                upsample=self.upsample,
            )
            if emb is None:
                continue
            ids.append(student.id)
            names.append(student.name)
            encodings.append(emb)

        matrix = (
            np.vstack(encodings)
            if encodings
            else np.empty((0, 128), dtype=np.float64)
        )
        self.load_gallery_from_embeddings(ids, names, matrix)

        if use_cache and self.cache is not None:
            self.cache.save(students, self.enroll_jitters, ids, names, matrix)

        return len(self.known_ids)

    def match_embedding(
        self,
        encoding: np.ndarray,
        threshold: Optional[float] = None,
    ) -> tuple[Optional[int], str, float, bool]:
        """Match a single 128-d face encoding against the enrolled gallery."""
        if not self.is_ready:
            return None, "UNKNOWN", float("inf"), False

        thresh = self.threshold if threshold is None else float(threshold)
        distances = face_recognition.face_distance(self.known_encodings, encoding)
        best_idx = int(np.argmin(distances))
        best_dist = float(distances[best_idx])

        is_known = True if not self.enforce_threshold else (best_dist <= thresh)
        if is_known:
            return self.known_ids[best_idx], self.known_names[best_idx], best_dist, True
        return None, "UNKNOWN", best_dist, False

    def recognize_rgb(
        self,
        frame_rgb: np.ndarray,
        threshold: Optional[float] = None,
    ) -> list[FaceMatch]:
        """Detect and recognize faces in an RGB frame."""
        if not self.is_ready or frame_rgb is None or frame_rgb.size == 0:
            return []

        h, w = frame_rgb.shape[:2]
        scale = self.detect_scale

        if 0 < scale < 1.0:
            small_rgb = cv2.resize(frame_rgb, (0, 0), fx=scale, fy=scale)
            small_locs = face_recognition.face_locations(
                small_rgb,
                number_of_times_to_upsample=self.upsample,
            )
            inv = 1.0 / scale
            full_locs = [
                (
                    max(0, int(round(top * inv))),
                    min(w, int(round(right * inv))),
                    min(h, int(round(bottom * inv))),
                    max(0, int(round(left * inv))),
                )
                for (top, right, bottom, left) in small_locs
            ]
        else:
            small_rgb = frame_rgb
            small_locs = face_recognition.face_locations(
                frame_rgb,
                number_of_times_to_upsample=self.upsample,
            )
            full_locs = small_locs

        if not full_locs:
            return []

        if self.encode_full_res:
            encodings = face_recognition.face_encodings(frame_rgb, full_locs)
        else:
            encodings = face_recognition.face_encodings(small_rgb, small_locs)

        results: list[FaceMatch] = []
        for enc, box in zip(encodings, full_locs):
            sid, name, dist, is_known = self.match_embedding(enc, threshold=threshold)
            results.append(
                FaceMatch(
                    student_id=sid,
                    name=name,
                    distance=dist,
                    is_known=is_known,
                    box=box,
                )
            )
        return results

    def recognize_bgr(
        self,
        frame_bgr: np.ndarray,
        threshold: Optional[float] = None,
    ) -> list[FaceMatch]:
        """Detect and recognize faces in an OpenCV BGR frame."""
        if frame_bgr is None or frame_bgr.size == 0:
            return []
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        return self.recognize_rgb(frame_rgb, threshold=threshold)
