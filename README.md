# MedResearchOps — Clinical AI Experiment Management Platform

> **Research prototype for workflow validation only. Not a medical device. Not for clinical decision-making.**

MedResearchOps is a full-stack platform that demonstrates an end-to-end medical-imaging AI research workflow: authenticate, create a research project, upload imaging samples, run model inference, review a prototype explainability overlay, and export audit-style CSV/PDF reports. It is built as a portfolio project to showcase full-stack engineering, API design, authentication/authorization, and ML-adjacent product thinking.

- **Live demo:** _<add deployed URL here>_
- **GitHub repository:** _<add repository URL here>_

---

## Key Features

- **JWT authentication & registration** with bcrypt-hashed passwords and role-based access (`researcher`, `radiologist`, `admin`).
- **Project management** — create research projects scoped to the authenticated owner (admins can see all).
- **Image ingestion** — upload PNG/JPG/JPEG and DICOM (`.dcm`) files with validation, checksums, and thumbnails; DICOM shows a placeholder card (no clinical rendering).
- **Batch inference** — run a model over selected images, with a PyTorch pipeline and a deterministic mock fallback when the ML runtime is unavailable.
- **Prototype explainability overlay** — a deterministic, filename-seeded heatmap for interpretation UX (clearly disclaimed; not Grad-CAM).
- **Reporting** — export experiment results as CSV (with CSV-injection sanitization) and a structured PDF.
- **User-scoped dashboard** — aggregate stats and recent activity limited to the current user.
- **Audit logging** — key actions (upload, inference, explainability views, exports) are recorded.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| Frontend | Next.js 14 (App Router), React 18, TypeScript, Tailwind CSS, lucide-react |
| Backend | FastAPI, SQLAlchemy, Pydantic, python-jose/PyJWT, bcrypt |
| Database | PostgreSQL (production) / SQLite (zero-config local) |
| ML / imaging | PyTorch pipeline (optional) with mock fallback, OpenCV + NumPy for the overlay |
| Reporting | ReportLab (PDF), Python `csv` (CSV) |
| Testing | pytest, FastAPI TestClient, `tsc --noEmit` |

---

## System Architecture

```
┌──────────────┐        HTTPS/JSON        ┌───────────────────────┐
│  Next.js UI  │  ───────────────────────▶│  FastAPI backend      │
│  (frontend)  │   central api client     │  (app/main.py)        │
│              │   src/lib/api.ts         │                       │
└──────────────┘                          │  - JWT auth           │
      ▲                                    │  - project/experiment │
      │  static assets (images, heatmaps)  │  - inference + export │
      │◀───────────────────────────────── │  - audit logging      │
                                           └──────────┬────────────┘
                                                      │ SQLAlchemy
                                                      ▼
                                          ┌───────────────────────┐
                                          │  PostgreSQL / SQLite   │
                                          └───────────────────────┘
                                                      ▲
                                          ┌───────────┴────────────┐
                                          │  ml_service/            │
                                          │  predictor.py (PyTorch) │
                                          │  explain.py  (overlay)  │
                                          └─────────────────────────┘
```

- The frontend never calls the backend with hardcoded hosts; all requests go through the centralized client in `frontend/src/lib/api.ts`, driven by `NEXT_PUBLIC_API_BASE_URL`.
- The backend builds absolute asset URLs from `API_PUBLIC_BASE_URL`.

---

## Local Setup

### Prerequisites
- Python 3.11+ and `pip`
- Node.js 18+ and `npm`
- (Optional) PostgreSQL 15; SQLite works with zero configuration.

### 1. Backend

```bash
cd backend
cp .env.example .env            # then edit values (set a real JWT_SECRET)
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000 --reload
```

Interactive API docs: `http://127.0.0.1:8000/docs`

### 2. Frontend

```bash
cd frontend
cp .env.example .env.local      # NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
npm install
npm run dev
```

UI: `http://127.0.0.1:3000`

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Example |
| :--- | :--- | :--- |
| `DATABASE_URL` | Database connection string. SQLite for local, PostgreSQL for production. | `sqlite:///./medops.db` |
| `JWT_SECRET` | Secret used to sign JWTs. Use a long random value in production. | `replace-with-secure-random-secret` |
| `AUTO_CREATE_TABLES` | Auto-create missing tables on startup. | `true` |
| `SEED_DEMO_USERS` | Seed demo accounts/sample data when tables are empty. | `true` |
| `API_PUBLIC_BASE_URL` | Base URL used to build absolute asset/heatmap URLs. | `http://127.0.0.1:8000` |

### Frontend (`frontend/.env.local`)

| Variable | Description | Example |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_BASE_URL` | Base URL of the backend API. | `http://127.0.0.1:8000` |

> Never commit real `.env` files. Only the `.env.example` templates are tracked.

---

## Demo Accounts

When `SEED_DEMO_USERS=true`, the platform seeds demo profiles (bcrypt-hashed):

| Role | Email | Password |
| :--- | :--- | :--- |
| Researcher | `researcher@medops.ai` | `password123` |
| Radiologist | `radiologist@medops.ai` | `password123` |

The login screen also offers a **Use Demo Account** shortcut. Demo credentials are for local evaluation only.

---

## Full Workflow

1. **Register / Login** — create an account or use a demo account.
2. **Create Project** — define modality and target anatomy.
3. **Upload Images** — drag-and-drop PNG/JPG/DICOM; the gallery refreshes immediately.
4. **Run Inference** — select images, choose a model, and execute a batch run.
5. **View Heatmap** — open the prototype explainability overlay (original vs. overlay, with disclaimers).
6. **Export** — download CSV/PDF reports for the batch run.

---

## API Overview

Base path: `/api/v1`

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/auth/register` | Register a new user |
| `POST` | `/auth/token` | Obtain a JWT (OAuth2 password flow) |
| `GET` | `/auth/me` | Current user profile |
| `GET/POST` | `/projects` | List (owner-scoped) / create projects |
| `GET` | `/projects/{id}` | Project detail (ownership enforced) |
| `POST` | `/projects/{id}/upload` | Upload an image (ownership/admin enforced) |
| `GET` | `/projects/{id}/images` | List project images (ownership/admin enforced) |
| `GET` | `/models` | List registered AI models |
| `POST` | `/experiments` | Create an experiment (ownership/admin enforced) |
| `GET/PUT/DELETE` | `/experiments/{id}` | Experiment CRUD (ownership/admin enforced) |
| `POST` | `/experiments/{id}/run` | Run batch inference |
| `GET` | `/inference/runs` | List inference results (user-scoped) |
| `GET` | `/inference/{id}/explain` | Prototype explainability overlay |
| `GET` | `/experiments/{id}/export/csv` | Export results as CSV |
| `GET` | `/experiments/{id}/export/pdf` | Export results as PDF |
| `GET` | `/dashboard/stats` | User-scoped dashboard statistics |

Full request/response examples live in [`docs/api_endpoints.md`](docs/api_endpoints.md).

---

## Testing

### Backend

```bash
cd backend
python -m pytest tests -q
```

### Frontend

```bash
cd frontend
npx tsc --noEmit     # type-check
npm run build        # production build
npm run lint         # lint (if configured)
```

---

## Screenshots

_Add screenshots/GIFs here for the portfolio:_

- `docs/screenshots/login.png` — Login / demo account
- `docs/screenshots/dashboard.png` — User-scoped dashboard
- `docs/screenshots/project-detail.png` — Upload + inference sandbox
- `docs/screenshots/heatmap.png` — Prototype explainability overlay
- `docs/screenshots/report.png` — Exported PDF report

---

## Research Prototype Disclaimer

This project is a **research prototype for workflow validation**. It is **not** a medical device and must **not** be used for clinical decision-making.

- Predictions may be produced by a **mock inference engine** when the PyTorch runtime is unavailable.
- The explainability view is a **prototype explainability overlay** — a deterministic, filename-seeded heatmap for UX demonstration. It is **not** a clinically validated Grad-CAM output.
- No claim of real clinical diagnosis or clinically validated AI is made.

---

## Limitations

- **DICOM** files are stored and shown as placeholders; there is no real DICOM decoding, windowing, or de-identification.
- **Explainability** is a deterministic overlay, not true model attribution (e.g., Grad-CAM/Integrated Gradients).
- **Inference** falls back to a deterministic mock when the ML runtime/weights are unavailable, so results are illustrative.
- **Report export** is oriented around the experiment created during the current session in the UI.
- Model registry is seeded/sample data rather than a full MLOps model store.

---

## Future Work

- Real DICOM ingestion with de-identification and viewer support.
- True model-attribution explainability (Grad-CAM, Integrated Gradients) with validation.
- Background job queue for long-running inference and progress streaming.
- Model registry with versioning, metrics, and artifact storage.
- Team/organization multi-tenancy and granular RBAC.
- CI/CD pipeline and containerized deployment.

---

## Security Notes

- Passwords are hashed with **bcrypt**; only hashes are stored.
- API access uses **JWT bearer tokens**; protected routes require a valid token.
- Resource access is **ownership-scoped**, with an explicit `admin` override; cross-user access returns `403`.
- CSV export **sanitizes** cells to mitigate CSV/formula injection.
- Secrets are provided via environment variables and are never committed (`.env` is git-ignored; only `.env.example` templates are tracked).
- Set a strong, unique `JWT_SECRET` in every non-local environment. The default CORS policy is permissive for local development and should be restricted before deployment.
