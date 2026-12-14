"""Reproducible Open-Set Face Recognition Benchmark on LFW.

Compares the original 2020/2022 pipeline (baseline) against incremental
upgrades implemented in Home/face_engine.py on a fixed, leak-free split of
Labeled Faces in the Wild (LFW):

  - Known (Enrolled) identities: 50 people with >= 6 images each
      * 3 images for enrollment (1 image for single-shot configs, 3 for centroid)
      * 1 image for validation (threshold calibration ONLY)
      * up to 4 images for held-out test evaluation
  - Unknown (Impostor) identities: disjoint from enrolled people
      * 50 validation probes (25 identities) for threshold calibration
      * 200 held-out test probes (100 identities) for final evaluation

All probes are placed onto a 640x480 frame canvas (preserving exact native
250x250 face pixels without synthetic upscaling) to mirror the real webcam
pipeline in Home/views.py.

Usage:
    python evaluation/benchmark.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import warnings
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence

warnings.filterwarnings("ignore", category=UserWarning)

# Ensure project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure matplotlib uses a writable cache dir and non-interactive backend
os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / "evaluation" / ".mplconfig"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cv2
import numpy as np
from sklearn.datasets import fetch_lfw_people
from sklearn.metrics import auc, roc_curve

from Home.face_engine import (
    FaceRecognitionEngine,
    StudentGalleryItem,
    encode_rgb_image,
)

DATA_DIR = PROJECT_ROOT / "evaluation" / "data"
RESULTS_DIR = PROJECT_ROOT / "evaluation" / "results"
RANDOM_SEED = 42

NUM_KNOWN_IDENTITIES = 50
ENROLL_IMAGES_PER_KNOWN = 3
VAL_IMAGES_PER_KNOWN = 1
MAX_TEST_IMAGES_PER_KNOWN = 4

NUM_VAL_UNKNOWN_IDENTITIES = 25
NUM_TEST_UNKNOWN_IDENTITIES = 100
IMAGES_PER_UNKNOWN = 2


@dataclass
class ProbeSample:
    image_rgb: np.ndarray
    true_id: int | None  # None for unknown impostors
    identity_name: str


@dataclass
class EvalMetrics:
    config_name: str
    threshold: float | None
    enforce_threshold: bool
    detect_scale: float
    encode_full_res: bool
    enroll_images_per_student: int
    total_known_probes: int
    total_unknown_probes: int
    known_detection_rate: float
    unknown_detection_rate: float
    closed_set_accuracy: float  # correct ID / total known probes
    tar_on_detected_knowns: float  # correct ID / detected known probes
    frr_known: float  # (missed + rejected as unknown) / total known probes
    known_misid_rate: float  # wrong known ID / total known probes
    far_all_unknowns: float  # accepted / total unknown probes
    far_detected_unknowns: float  # accepted / detected unknown probes
    open_set_accuracy: float  # (correct known + rejected unknown) / total probes
    open_set_f1: float  # F1 on positive="correctly accepted known" vs negative="unknown"
    roc_auc: float
    tar_at_far_1pct: float
    mean_latency_ms: float
    fps: float


def embed_on_webcam_canvas(img_rgb: np.ndarray, width: int = 640, height: int = 480) -> np.ndarray:
    """Place a 250x250 LFW image onto a neutral 640x480 canvas without rescaling pixels."""
    canvas = np.full((height, width, 3), 128, dtype=np.uint8)
    h, w = img_rgb.shape[:2]
    y0 = (height - h) // 2
    x0 = (width - w) // 2
    canvas[y0 : y0 + h, x0 : x0 + w] = img_rgb
    return canvas


def load_lfw_splits():
    """Fetch LFW full-size color images and create deterministic train/val/test splits."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[1/6] Loading LFW dataset (cache: {DATA_DIR})...")
    dataset = fetch_lfw_people(
        data_home=str(DATA_DIR),
        min_faces_per_person=IMAGES_PER_UNKNOWN,
        color=True,
        resize=1.0,
        slice_=None,
    )

    images = dataset.images
    if images.dtype != np.uint8:
        max_val = float(images.max())
        if max_val <= 1.0:
            images = np.clip(images * 255.0, 0, 255).astype(np.uint8)
        else:
            images = np.clip(images, 0, 255).astype(np.uint8)

    targets = dataset.target
    target_names = dataset.target_names

    by_person: dict[int, list[int]] = {}
    for idx, person_id in enumerate(targets):
        by_person.setdefault(int(person_id), []).append(idx)

    rng = np.random.default_rng(RANDOM_SEED)

    min_known_imgs = ENROLL_IMAGES_PER_KNOWN + VAL_IMAGES_PER_KNOWN + 2
    eligible_known = sorted([pid for pid, idxs in by_person.items() if len(idxs) >= min_known_imgs])
    if len(eligible_known) < NUM_KNOWN_IDENTITIES:
        raise RuntimeError(
            f"Need {NUM_KNOWN_IDENTITIES} identities with >={min_known_imgs} images, found {len(eligible_known)}"
        )

    chosen_known = [int(x) for x in rng.choice(eligible_known, size=NUM_KNOWN_IDENTITIES, replace=False)]
    chosen_known_set = set(chosen_known)

    remaining_unknown = sorted([pid for pid in by_person.keys() if pid not in chosen_known_set])
    total_unknown_ids_needed = NUM_VAL_UNKNOWN_IDENTITIES + NUM_TEST_UNKNOWN_IDENTITIES
    chosen_unknown = [
        int(x) for x in rng.choice(remaining_unknown, size=total_unknown_ids_needed, replace=False)
    ]
    val_unknown_ids = chosen_unknown[:NUM_VAL_UNKNOWN_IDENTITIES]
    test_unknown_ids = chosen_unknown[NUM_VAL_UNKNOWN_IDENTITIES:]

    enroll_by_student: dict[int, tuple[str, list[np.ndarray]]] = {}
    val_probes: list[ProbeSample] = []
    test_probes: list[ProbeSample] = []

    for pid in chosen_known:
        name = str(target_names[pid])
        idxs = list(by_person[pid])
        rng.shuffle(idxs)

        enroll_idxs = idxs[:ENROLL_IMAGES_PER_KNOWN]
        val_idxs = idxs[ENROLL_IMAGES_PER_KNOWN : ENROLL_IMAGES_PER_KNOWN + VAL_IMAGES_PER_KNOWN]
        test_idxs = idxs[
            ENROLL_IMAGES_PER_KNOWN + VAL_IMAGES_PER_KNOWN : ENROLL_IMAGES_PER_KNOWN
            + VAL_IMAGES_PER_KNOWN
            + MAX_TEST_IMAGES_PER_KNOWN
        ]

        enroll_by_student[pid] = (name, [images[i] for i in enroll_idxs])
        for i in val_idxs:
            val_probes.append(ProbeSample(embed_on_webcam_canvas(images[i]), pid, name))
        for i in test_idxs:
            test_probes.append(ProbeSample(embed_on_webcam_canvas(images[i]), pid, name))

    for pid in val_unknown_ids:
        name = str(target_names[pid])
        idxs = list(by_person[pid])
        rng.shuffle(idxs)
        for i in idxs[:IMAGES_PER_UNKNOWN]:
            val_probes.append(ProbeSample(embed_on_webcam_canvas(images[i]), None, name))

    for pid in test_unknown_ids:
        name = str(target_names[pid])
        idxs = list(by_person[pid])
        rng.shuffle(idxs)
        for i in idxs[:IMAGES_PER_UNKNOWN]:
            test_probes.append(ProbeSample(embed_on_webcam_canvas(images[i]), None, name))

    print(
        f"    Enrolled students: {len(enroll_by_student)} | "
        f"Val probes: {len(val_probes)} | Test probes: {len(test_probes)} "
        f"({sum(p.true_id is not None for p in test_probes)} known, "
        f"{sum(p.true_id is None for p in test_probes)} unknown)"
    )
    return enroll_by_student, val_probes, test_probes


def build_gallery_embeddings(
    enroll_by_student: dict[int, tuple[str, list[np.ndarray]]],
    num_images: int,
    num_jitters: int,
) -> tuple[list[int], list[str], np.ndarray]:
    ids: list[int] = []
    names: list[str] = []
    encodings: list[np.ndarray] = []

    for pid, (name, imgs) in enroll_by_student.items():
        vecs = []
        for img in imgs[:num_images]:
            enc = encode_rgb_image(img, num_jitters=num_jitters, upsample=1)
            if enc is not None:
                vecs.append(enc)
        if not vecs:
            # Fallback to remaining enrollment photos if the first photo missed detection
            for img in imgs[num_images:]:
                enc = encode_rgb_image(img, num_jitters=num_jitters, upsample=1)
                if enc is not None:
                    vecs.append(enc)
                    break
        if vecs:
            ids.append(pid)
            names.append(name)
            encodings.append(np.mean(vecs, axis=0))

    return ids, names, np.vstack(encodings)


def collect_probe_predictions(
    engine: FaceRecognitionEngine,
    probes: Sequence[ProbeSample],
) -> tuple[list[tuple[int | None, int | None, float | None]], list[float]]:
    """Run engine on each probe and return (true_id, best_id, best_dist) + latencies."""
    # Temporarily disable threshold enforcement to inspect raw nearest-neighbor distance
    orig_enforce = engine.enforce_threshold
    engine.enforce_threshold = False

    records: list[tuple[int | None, int | None, float | None]] = []
    latencies_ms: list[float] = []

    try:
        for probe in probes:
            t0 = time.perf_counter()
            matches = engine.recognize_rgb(probe.image_rgb)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt_ms)

            if not matches:
                records.append((probe.true_id, None, None))
            else:
                # Pick closest match if multiple boxes were returned
                best = min(matches, key=lambda m: m.distance)
                records.append((probe.true_id, best.student_id, best.distance))
    finally:
        engine.enforce_threshold = orig_enforce

    return records, latencies_ms


def calibrate_threshold(
    val_records: Sequence[tuple[int | None, int | None, float | None]],
    max_far: float = 0.02,
) -> float:
    """Sweep thresholds on validation set to maximize open-set F1 subject to FAR <= max_far."""
    best_thresh = 0.50
    best_score = -1.0

    for thresh in np.linspace(0.35, 0.70, 71):
        tp = 0
        fp = 0
        fn = 0
        unknown_total = 0
        unknown_accepted = 0

        for true_id, best_id, dist in val_records:
            if true_id is None:
                unknown_total += 1
                if dist is not None and dist <= thresh:
                    unknown_accepted += 1
                    fp += 1
            else:
                if dist is not None and dist <= thresh:
                    if best_id == true_id:
                        tp += 1
                    else:
                        fp += 1
                        fn += 1
                else:
                    fn += 1

        far = unknown_accepted / max(1, unknown_total)
        precision = tp / max(1, tp + fp)
        recall = tp / max(1, tp + fn)
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

        if far <= max_far and f1 > best_score:
            best_score = f1
            best_thresh = float(round(thresh, 3))

    return best_thresh


def compute_metrics(
    config_name: str,
    test_records: Sequence[tuple[int | None, int | None, float | None]],
    latencies_ms: Sequence[float],
    threshold: float | None,
    enforce_threshold: bool,
    detect_scale: float,
    encode_full_res: bool,
    enroll_images_per_student: int,
) -> tuple[EvalMetrics, dict]:
    total_known = sum(1 for t, _, _ in test_records if t is not None)
    total_unknown = sum(1 for t, _, _ in test_records if t is None)

    known_detected = 0
    unknown_detected = 0
    correct_known = 0
    wrong_known = 0
    rejected_or_missed_known = 0
    accepted_unknown = 0
    rejected_unknown = 0

    # For ROC curve & distance histograms (on detected faces)
    roc_labels: list[int] = []  # 1 = genuine match (known & matched right ID), 0 = impostor
    roc_scores: list[float] = []  # higher = more similar (-distance)
    genuine_dists: list[float] = []
    impostor_dists: list[float] = []

    for true_id, best_id, dist in test_records:
        if true_id is not None:
            if dist is not None:
                known_detected += 1
                if best_id == true_id:
                    genuine_dists.append(dist)
                    roc_labels.append(1)
                    roc_scores.append(-dist)
                else:
                    impostor_dists.append(dist)
                    roc_labels.append(0)
                    roc_scores.append(-dist)

                accepted = (not enforce_threshold) or (threshold is not None and dist <= threshold)
                if accepted:
                    if best_id == true_id:
                        correct_known += 1
                    else:
                        wrong_known += 1
                else:
                    rejected_or_missed_known += 1
            else:
                rejected_or_missed_known += 1
        else:
            if dist is not None:
                unknown_detected += 1
                impostor_dists.append(dist)
                roc_labels.append(0)
                roc_scores.append(-dist)

                accepted = (not enforce_threshold) or (threshold is not None and dist <= threshold)
                if accepted:
                    accepted_unknown += 1
                else:
                    rejected_unknown += 1
            else:
                rejected_unknown += 1

    # End-to-end F1: TP = correct known ID, FP = wrong known ID + accepted unknown, FN = missed/rejected/wrong known
    tp = correct_known
    fp = wrong_known + accepted_unknown
    fn = rejected_or_missed_known + wrong_known
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # ROC-AUC and TAR @ FAR <= 1% (across detected faces)
    if len(set(roc_labels)) == 2:
        fpr_arr, tpr_arr, _ = roc_curve(roc_labels, roc_scores)
        roc_auc_val = float(auc(fpr_arr, tpr_arr))
        valid_idxs = np.where(fpr_arr <= 0.01)[0]
        tar_at_1pct = float(tpr_arr[valid_idxs[-1]]) if len(valid_idxs) > 0 else 0.0
    else:
        fpr_arr, tpr_arr = np.array([0.0, 1.0]), np.array([0.0, 1.0])
        roc_auc_val = 0.0
        tar_at_1pct = 0.0

    mean_ms = float(np.mean(latencies_ms)) if latencies_ms else 0.0
    fps = 1000.0 / mean_ms if mean_ms > 0 else 0.0

    metrics = EvalMetrics(
        config_name=config_name,
        threshold=threshold if enforce_threshold else None,
        enforce_threshold=enforce_threshold,
        detect_scale=detect_scale,
        encode_full_res=encode_full_res,
        enroll_images_per_student=enroll_images_per_student,
        total_known_probes=total_known,
        total_unknown_probes=total_unknown,
        known_detection_rate=round(known_detected / max(1, total_known), 4),
        unknown_detection_rate=round(unknown_detected / max(1, total_unknown), 4),
        closed_set_accuracy=round(correct_known / max(1, total_known), 4),
        tar_on_detected_knowns=round(correct_known / max(1, known_detected), 4),
        frr_known=round(rejected_or_missed_known / max(1, total_known), 4),
        known_misid_rate=round(wrong_known / max(1, total_known), 4),
        far_all_unknowns=round(accepted_unknown / max(1, total_unknown), 4),
        far_detected_unknowns=round(accepted_unknown / max(1, unknown_detected), 4),
        open_set_accuracy=round((correct_known + rejected_unknown) / max(1, total_known + total_unknown), 4),
        open_set_f1=round(f1, 4),
        roc_auc=round(roc_auc_val, 4),
        tar_at_far_1pct=round(tar_at_1pct, 4),
        mean_latency_ms=round(mean_ms, 2),
        fps=round(fps, 2),
    )
    plot_data = {
        "fpr": fpr_arr,
        "tpr": tpr_arr,
        "auc": roc_auc_val,
        "genuine_dists": genuine_dists,
        "impostor_dists": impostor_dists,
    }
    return metrics, plot_data


def benchmark_startup_caching(
    enroll_by_student: dict[int, tuple[str, list[np.ndarray]]],
) -> dict:
    """Measure cold startup (encoding 50 students from disk) vs warm cache load."""
    print("[5/6] Benchmarking startup gallery load (cold disk encoding vs embedding cache)...")
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        students_single: list[StudentGalleryItem] = []
        students_multi: list[StudentGalleryItem] = []

        for pid, (name, imgs) in enroll_by_student.items():
            paths = []
            for j, img in enumerate(imgs[:ENROLL_IMAGES_PER_KNOWN]):
                img_path = tmp_path / f"student_{pid}_{j}.jpg"
                cv2.imwrite(str(img_path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
                paths.append(str(img_path))
            students_single.append(StudentGalleryItem(id=pid, name=name, image_paths=(paths[0],)))
            students_multi.append(StudentGalleryItem(id=pid, name=name, image_paths=tuple(paths)))

        cache_file = tmp_path / ".embedding_cache.npz"

        # Original baseline: single image, jitters=1, no cache (every camera launch)
        eng_base = FaceRecognitionEngine(enroll_jitters=1, cache_path=None)
        t0 = time.perf_counter()
        n_base = eng_base.build_gallery(students_single, use_cache=False)
        baseline_cold_ms = (time.perf_counter() - t0) * 1000.0

        # Upgraded cold build (3 images/student, jitters=5, saves cache)
        eng_up = FaceRecognitionEngine(enroll_jitters=5, cache_path=cache_file)
        t0 = time.perf_counter()
        n_up = eng_up.build_gallery(students_multi, use_cache=True)
        upgraded_cold_ms = (time.perf_counter() - t0) * 1000.0

        # Upgraded warm startup (repeat 20x for stable timing)
        warm_times = []
        for _ in range(20):
            eng_warm = FaceRecognitionEngine(enroll_jitters=5, cache_path=cache_file)
            t0 = time.perf_counter()
            eng_warm.build_gallery(students_multi, use_cache=True)
            warm_times.append((time.perf_counter() - t0) * 1000.0)
        upgraded_warm_ms = float(np.mean(warm_times))

    return {
        "num_students_enrolled_baseline": n_base,
        "num_students_enrolled_upgraded": n_up,
        "baseline_startup_ms": round(baseline_cold_ms, 2),
        "upgraded_cold_enroll_ms": round(upgraded_cold_ms, 2),
        "upgraded_cached_startup_ms": round(upgraded_warm_ms, 2),
        "startup_speedup_vs_baseline": round(baseline_cold_ms / max(0.001, upgraded_warm_ms), 1),
    }


def save_plots(
    all_metrics: Sequence[EvalMetrics],
    plot_payloads: dict[str, dict],
    calibrated_thresh: float,
) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    plt.style.use("seaborn-v0_8-whitegrid")

    # 1. Distance distribution + ROC curves
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8), dpi=160)

    up_key = all_metrics[-1].config_name
    up_data = plot_payloads[up_key]
    ax0 = axes[0]
    ax0.hist(
        up_data["genuine_dists"],
        bins=25,
        alpha=0.65,
        label=f"Genuine Known (n={len(up_data['genuine_dists'])})",
        color="#2a9d8f",
        density=True,
    )
    ax0.hist(
        up_data["impostor_dists"],
        bins=25,
        alpha=0.60,
        label=f"Impostor / Unknown (n={len(up_data['impostor_dists'])})",
        color="#e76f51",
        density=True,
    )
    ax0.axvline(
        calibrated_thresh,
        color="#1d3557",
        linestyle="--",
        linewidth=2.0,
        label=f"Calibrated Threshold τ = {calibrated_thresh:.2f}",
    )
    ax0.set_title("Euclidean Distance Distribution (Upgraded Pipeline)")
    ax0.set_xlabel("Minimum Gallery Euclidean Distance")
    ax0.set_ylabel("Density")
    ax0.legend(frameon=True, fontsize=9)

    ax1 = axes[1]
    colors = ["#e63946", "#f4a261", "#457b9d", "#2a9d8f"]
    for m, c in zip(all_metrics, colors):
        pd = plot_payloads[m.config_name]
        ax1.plot(
            pd["fpr"],
            pd["tpr"],
            label=f"{m.config_name} (AUC={pd['auc']:.3f})",
            color=c,
            linewidth=2.0,
        )
    ax1.plot([0, 1], [0, 1], linestyle=":", color="gray", linewidth=1.2)
    ax1.set_title("Open-Set ROC Curves on LFW (640x480 Canvas)")
    ax1.set_xlabel("False Acceptance Rate (FAR)")
    ax1.set_ylabel("True Acceptance Rate (TAR)")
    ax1.set_xlim(-0.02, 1.02)
    ax1.set_ylim(0.0, 1.02)
    ax1.legend(loc="lower right", frameon=True, fontsize=8.5)

    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "roc_and_distributions.png")
    plt.close(fig)

    # 2. Ablation bar chart
    fig, ax = plt.subplots(figsize=(10.5, 5.0), dpi=160)
    labels = [m.config_name for m in all_metrics]
    x = np.arange(len(labels))
    w = 0.25

    open_acc = [m.open_set_accuracy * 100 for m in all_metrics]
    tar_known = [m.closed_set_accuracy * 100 for m in all_metrics]
    far_det = [m.far_detected_unknowns * 100 for m in all_metrics]

    b1 = ax.bar(x - w, open_acc, w, label="Open-Set Accuracy (%)", color="#264653")
    b2 = ax.bar(x, tar_known, w, label="Known ID Accuracy (%)", color="#2a9d8f")
    b3 = ax.bar(x + w, far_det, w, label="FAR on Detected Unknowns (%) ↓", color="#e76f51")

    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{h:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    ax.set_ylabel("Percentage (%)")
    ax.set_title(
        "Baseline vs. Upgraded Pipeline Ablation Study (LFW Open-Set Benchmark)",
        pad=28,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 112)
    ax.legend(
        frameon=True,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        fontsize=9,
    )
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "ablation_summary.png")
    plt.close(fig)


def main() -> None:
    enroll_by_student, val_probes, test_probes = load_lfw_splits()

    print("[2/6] Building single-image (baseline) and 3-image centroid (upgraded) galleries...")
    ids_1, names_1, enc_1 = build_gallery_embeddings(enroll_by_student, num_images=1, num_jitters=1)
    ids_3, names_3, enc_3 = build_gallery_embeddings(enroll_by_student, num_images=3, num_jitters=5)
    print(f"    Single-image gallery: {len(ids_1)} students | 3-image centroid gallery: {len(ids_3)} students")

    configs = [
        (
            "1. Baseline (2020)",
            dict(detect_scale=0.25, encode_full_res=False, enforce_threshold=False),
            (ids_1, names_1, enc_1, 1),
        ),
        (
            "2. + Threshold Fix",
            dict(detect_scale=0.25, encode_full_res=False, enforce_threshold=True),
            (ids_1, names_1, enc_1, 1),
        ),
        (
            "3. + Full-Res (0.5x->1x)",
            dict(detect_scale=0.50, encode_full_res=True, enforce_threshold=True),
            (ids_1, names_1, enc_1, 1),
        ),
        (
            "4. Full Upgraded (3-Img)",
            dict(detect_scale=0.50, encode_full_res=True, enforce_threshold=True),
            (ids_3, names_3, enc_3, 3),
        ),
    ]

    all_metrics: list[EvalMetrics] = []
    plot_payloads: dict[str, dict] = {}
    cached_probe_runs: dict[tuple, tuple] = {}

    print("[3/6] Calibrating thresholds on validation set and evaluating on held-out test set...")
    final_threshold = 0.50
    for name, cfg, (g_ids, g_names, g_enc, n_imgs) in configs:
        run_key = (cfg["detect_scale"], cfg["encode_full_res"], n_imgs)
        if run_key not in cached_probe_runs:
            engine = FaceRecognitionEngine(
                detect_scale=cfg["detect_scale"],
                encode_full_res=cfg["encode_full_res"],
                enforce_threshold=cfg["enforce_threshold"],
            )
            engine.load_gallery_from_embeddings(g_ids, g_names, g_enc)
            val_recs, _ = collect_probe_predictions(engine, val_probes)
            test_recs, test_lats = collect_probe_predictions(engine, test_probes)
            cached_probe_runs[run_key] = (val_recs, test_recs, test_lats)
        else:
            val_recs, test_recs, test_lats = cached_probe_runs[run_key]

        thresh = calibrate_threshold(val_recs, max_far=0.02) if cfg["enforce_threshold"] else None
        if name.startswith("4.") and thresh is not None:
            final_threshold = thresh

        metrics, pdata = compute_metrics(
            config_name=name,
            test_records=test_recs,
            latencies_ms=test_lats,
            threshold=thresh,
            enforce_threshold=cfg["enforce_threshold"],
            detect_scale=cfg["detect_scale"],
            encode_full_res=cfg["encode_full_res"],
            enroll_images_per_student=n_imgs,
        )
        all_metrics.append(metrics)
        plot_payloads[name] = pdata
        print(
            f"    {name:26s} | τ={str(metrics.threshold):>5s} | "
            f"Det(K)={metrics.known_detection_rate*100:5.1f}% | "
            f"KnownID={metrics.closed_set_accuracy*100:5.1f}% | "
            f"FAR(det)={metrics.far_detected_unknowns*100:5.1f}% | "
            f"OpenAcc={metrics.open_set_accuracy*100:5.1f}% | "
            f"F1={metrics.open_set_f1*100:5.1f}% | "
            f"AUC={metrics.roc_auc:.3f} | "
            f"{metrics.mean_latency_ms:.1f}ms ({metrics.fps:.1f} FPS)"
        )

    startup_stats = benchmark_startup_caching(enroll_by_student)
    print(
        f"    Baseline startup (50 students): {startup_stats['baseline_startup_ms']:.1f} ms -> "
        f"Cached startup: {startup_stats['upgraded_cached_startup_ms']:.2f} ms "
        f"({startup_stats['startup_speedup_vs_baseline']}x faster)"
    )

    print("[6/6] Saving JSON metrics and plots to evaluation/results/...")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    save_plots(all_metrics, plot_payloads, final_threshold)

    output = {
        "dataset": "LFW (Labeled Faces in the Wild, color, native 250x250 embedded on 640x480 canvas)",
        "seed": RANDOM_SEED,
        "split": {
            "enrolled_students": len(enroll_by_student),
            "enroll_images_per_student_upgraded": ENROLL_IMAGES_PER_KNOWN,
            "val_probes_total": len(val_probes),
            "test_known_probes": all_metrics[0].total_known_probes,
            "test_unknown_probes": all_metrics[0].total_unknown_probes,
            "test_unknown_identities": NUM_TEST_UNKNOWN_IDENTITIES,
        },
        "recommended_calibrated_threshold": final_threshold,
        "ablation_results": [asdict(m) for m in all_metrics],
        "startup_caching_benchmark": startup_stats,
    }
    with open(RESULTS_DIR / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"\nDone! Results saved to {RESULTS_DIR / 'metrics.json'}")


if __name__ == "__main__":
    main()
