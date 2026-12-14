# Face Recognition Based Attendance Management System

A real-time Django web application for automated classroom attendance using `dlib` / `face_recognition` (128-d ResNet face embeddings + HOG detection), course and faculty management, filterable daily attendance reports, and client-side PDF export.

Originally built as an undergraduate capstone project, the recognition pipeline was subsequently audited and benchmarked under an open-set evaluation protocol on **Labeled Faces in the Wild (LFW)** to identify and resolve real-world accuracy, security, and latency bottlenecks.

---

## Key Features

- **Open-Set Face Recognition Engine (`Home/face_engine.py`)**
  - Calibrated Euclidean distance thresholding ($\tau = 0.51$) to reject unregistered faces as `UNKNOWN` instead of forcing nearest-neighbor matches.
  - Two-stage detection & encoding: fast HOG detection on a `0.5x` frame followed by 128-d embedding extraction on the full-resolution face crop.
  - Multi-image enrollment centroid averaging and SHA-256-fingerprinted disk embedding cache (`.embedding_cache.npz`).
  - Multi-frame temporal consensus (`AttendanceConsensusTracker`, 5 consecutive frames) before recording attendance.
- **Course-Based Daily Attendance (`Home`, `Course`, `Faculty`, `Accounts`)**
  - Daily per-course deduplication (students are marked once per course per calendar day).
  - Admin dashboard for course creation, student photo registration, and faculty-course allocation.
  - Filterable attendance report (`/report/`) by Course, Student Name, or Student ID, with one-click PDF export (`html2pdf.js`).

---

## Open-Set Benchmark Results (LFW)

Reproducible evaluation script: [`evaluation/benchmark.py`](evaluation/benchmark.py) | Raw metrics: [`evaluation/results/metrics.json`](evaluation/results/metrics.json)

### Experimental Protocol
- **Dataset:** Labeled Faces in the Wild (LFW, native 250×250 RGB faces placed on a 640×480 webcam canvas, seed `42`).
- **Split (Zero Leakage):**
  - **50 enrolled students** (1 image for single-shot configs; 3-image mean centroid for the full upgraded config).
  - **100 validation probes** (50 known + 50 unknown from 25 disjoint identities) used exclusively to calibrate the distance threshold $\tau$.
  - **370 held-out test probes** (**170 known** probes across 50 students + **200 unknown** impostor probes across **100 completely unseen identities**).

### Ablation Study (Held-Out Test Set, $n = 370$)

| Configuration | Threshold ($\tau$) | Known Detection | Known ID Acc | FAR (Detected Unknowns) ↓ | Open-Set Acc | Open-Set F1 | ROC-AUC | TAR @ 1% FAR | Latency (FPS) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Original Baseline (2020)** (`0.25x` detect & encode, no match check, 1 img) | None | 57.6% | 56.5% | **100.0%** | 52.2% | 51.7% | 0.991 | 89.6% | 6.8 ms (147.5 FPS) |
| **2. + Calibrated Threshold Fix** (`0.25x`, 1 img) | 0.555 | 57.6% | 51.8% | 5.8% | 76.2% | 66.4% | 0.991 | 89.6% | 6.8 ms (147.5 FPS) |
| **3. + Full-Res Encoding** (`0.5x` detect → `1.0x` encode, 1 img) | 0.530 | **100.0%** | 92.9% | **2.0%** | 95.7% | 95.2% | 0.996 | 93.5% | 20.6 ms (48.5 FPS) |
| **4. Full Upgraded Pipeline** (`0.5x`→`1.0x`, 3-img centroid + cache) | 0.510 | **100.0%** | **100.0%** | 4.0% | **97.8%** | **97.7%** | **0.999** | **94.7%** | 20.8 ms (48.1 FPS) |

### Startup Latency Benchmark (50 Enrolled Students)

| Gallery Loading Strategy | Startup Time (50 Students) | Speedup |
| :--- | :---: | :---: |
| **Baseline** (re-encode every student image from disk per camera session) | 895.4 ms | 1.0× |
| **Upgraded** (auto-invalidated `.npz` disk embedding cache, warm load) | **1.34 ms** | **665.9× faster** |

![Ablation Summary](evaluation/results/ablation_summary.png)

![ROC Curves and Distance Distributions](evaluation/results/roc_and_distributions.png)

---

## Quick Start (macOS / Linux / Windows)

### 1. Create virtual environment & install dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Initialize database & create admin account
By default the project uses **SQLite** locally (set `DB_ENGINE=mysql` along with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` to use MySQL).

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 3. Run the development server
```bash
python manage.py runserver
```

Then open `http://127.0.0.1:8000/` in your browser:
1. Log in at `/login/` using your superuser username/email and password.
2. Add a course (**Courses**), register students with front-facing photos (**Students** — supports JPG, PNG, and iPhone HEIC), and optionally allocate faculty (**Faculty**).
3. Return to **Take Attendance** (`/`), select a course, and click **Launch Live Camera Recognition** to run real-time face recognition directly in the browser with green/red bounding boxes and live attendance tracking.
4. Open **Attendance Reports** (`/report/`) to filter by Student ID, Course, Student Name, or Date, and export to **PDF** or **CSV**.

---

## Running Tests & Reproducing the Benchmark

```bash
# Run unit tests & Django regression tests
python manage.py test

# Reproduce the full LFW open-set benchmark and plots
python evaluation/benchmark.py
```

### Environment Variables (Optional)
- `DJANGO_SECRET_KEY`: Production secret key
- `DJANGO_DEBUG`: `True` / `False` (default `True`)
- `DB_ENGINE`: `sqlite` (default) or `mysql`
- `FACE_MATCH_THRESHOLD`: Euclidean distance cutoff (default `0.51`)
- `FACE_DETECT_SCALE`: Detection downscale factor (default `0.5`)
- `FACE_CONSENSUS_FRAMES`: Consecutive frames required before logging attendance (default `5`)
