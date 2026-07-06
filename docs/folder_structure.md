# Folder Structure Design - MedResearchOps

This document outlines the directory structure of the MedResearchOps workspace. It is structured as a monorepo containing the decoupled frontend client, the FastAPI orchestrator backend, the ML services, and devops configuration files.

---

## 1. Project Directory Tree

```
/
├── docs/                           # Architecture, database schema, API spec, and plans
├── scripts/                        # Database seeding, mock DICOM generation, and local setup scripts
│   ├── seed_db.py                  # Inserts mock models, configurations, and users
│   └── generate_mock_dicom.py      # Generates synthetic DICOMs for local testing
│
├── frontend/                       # Next.js SPA
│   ├── public/                     # Static files (icons, default images)
│   ├── src/
│   │   ├── components/             # Reusable UI widgets
│   │   │   ├── ui/                 # Custom Tailwind CSS / Shadcn base components
│   │   │   ├── dataset/            # Dataset upload, table list, and detail components
│   │   │   ├── pipeline/           # Interactive preprocessing config and drag-drop builder
│   │   │   ├── inference/          # Image viewer, Grad-CAM transparency overlay sliders
│   │   │   └── report/             # Report templates, editor, and PDF export trigger
│   │   ├── hooks/                  # Custom React hooks (auth, query hooks)
│   │   ├── layouts/                # Base layouts (Auth, Main Dashboard, Fullscreen Viewer)
│   │   ├── lib/                    # Core utilities (api client, dicom helper)
│   │   ├── pages/ (or app/)        # App router or Pages Router (Next.js)
│   │   ├── styles/                 # Tailwind core styles and global css overrides
│   │   └── types/                  # TypeScript interface definitions matching FastAPI Pydantic shapes
│   ├── package.json
│   ├── tsconfig.json
│   └── tailwind.config.js
│
├── backend/                        # FastAPI Service
│   ├── app/
│   │   ├── api/                    # HTTP REST Routes
│   │   │   ├── auth.py             # Login, signup, JWT validation
│   │   │   ├── datasets.py         # Ingestion, DICOM de-identification trigger, list
│   │   │   ├── preprocessing.py    # Pipeline configs and runs tracking
│   │   │   ├── models.py           # Model registration registry
│   │   │   ├── inference.py        # Model run trigger and visualization
│   │   │   └── reports.py          # Summary compilation and PDF rendering
│   │   ├── core/                   # Shared configurations
│   │   │   ├── config.py           # Environment variables (Supabase, Postgres, Storage)
│   │   │   ├── database.py         # SQLAlchemy / SQLModel connection pool setups
│   │   │   └── security.py         # Password hashing and JWT generation utils
│   │   ├── models/                 # SQLAlchemy / SQLModel ORM models
│   │   ├── schemas/                # Pydantic schemas (Request / Response validation shapes)
│   │   ├── services/               # Database query abstractions and business logic handlers
│   │   └── main.py                 # FastAPI Entrypoint and CORS setups
│   ├── tests/                      # Pytest unit and integration tests
│   ├── Dockerfile
│   └── requirements.txt
│
├── ml_service/                     # Python ML Inference & Vision Processing Service (Decoupled Engine)
│   ├── core/
│   │   ├── dicom.py                # Pydicom wrapper for PHI scrubbing & PNG conversion
│   │   ├── preprocessing.py        # OpenCV, albumentations pipeline executions
│   │   ├── inference.py            # PyTorch Model loaders and prediction runner
│   │   └── xai.py                  # Grad-CAM and integrated gradients hook implementations
│   ├── weights/                    # Directory for caching model weight checkpoints locally (.pth, .onnx)
│   ├── main.py                     # Light FastAPI wrapper for RPC communication with backend
│   ├── Dockerfile
│   └── requirements.txt
│
└── docker-compose.yml              # Local dev orchestra (Postgres, Local Object Storage, BE, ML, FE)
```

---

## 2. Structural Alignment
To guarantee structural clean code and high reliability:
1. **Frontend-Backend Interface Synchronization**:
   - Pydantic models in `backend/app/schemas/` will match TypeScript interface definitions in `frontend/src/types/` exactly.
2. **Worker Isolation**:
   - The heavy dependencies of the machine learning stack (e.g., PyTorch, TorchVision) are isolated inside `ml_service/requirements.txt`.
   - The standard API dependencies (e.g., FastAPI, SQLAlchemy, JWT) are kept in `backend/requirements.txt` to enable rapid, lightweight builds and deployments for the API gateway.
