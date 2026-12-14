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

## How to Run Locally (macOS / Linux / Windows)

### Prerequisites
- Python 3.10+ (tested on Python 3.14 on Apple Silicon macOS)
- C++ build tools (`xcode-select --install` on macOS, `build-essential` on Linux, or Visual Studio Build Tools on Windows) for building `dlib` if no prebuilt wheel is available

### 1. Clone the repository & set up a virtual environment
```bash
git clone https://github.com/SMShoron/face-recognition-vFinal.git
cd face-recognition-vFinal

python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell / CMD

pip install -r requirements.txt
```
> **macOS tip:** If your shell aliases `python` to a global Python binary, run `.venv/bin/python` directly instead of `python` in the commands below.

### 2. Initialize the database & create an admin account
SQLite (`db.sqlite3`) is configured by default for zero-setup local usage (no MySQL installation required). To use MySQL instead, set `DB_ENGINE=mysql` along with `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 3. Start the web server
```bash
python manage.py runserver
```

### 4. Using the Application
Open **http://127.0.0.1:8000/** in your browser:
1. **Admin Login (`/login/`):** Sign in with your superuser username (or email) and password.
2. **Add Courses (`/course/add/`):** Create one or more courses (code, name, semester).
3. **Register Students (`/accounts/add_user/`):** Add student details and upload a clear front-facing face photo (supports **JPG**, **PNG**, and iPhone **HEIC**). Uploaded photos are stored locally in `media/` (gitignored).
4. **Allocate Faculty (`/faculty/add/`):** Optionally assign faculty members to courses.
5. **Take Live Attendance (`/` → `/detect/`):** Select a course and click **Launch Live Camera Recognition**. Allow camera access in the browser:
   - Registered students display a **green** box with Euclidean distance and consensus progress (`5/5 → PRESENT`), automatically recording daily attendance.
   - Unregistered faces display a **red `UNKNOWN`** box and are rejected.
6. **View & Export Reports (`/report/`):** Filter attendance records by **Student ID**, **Course**, **Student Name**, or **Date**, and export to **PDF** or **CSV**.

---

## Running Tests & Reproducing the Benchmark

```bash
# Run Django check and all 16 unit + integration tests
python manage.py check
python manage.py test --verbosity=2

# Reproduce the full LFW open-set benchmark and regenerate plots
# (auto-downloads LFW into evaluation/data/ on first run)
python evaluation/benchmark.py
```

### Environment Variables (Optional)
- `DJANGO_SECRET_KEY`: Production secret key
- `DJANGO_DEBUG`: `True` / `False` (default `True`)
- `DJANGO_TIME_ZONE`: IANA timezone name (defaults to auto-detecting your system timezone, e.g. `America/New_York`)
- `DB_ENGINE`: `sqlite` (default) or `mysql`
- `FACE_MATCH_THRESHOLD`: Euclidean distance cutoff (default `0.51`)
- `FACE_DETECT_SCALE`: Detection downscale factor (default `0.5`)
- `FACE_CONSENSUS_FRAMES`: Consecutive frames required before logging attendance (default `5`)
