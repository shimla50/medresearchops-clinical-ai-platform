import os
import uuid
import shutil
import hashlib
import re
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

# Explicitly load environment variables before importing other app modules
load_dotenv()

import sys
root_path = Path(__file__).resolve().parent.parent.parent
if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

from fastapi import FastAPI, HTTPException, status, Depends, File, UploadFile
from pydantic import EmailStr

from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import engine, get_db, SessionLocal
from app.ml.engine import MockAIModel
from app.auth import verify_password, hash_password, create_access_token, decode_access_token
from app.otp_service import create_and_send_otp, verify_otp


# Setup static directory and upload path
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = STATIC_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

# Public base URL used to build absolute URLs for static assets (images, heatmaps).
# Falls back to local dev host when API_PUBLIC_BASE_URL is not configured.
PUBLIC_BASE_URL = os.getenv("API_PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


app = FastAPI(
    title="MedResearchOps API",
    description="Backend API with PostgreSQL persistence for Clinical AI Experiment Management Platform",
    version="2.0.0"
)

# Mount StaticFiles
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")


# --- Audit Logging Utility ---

def log_audit(db: Session, user_id: str, action: str, entity_type: str, entity_id: str, details: dict = None):
    audit = models.AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {}
    )
    db.add(audit)
    db.commit()

def is_strong_password(password: str) -> bool:
    if len(password) < 8:
        return False
    if not re.search(r"[A-Z]", password):
        return False
    if not re.search(r"[a-z]", password):
        return False
    if not re.search(r"\d", password):
        return False
    if not re.search(r"[^A-Za-z0-9]", password):
        return False
    return True


def create_registration_token(email: str) -> str:
    payload = {"email": email.lower().strip(), "exp": datetime.now(timezone.utc) + timedelta(minutes=10)}
    return create_access_token(email.lower().strip(), expires_delta=timedelta(minutes=10))


def decode_registration_token(token: str) -> Optional[str]:
    try:
        return decode_access_token(token)
    except Exception:
        return None


# --- Database Startup Scaffolding and Seeding ---

def ensure_initial_admin(db: Session) -> None:
    initial_admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "").strip()
    initial_admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "").strip()

    if not initial_admin_email or not initial_admin_password:
        return

    existing_admin = db.query(models.User).filter(models.User.email == initial_admin_email).first()
    if existing_admin:
        if existing_admin.role != "admin":
            existing_admin.role = "admin"
            db.commit()
        return

    admin_user = models.User(
        email=initial_admin_email,
        password_hash=hash_password(initial_admin_password),
        full_name="Platform Administrator",
        role="admin",
    )
    db.add(admin_user)
    db.commit()


def seed_default_ai_models(db: Session) -> None:
    default_ai_models = [
        {
            "id": "mri-cnn-prototype-v1",
            "display_name": "MRI-CNN Prototype (PyTorch)",
            "version": "v1.0",
            "modality": "mri",
            "labels": ["Control", "Depression Pattern", "Anxiety Pattern", "Other Finding"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "mri-vit-prototype-v1",
            "display_name": "MRI-ViT Prototype (PyTorch)",
            "version": "v1.0",
            "modality": "mri",
            "labels": ["Control", "Depression Pattern", "Anxiety Pattern", "Other Finding"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "mri-resnet-research-v1",
            "display_name": "MRI-ResNet Research Sandbox",
            "version": "v1.0",
            "modality": "mri",
            "labels": ["Control", "Depression Pattern", "Anxiety Pattern", "Other Finding"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "cxr-cnn-prototype-v1",
            "display_name": "CXR-CNN Prototype (PyTorch)",
            "version": "v1.0",
            "modality": "xray",
            "labels": ["Normal", "Pneumonia", "Tuberculosis", "Other Pathology"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "cxr-vit-prototype-v1",
            "display_name": "CXR-ViT Prototype (PyTorch)",
            "version": "v1.0",
            "modality": "xray",
            "labels": ["Normal", "Pneumonia", "Tuberculosis", "Other Pathology"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "cxr-mobilenet-prototype-v1",
            "display_name": "CXR-MobileNet Prototype",
            "version": "v1.0",
            "modality": "xray",
            "labels": ["Normal", "Pneumonia", "Tuberculosis", "Other Pathology"],
            "status": "active",
            "framework": "pytorch",
            "trained_on": "workflow_validation_dataset",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
        {
            "id": "mock-baseline-v1",
            "display_name": "Mock Baseline Workflow Validator",
            "version": "v0.5",
            "modality": "generic",
            "labels": ["Class A", "Class B"],
            "status": "active",
            "framework": "mock",
            "trained_on": "in_silico_workflow_validation",
            "clinical_validity": "not_clinically_validated",
            "input_size": "224x224",
            "supports_clahe": True,
        },
    ]

    for model_data in default_ai_models:
        existing_model = db.query(models.AIModel).filter(models.AIModel.id == model_data["id"]).first()
        if existing_model:
            for field, value in model_data.items():
                if field != "id":
                    setattr(existing_model, field, value)
        else:
            db.add(models.AIModel(**model_data))

    db.commit()


@app.on_event("startup")
def on_startup():
    # 1. Auto-create tables if AUTO_CREATE_TABLES is enabled
    if os.getenv("AUTO_CREATE_TABLES", "false").lower() == "true":
        print("Auto-creating database tables...")
        models.Base.metadata.create_all(bind=engine)

    # 2. Seed default data if SEED_DEMO_USERS is enabled
    if os.getenv("SEED_DEMO_USERS", "false").lower() == "true":
        db = SessionLocal()
        try:
            print("Seeding default AI models...")
            seed_default_ai_models(db)
            ensure_initial_admin(db)

            # Check and seed users
            if db.query(models.User).count() == 0:
                print("Seeding default demo users...")
                researcher = models.User(
                    id="u1",
                    email="researcher@medops.ai",
                    password_hash=hash_password("password123"),
                    full_name="Dr. Sarah Chen",

                    role="researcher"
                )
                radiologist = models.User(
                    id="u2",
                    email="radiologist@medops.ai",
                    password_hash=hash_password("password123"),
                    full_name="Dr. James Carter",
                    role="radiologist"
                )
                db.add(researcher)
                db.add(radiologist)
                db.commit()

                # Seed associated mock Projects
                print("Seeding default research projects...")
                p1 = models.ResearchProject(
                    id="p1",
                    name="Pneumonia CXR Evaluation",
                    description="Evaluating ResNet & DenseNet for chest X-ray pneumonia classification.",
                    modality="xray",
                    body_part="Chest",
                    owner_id="u1"
                )
                p2 = models.ResearchProject(
                    id="p2",
                    name="Brain Tumor Segmentation",
                    description="Benchmarking UNet architectures on brain T2-weighted MRI scans.",
                    modality="mri",
                    body_part="Brain",
                    owner_id="u1"
                )
                db.add(p1)
                db.add(p2)
                db.commit()

                # Seed associated Datasets
                print("Seeding default datasets...")
                d1 = models.Dataset(
                    id="d1",
                    project_id="p1",
                    name="MIMIC-CXR-Sub",
                    description="500 chest X-rays with pneumonia labels.",
                    image_count=120,
                    created_by="u1"
                )
                d2 = models.Dataset(
                    id="d2",
                    project_id="p2",
                    name="BraTS2026-T2w",
                    description="T2-weighted MRI scans.",
                    image_count=45,
                    created_by="u1"
                )
                db.add(d1)
                db.add(d2)
                db.commit()

                # Seed associated Experiments
                print("Seeding default experiments...")
                e1 = models.Experiment(
                    id="e1",
                    project_id="p1",
                    name="ResNet50 Classification Run",
                    description="Baseline ResNet model trained on MIMIC-CXR.",
                    model_name="ResNet50-CXR",
                    model_version="v1.0",
                    status="completed",
                    created_by="u1"
                )
                e2 = models.Experiment(
                    id="e2",
                    project_id="p1",
                    name="DenseNet121 Evaluation Run",
                    description="Evaluating DenseNet model trained on MIMIC-CXR.",
                    model_name="DenseNet121-CXR",
                    model_version="v1.2",
                    status="completed",
                    created_by="u1"
                )
                db.add(e1)
                db.add(e2)
                db.commit()

                # Seed associated Images
                print("Seeding default uploaded images...")
                img1 = models.UploadedImage(
                    id="img1",
                    dataset_id="d1",
                    filename="patient_045_cxr.dcm",
                    filepath="/images/patient_045_cxr.png",
                    patient_metadata={"Modality": "CXR", "BodyPartExamined": "CHEST"},
                    created_by="u1"
                )
                img2 = models.UploadedImage(
                    id="img2",
                    dataset_id="d1",
                    filename="patient_102_cxr.dcm",
                    filepath="/images/patient_102_cxr.png",
                    patient_metadata={"Modality": "CXR", "BodyPartExamined": "CHEST"},
                    created_by="u1"
                )
                db.add(img1)
                db.add(img2)
                db.commit()

                # Seed associated Inference Results
                print("Seeding default inference results...")
                ir1 = models.InferenceResult(
                    id="ir1",
                    experiment_id="e1",
                    image_id="img1",
                    predictions={"Normal": 0.15, "Pneumonia": 0.85},
                    latency_ms=120,
                    status="completed"
                )
                ir2 = models.InferenceResult(
                    id="ir2",
                    experiment_id="e2",
                    image_id="img2",
                    predictions={"Normal": 0.94, "Pneumonia": 0.06},
                    latency_ms=145,
                    status="completed"
                )
                db.add(ir1)
                db.add(ir2)
                db.commit()
                print("Database seeded with mock records successfully.")
        except Exception as ex:
            print(f"Error seeding database: {ex}")
            db.rollback()
        finally:
            db.close()


# --- Authentication Dependency ---

def _require_project_access(project: models.ResearchProject, current_user: models.User) -> None:
    if current_user.role != "admin" and project.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this project",
        )


def _scoped_project_ids(db: Session, current_user: models.User) -> List[str]:
    query = db.query(models.ResearchProject.id)
    if current_user.role != "admin":
        query = query.filter(models.ResearchProject.owner_id == current_user.id)
    return [row[0] for row in query.all()]


def _map_inference_run(result: models.InferenceResult) -> Dict[str, Any]:
    project_id = result.experiment.project_id if result.experiment else ""
    return {
        "id": result.id,
        "project_id": project_id,
        # image_id lets the frontend gallery match a result back to its image card.
        "image_id": result.image_id,
        "experiment_id": result.experiment_id,
        "model_id": result.model_id or (result.experiment.id if result.experiment else ""),
        "model_name": result.model_name or (result.experiment.model_name if result.experiment else "Model"),
        "image_filename": result.image.original_filename if result.image else "image.dcm",
        "prediction_label": result.prediction_label,
        "confidence_score": result.confidence_score,
        "engine_type": result.engine_type,
        "status": result.status,
        "predictions": [
            {"class": label, "probability": prob}
            for label, prob in (result.predictions or {}).items()
        ],
        "latency_ms": result.latency_ms or 100,
        "created_at": (
            result.created_at.isoformat() + "Z"
            if result.created_at
            else datetime.utcnow().isoformat() + "Z"
        ),
    }


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    user_id = decode_access_token(token)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalid or user not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

# --- REST Routes ---

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        # Verify DB connection check
        db.execute(models.text("SELECT 1") if hasattr(models, 'text') else "SELECT 1")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return {
        "status": "healthy",
        "database": db_status,
        "timestamp": datetime.utcnow().isoformat()
    }


# Authentication Endpoints
@app.post("/api/v1/auth/start-registration")
def start_registration(payload: schemas.EmailRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid email address.")

    existing_user = db.query(models.User).filter(models.User.email == email).first()
    if existing_user and existing_user.email_verified:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="An account with this email already exists.")

    if existing_user:
        existing_user.email_verified = False
        existing_user.password_hash = existing_user.password_hash
        db.commit()
    else:
        pending_user = models.User(
            email=email,
            password_hash=hash_password("temporary-password-change-me"),
            full_name="Pending Registration",
            role="researcher",
            email_verified=False,
            is_active=False,
        )
        db.add(pending_user)
        db.commit()
        db.refresh(pending_user)

    create_and_send_otp(email, "email_verification", db=db)
    return {"message": "Verification code sent."}


@app.post("/api/v1/auth/verify-registration-otp")
def verify_registration_otp(payload: schemas.OTPVerifyRequest, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    if not verify_otp(email, "email_verification", payload.otp, db=db):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")

    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    token = create_registration_token(email)
    return {"message": "Email verified.", "registration_token": token}


@app.post("/api/v1/auth/complete-registration")
def complete_registration(payload: schemas.CompleteRegistrationRequest, db: Session = Depends(get_db)):
    email = decode_registration_token(payload.registration_token)
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration session expired.")

    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match.")

    if not is_strong_password(payload.password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password does not meet the strength requirements.")

    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        user = models.User(
            email=email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            role="researcher",
            email_verified=True,
            is_active=True,
            verified_at=datetime.now(timezone.utc),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return {"message": "Account created successfully."}

    user.full_name = payload.full_name.strip()
    user.password_hash = hash_password(payload.password)
    user.email_verified = True
    user.is_active = True
    user.verified_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Account created successfully."}


@app.post("/api/v1/auth/otp/request")
def request_otp(payload: schemas.OTPRequest, db: Session = Depends(get_db)):
    create_and_send_otp(str(payload.email), payload.purpose, db=db)
    return {"message": "OTP sent"}


@app.post("/api/v1/auth/verify-email")
@app.post("/api/v1/auth/otp/verify")
def verify_email(payload: schemas.OTPVerifyRequest, db: Session = Depends(get_db)):
    if not verify_otp(str(payload.email), "email_verification", payload.otp, db=db):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")

    user = db.query(models.User).filter(models.User.email == str(payload.email)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.email_verified = True
    user.verified_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Email verified successfully"}


@app.post("/api/v1/auth/resend-verification-otp")
def resend_verification_otp(payload: schemas.OTPRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == str(payload.email)).first()
    if user and not user.email_verified:
        create_and_send_otp(str(user.email), "email_verification", db=db)
    return {"message": "If your account exists and is unverified, a new verification code has been sent."}


@app.post("/api/v1/auth/password-reset")
def password_reset(payload: schemas.PasswordResetRequest, db: Session = Depends(get_db)):
    if not verify_otp(str(payload.email), "password_reset", payload.otp, db=db):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")

    user = db.query(models.User).filter(models.User.email == str(payload.email)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password reset successful"}


@app.post("/api/v1/auth/token", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form_data.username
    password = form_data.password
    
    user = db.query(models.User).filter(models.User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your account."
        )

    if not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect email or password"
        )
        
    log_audit(db, user.id, "login", "users", user.id, {"email": email})
    
    access_token = create_access_token(user.id)
    return schemas.Token(
        access_token=access_token,
        token_type="bearer",
        user_email=user.email,
        user_name=user.full_name,
        role=user.role
    )

@app.get("/api/v1/auth/me", response_model=schemas.UserProfile)
def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user


@app.get("/api/v1/dashboard/stats", response_model=schemas.DashboardStatsOut)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    project_ids = _scoped_project_ids(db, current_user)
    total_projects = len(project_ids)

    if current_user.role == "admin":
        total_datasets = db.query(models.Dataset).count()
        total_uploaded_images = db.query(models.UploadedImage).count()
        total_experiments = db.query(models.Experiment).count()
        inference_query = db.query(models.InferenceResult)
    else:
        if not project_ids:
            return schemas.DashboardStatsOut(
                total_projects=0,
                total_datasets=0,
                total_uploaded_images=0,
                total_experiments=0,
                total_inference_results=0,
                recent_inference_results=[],
            )
        total_datasets = (
            db.query(models.Dataset)
            .filter(models.Dataset.project_id.in_(project_ids))
            .count()
        )
        total_uploaded_images = (
            db.query(models.UploadedImage)
            .join(models.Dataset)
            .filter(models.Dataset.project_id.in_(project_ids))
            .count()
        )
        total_experiments = (
            db.query(models.Experiment)
            .filter(models.Experiment.project_id.in_(project_ids))
            .count()
        )
        inference_query = (
            db.query(models.InferenceResult)
            .join(models.Experiment)
            .filter(models.Experiment.project_id.in_(project_ids))
        )

    total_inference_results = inference_query.count()
    recent_results = (
        inference_query.order_by(models.InferenceResult.created_at.desc())
        .limit(5)
        .all()
    )

    return schemas.DashboardStatsOut(
        total_projects=total_projects,
        total_datasets=total_datasets,
        total_uploaded_images=total_uploaded_images,
        total_experiments=total_experiments,
        total_inference_results=total_inference_results,
        recent_inference_results=[
            schemas.DashboardInferenceSummary(**_map_inference_run(result))
            for result in recent_results
        ],
    )


# --- Projects CRUD Routes ---

@app.get("/api/v1/projects", response_model=List[schemas.ProjectOut])
def list_projects(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    query = db.query(models.ResearchProject)
    if current_user.role != "admin":
        query = query.filter(models.ResearchProject.owner_id == current_user.id)
    return query.all()

@app.post("/api/v1/projects", response_model=schemas.ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    db_project = models.ResearchProject(
        name=project.name,
        description=project.description,
        modality=project.modality,
        body_part=project.body_part,
        owner_id=current_user.id
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    
    # Create associated dataset to mimic active UI pipelines
    db_dataset = models.Dataset(
        project_id=db_project.id,
        name=f"{project.name.replace(' ', '-')}-Dataset",
        description=f"Auto-generated dataset container for {project.name}",
        image_count=0,
        created_by=current_user.id
    )
    db.add(db_dataset)
    db.commit()
    
    log_audit(db, current_user.id, "create", "research_projects", db_project.id, {"name": project.name})
    return db_project

@app.get("/api/v1/projects/{project_id}", response_model=schemas.ProjectOut)
def get_project(project_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    _require_project_access(project, current_user)
    return project

@app.put("/api/v1/projects/{project_id}", response_model=schemas.ProjectOut)
def update_project(project_id: str, project_update: schemas.ProjectUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    
    # Update fields if provided
    update_data = project_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)
        
    db.commit()
    db.refresh(project)
    log_audit(db, current_user.id, "update", "research_projects", project.id, update_data)
    return project

@app.delete("/api/v1/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    
    db.delete(project)
    db.commit()
    log_audit(db, current_user.id, "delete", "research_projects", project_id, {"name": project.name})
    return None


# --- Experiments CRUD Routes ---

@app.get("/api/v1/experiments", response_model=List[schemas.ExperimentOut])
def list_experiments(project_id: Optional[str] = None, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    query = db.query(models.Experiment).join(models.ResearchProject)
    if current_user.role != "admin":
        query = query.filter(models.ResearchProject.owner_id == current_user.id)
    if project_id:
        query = query.filter(models.Experiment.project_id == project_id)
    return query.all()

@app.post("/api/v1/experiments", response_model=schemas.ExperimentOut, status_code=status.HTTP_201_CREATED)
def create_experiment(experiment: schemas.ExperimentCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # Verify project exists
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent project not found")

    # Only the project owner (or an admin) may create experiments in a project
    _require_project_access(project, current_user)

    db_experiment = models.Experiment(
        project_id=experiment.project_id,
        name=experiment.name,
        description=experiment.description,
        model_name=experiment.model_name,
        model_version=experiment.model_version,
        status="pending",
        created_by=current_user.id
    )
    db.add(db_experiment)
    db.commit()
    db.refresh(db_experiment)
    
    log_audit(db, current_user.id, "create", "experiments", db_experiment.id, {"name": experiment.name})
    return db_experiment

@app.get("/api/v1/experiments/{experiment_id}", response_model=schemas.ExperimentOut)
def get_experiment(experiment_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated project not found")
    _require_project_access(project, current_user)
    return experiment

@app.put("/api/v1/experiments/{experiment_id}", response_model=schemas.ExperimentOut)
def update_experiment(experiment_id: str, experiment_update: schemas.ExperimentUpdate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated project not found")
    _require_project_access(project, current_user)

    update_data = experiment_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(experiment, key, value)
        
    db.commit()
    db.refresh(experiment)
    log_audit(db, current_user.id, "update", "experiments", experiment.id, update_data)
    return experiment

@app.delete("/api/v1/experiments/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_experiment(experiment_id: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated project not found")
    _require_project_access(project, current_user)

    db.delete(experiment)
    db.commit()
    log_audit(db, current_user.id, "delete", "experiments", experiment_id, {"name": experiment.name})
    return None


# --- Datasets, Preprocessing, and Inference listing (UI support fallback) ---

@app.get("/api/v1/datasets", response_model=List[schemas.DatasetOut])
def list_datasets(project_id: Optional[str] = None, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    query = db.query(models.Dataset).join(models.ResearchProject)
    if current_user.role != "admin":
        query = query.filter(models.ResearchProject.owner_id == current_user.id)
    if project_id:
        query = query.filter(models.Dataset.project_id == project_id)
    return query.all()

@app.get("/api/v1/preprocessing/runs")
def list_preprocessing_runs(project_id: Optional[str] = None, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # No PreprocessingRun persistence model yet — return empty list until pipeline jobs are stored.
    return []

@app.get("/api/v1/inference/runs")
def list_inference_runs(project_id: Optional[str] = None, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    query = (
        db.query(models.InferenceResult)
        .join(models.Experiment)
        .join(models.ResearchProject)
    )
    if current_user.role != "admin":
        query = query.filter(models.ResearchProject.owner_id == current_user.id)
    if project_id:
        query = query.filter(models.ResearchProject.id == project_id)

    results = query.order_by(models.InferenceResult.created_at.desc()).all()
    return [_map_inference_run(r) for r in results]


# --- Dynamic Image Ingestion Routes ---

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".dcm"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

@app.post("/api/v1/projects/{project_id}/upload", response_model=schemas.UploadedImageOut)
async def upload_project_image(
    project_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Verify project exists
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        
    # 2. Verify project ownership/authorization (admins may access any project)
    if project.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to upload to this project")

    # 3. Read and validate file content
    contents = await file.read()
    file_size = len(contents)
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File size exceeds the 10MB limit")
        
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file format. Only PNG, JPG, JPEG, and DICOM (DCM) are allowed.")

    # 4. Calculate checksum and create unique filename
    checksum = hashlib.sha256(contents).hexdigest()
    file_uuid = str(uuid.uuid4())
    stored_filename = f"{file_uuid}{ext}"
    
    # 5. Save file to absolute project subfolder
    proj_upload_dir = UPLOADS_DIR / project_id
    proj_upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = proj_upload_dir / stored_filename
    
    try:
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to write file to disk: {str(e)}")

    # 6. Retrieve or create dataset for project
    dataset = db.query(models.Dataset).filter(models.Dataset.project_id == project_id).first()
    if not dataset:
        dataset = models.Dataset(
            project_id=project_id,
            name=f"{project.name.replace(' ', '-')}-Dataset",
            description=f"Cohort dataset for {project.name}",
            image_count=0,
            created_by=current_user.id
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)

    # 7. Map database variables
    is_dicom = (ext == ".dcm")
    public_url = f"{PUBLIC_BASE_URL}/static/uploads/{project_id}/{stored_filename}"
    
    db_image = models.UploadedImage(
        dataset_id=dataset.id,
        original_filename=file.filename,
        stored_filename=stored_filename,
        file_extension=ext.replace(".", ""),
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=file_size,
        storage_path=str(file_path.resolve()),
        public_url=public_url,
        checksum_sha256=checksum,
        is_dicom=is_dicom,
        thumbnail_path=public_url if not is_dicom else None,
        preview_available=not is_dicom,
        anonymization_status="pending" if is_dicom else "completed",
        processing_status="pending",
        uploaded_by=current_user.id,
        patient_metadata={}
    )
    
    db.add(db_image)
    dataset.image_count += 1
    db.commit()
    db.refresh(db_image)

    # 8. Log audit entry UPLOAD_IMAGE
    log_audit(
        db=db,
        user_id=current_user.id,
        action="UPLOAD_IMAGE",
        entity_type="uploaded_images",
        entity_id=db_image.id,
        details={
            "filename": file.filename,
            "file_size": file_size,
            "project_id": project_id,
            "file_type": ext
        }
    )

    return db_image


@app.get("/api/v1/projects/{project_id}/images", response_model=List[schemas.UploadedImageOut])
def get_project_images(
    project_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # Verify project exists
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    # Verify project ownership/authorization (admins may access any project)
    if project.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this project")

    # Fetch images linked to datasets of this project
    images = db.query(models.UploadedImage).join(models.Dataset).filter(models.Dataset.project_id == project_id).all()
    return images


# --- Model Registry & Inference Execution Endpoints ---

@app.get("/api/v1/models", response_model=List[schemas.AIModelOut])
def list_ai_models(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Returns registered AI models available for medical validation runs.
    """
    return db.query(models.AIModel).all()


@app.post("/api/v1/experiments/{experiment_id}/run", response_model=schemas.BatchInferenceResponse)
async def run_experiment_inference(
    experiment_id: str,
    req: schemas.InferenceRunRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Fetch and verify experiment
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment configuration not found")

    # 2. Verify project ownership/authorization (admins may access any project)
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project or (project.owner_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to run analysis in this project")

    # 3. Verify batch image count
    if not req.image_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Batch execution requires at least one image ID")

    # 4. Fetch target images and map associated model
    images = db.query(models.UploadedImage).filter(models.UploadedImage.id.in_(req.image_ids)).all()
    if len(images) != len(req.image_ids):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more selected image IDs were not found")

    ai_model = db.query(models.AIModel).filter(models.AIModel.display_name == experiment.model_name).first()
    labels = ai_model.labels if ai_model else ["Normal", "Pneumonia"]
    model_id = ai_model.id if ai_model else None

    # Transition experiment status to running
    experiment.status = "running"
    db.commit()

    # 5. Initialize the inference engine (with mock fallback)
    try:
        from ml_service.predictor import PyTorchInferencePipeline
        engine_model = PyTorchInferencePipeline(
            model_name=experiment.model_name,
            labels=labels
        )
        has_pytorch_engine = True
    except BaseException as exc:
        print(f"Failed to load PyTorch engine ({exc}), falling back to MockAIModel.")
        engine_model = MockAIModel(
            model_name=experiment.model_name,
            model_version=experiment.model_version,
            classes=labels
        )
        has_pytorch_engine = False


    results = []
    completed_count = 0
    failed_count = 0
    total_confidence = 0.0
    label_distribution = {label: 0 for label in labels}

    # 6. Execute predictions on the image batch
    for image in images:
        is_dicom = image.file_extension == "dcm" or image.original_filename.lower().endswith(".dcm")

        # If it is DICOM, we fail it with a controlled error message if using PyTorch engine
        if is_dicom and has_pytorch_engine:
            failed_count += 1
            db_fail = models.InferenceResult(
                experiment_id=experiment.id,
                image_id=image.id,
                model_id=model_id,
                model_name=experiment.model_name,
                model_version=experiment.model_version,
                prediction_label="Unsupported",
                confidence_score=0.0,
                logits={},
                predictions={"error": "DICOM parsing and anonymization not implemented yet in PyTorch pipeline"},
                engine_type="pytorch_prototype",
                preprocessing_config={"clahe": req.clahe},
                latency_ms=0,
                status="failed"
            )
            db.add(db_fail)
            results.append(db_fail)
            continue

        try:
            # Read local file contents if available, otherwise use default stub
            file_bytes = b"mock_dicom_or_png_data"
            if os.path.exists(image.storage_path):
                with open(image.storage_path, "rb") as f:
                    file_bytes = f.read()

            if has_pytorch_engine:
                pred = engine_model.predict(file_bytes, image.original_filename, clahe=req.clahe, test_mode=req.test_mode)
                engine_type = "pytorch_prototype"
            else:
                # Mock fallback
                pred = engine_model.predict(file_bytes, image.original_filename, test_mode=req.test_mode)
                engine_type = "mock_fallback"

            # Store result entry in DB
            db_res = models.InferenceResult(
                experiment_id=experiment.id,
                image_id=image.id,
                model_id=model_id,
                model_name=experiment.model_name,
                model_version=experiment.model_version,
                prediction_label=pred["predicted_label"],
                confidence_score=pred["confidence_score"],
                logits=pred["logits"],
                predictions={
                    "predicted_label": pred["predicted_label"],
                    "confidence_score": pred["confidence_score"],
                    "preprocessing_method": pred["preprocessing_method"],
                    "timestamp": pred["timestamp"],
                    "clinical_validity": "not_clinically_validated"
                },
                engine_type=engine_type,
                preprocessing_config={"clahe": req.clahe},
                latency_ms=pred["latency_ms"],
                status="completed"
            )

            # Invoke prototype explainability overlay generator
            try:
                from ml_service.explain import ExplainabilityGenerator
                explainer = ExplainabilityGenerator(upload_dir=str(UPLOADS_DIR))
                exp_res = explainer.generate_heatmap(
                    image_id=image.id,
                    project_id=project.id,
                    original_path=image.storage_path,
                    filename=image.original_filename,
                    prediction_label=pred["predicted_label"]
                )

                if exp_res.get("success"):
                    db_res.heatmap_path = exp_res["heatmap_path"]
                    db_res.heatmap_url = exp_res["heatmap_url"]
                    db_res.explainability_method = exp_res["explainability_method"]
                    db_res.explainability_version = exp_res["explainability_version"]
                    db_res.heatmap_generated_at = exp_res["heatmap_generated_at"]
            except Exception as exp_err:
                print(f"Explainability overlay generation failed for image {image.id}: {exp_err}")

            db.add(db_res)
            results.append(db_res)


            # Accumulate metrics
            completed_count += 1
            total_confidence += pred["confidence_score"]
            label_distribution[pred["predicted_label"]] = label_distribution.get(pred["predicted_label"], 0) + 1

        except Exception as e:
            failed_count += 1
            print(f"Prediction failed for image {image.id}: {str(e)}")
            db_fail = models.InferenceResult(
                experiment_id=experiment.id,
                image_id=image.id,
                model_id=model_id,
                model_name=experiment.model_name,
                model_version=experiment.model_version,
                prediction_label="Error",
                confidence_score=0.0,
                logits={},
                predictions={"error": str(e)},
                engine_type="pytorch_prototype" if has_pytorch_engine else "mock_fallback",
                preprocessing_config={"clahe": req.clahe},
                latency_ms=0,
                status="failed"
            )
            db.add(db_fail)
            results.append(db_fail)

    # Transition experiment status based on success rates
    if completed_count > 0:
        experiment.status = "completed"
    else:
        experiment.status = "failed"

    db.commit()

    # Refresh items to bind database parameters (like IDs and timestamps)
    for r in results:
        db.refresh(r)

    # 7. Generate response summary details
    avg_conf = round(total_confidence / completed_count, 4) if completed_count > 0 else 0.0
    summary = schemas.BatchInferenceSummary(
        total_images=len(req.image_ids),
        completed=completed_count,
        failed=failed_count,
        average_confidence=avg_conf,
        label_distribution=label_distribution
    )

    # 8. Log run audit action RUN_INFERENCE
    log_audit(
        db=db,
        user_id=current_user.id,
        action="RUN_INFERENCE",
        entity_type="experiments",
        entity_id=experiment.id,
        details={
            "experiment_id": experiment.id,
            "model_id": model_id,
            "image_count": len(req.image_ids),
            "completed": completed_count,
            "failed": failed_count
        }
    )

    return schemas.BatchInferenceResponse(
        summary=summary,
        results=results
    )


@app.get("/api/v1/inference/{inference_id}/explain", response_model=schemas.ExplainabilityResponse)
def get_inference_explainability(
    inference_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Retrieves prototype explainability details and disclaimers for a completed validation run.
    """
    # 1. Fetch inference result
    result = db.query(models.InferenceResult).filter(models.InferenceResult.id == inference_id).first()
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inference result not found")

    # 2. Verify authorization (verify ownership of project associated with the experiment)
    experiment = db.query(models.Experiment).filter(models.Experiment.id == result.experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated experiment not found")
        
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project or (project.owner_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access explainability overlays for this project")

    # 3. Handle cases where heatmap was skipped (e.g. DICOM or failed run)
    if not result.heatmap_url:
        image = db.query(models.UploadedImage).filter(models.UploadedImage.id == result.image_id).first()
        is_dcm = image.file_extension == "dcm" if image else False
        if is_dcm:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="DICOM files not supported for prototype explainability overlay."
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Explainability overlay not generated for this validation run."
        )

    # 4. Generate original image public URL
    image = db.query(models.UploadedImage).filter(models.UploadedImage.id == result.image_id).first()
    original_url = image.public_url if image else ""

    # 5. Log audit action VIEW_EXPLAINABILITY
    log_audit(
        db=db,
        user_id=current_user.id,
        action="VIEW_EXPLAINABILITY",
        entity_type="inference_results",
        entity_id=result.id,
        details={
            "inference_id": result.id,
            "experiment_id": experiment.id,
            "project_id": project.id,
            "explainability_method": result.explainability_method
        }
    )

    return schemas.ExplainabilityResponse(
        inference_id=result.id,
        original_image_url=original_url,
        heatmap_url=result.heatmap_url,
        explainability_method=result.explainability_method,
        explainability_version=result.explainability_version,
        explanation="This prototype visualization highlights regions selected by a deterministic research overlay method.",
        clinical_disclaimer="This is for research interpretation only, not clinical decision-making. The current visualization is not a clinically validated Grad-CAM output.",
        heatmap_generated_at=result.heatmap_generated_at
    )


# CSV Injection helper to escape text values beginning with =, +, -, @
def sanitize_csv_cell(value: Any) -> str:
    cell_str = str(value)
    if cell_str and cell_str[0] in ('=', '+', '-', '@'):
        return f"'{cell_str}"
    return cell_str


@app.get("/api/v1/experiments/{experiment_id}/export/csv")
def export_experiment_csv(
    experiment_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Exports experiment validation predictions into a protected CSV document.
    """
    import csv
    import io
    from fastapi.responses import StreamingResponse

    # 1. Fetch experiment configurations
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    # 2. Check authorization
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project or (project.owner_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to export data for this project")

    # 3. Pull inference runs
    results = db.query(models.InferenceResult).filter(models.InferenceResult.experiment_id == experiment.id).all()
    
    # 4. Stream CSV generation
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write Headers
    writer.writerow([
        "Project Name", "Dataset ID", "Image Original Filename", "Model Name", "Model Version",
        "Predicted Label", "Confidence Score", "Engine Type", "Preprocessing CLAHE", 
        "Latency (ms)", "Clinical Validity", "Inference Generated At"
    ])
    
    for r in results:
        # Get associated image filename
        img = db.query(models.UploadedImage).filter(models.UploadedImage.id == r.image_id).first()
        filename = img.original_filename if img else "Unknown"
        dataset_id = img.dataset_id if img else "Unknown"
        
        clahe_enabled = r.preprocessing_config.get("clahe", False) if r.preprocessing_config else False
        
        writer.writerow([
            sanitize_csv_cell(project.name),
            sanitize_csv_cell(dataset_id),
            sanitize_csv_cell(filename),
            sanitize_csv_cell(r.model_name),
            sanitize_csv_cell(r.model_version),
            sanitize_csv_cell(r.prediction_label),
            sanitize_csv_cell(r.confidence_score),
            sanitize_csv_cell(r.engine_type),
            sanitize_csv_cell(clahe_enabled),
            sanitize_csv_cell(r.latency_ms),
            sanitize_csv_cell(r.predictions.get("clinical_validity", "not_clinically_validated")),
            sanitize_csv_cell(r.created_at)
        ])
    
    output.seek(0)
    
    # 5. Log audit action EXPORT_CSV
    log_audit(
        db=db,
        user_id=current_user.id,
        action="EXPORT_CSV",
        entity_type="experiments",
        entity_id=experiment.id,
        details={
            "experiment_id": experiment.id,
            "project_id": project.id,
            "result_count": len(results),
            "export_type": "csv"
        }
    )
    
    filename_clean = f"experiment_{experiment.id}_report.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename_clean}"}
    )


@app.get("/api/v1/experiments/{experiment_id}/export/pdf")
def export_experiment_pdf(
    experiment_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Compiles a clean and structured academic PDF summary document containing disclaimers.
    """
    import io
    from fastapi import Response
    from fastapi.responses import StreamingResponse
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    # 1. Fetch experiment configuration
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not experiment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")

    # 2. Check authorization
    project = db.query(models.ResearchProject).filter(models.ResearchProject.id == experiment.project_id).first()
    if not project or (project.owner_id != current_user.id and current_user.role != "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to export data for this project")

    # 3. Pull inference runs
    results = db.query(models.InferenceResult).filter(models.InferenceResult.experiment_id == experiment.id).all()
    
    # 4. Construct PDF document
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=12
    )
    
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=6,
        spaceBefore=12
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        textColor=colors.HexColor('#334155'),
        spaceAfter=4
    )
    
    disclaimer_title_style = ParagraphStyle(
        'DisclaimerTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=colors.HexColor('#78350f'),
        spaceAfter=2
    )
    
    disclaimer_body_style = ParagraphStyle(
        'DisclaimerBody',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        textColor=colors.HexColor('#78350f'),
        spaceAfter=2
    )

    story = []
    
    # Title
    story.append(Paragraph("MedResearchOps Experiment Validation Report", title_style))
    story.append(Paragraph(f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", body_style))
    story.append(Spacer(1, 10))
    
    # Metadata block
    story.append(Paragraph("Research Context & Configurations", h2_style))
    story.append(Paragraph(f"<b>Project Name:</b> {project.name}", body_style))
    story.append(Paragraph(f"<b>Experiment Configuration:</b> {experiment.name} ({experiment.id})", body_style))
    story.append(Paragraph(f"<b>Target Modality / Body Part:</b> {project.modality.upper()} / {project.body_part}", body_style))
    story.append(Paragraph(f"<b>Model ID / Version:</b> {experiment.model_name} ({experiment.model_version})", body_style))
    
    # Check if empty results
    if not results:
        story.append(Spacer(1, 15))
        story.append(Paragraph("<b>No inference runs completed yet for this experiment.</b>", body_style))
    else:
        # Preprocessing info (extract from first result)
        first_r = results[0]
        clahe_used = first_r.preprocessing_config.get("clahe", False) if first_r.preprocessing_config else False
        prep_method = "Resize (224x224) + Grayscale-to-RGB + ImageNet Norm" + (" + CLAHE Contrast" if clahe_used else "")
        story.append(Paragraph(f"<b>Preprocessing Configuration:</b> {prep_method}", body_style))
        story.append(Spacer(1, 15))
        
        # Results table
        story.append(Paragraph("Batch Predictions Grid", h2_style))
        
        # Table data construction
        table_data = [[
            Paragraph("<b>Scan Filename</b>", body_style),
            Paragraph("<b>Predicted Class</b>", body_style),
            Paragraph("<b>Confidence</b>", body_style),
            Paragraph("<b>Engine</b>", body_style),
            Paragraph("<b>Latency</b>", body_style)
        ]]
        
        for r in results:
            img = db.query(models.UploadedImage).filter(models.UploadedImage.id == r.image_id).first()
            fname = img.original_filename if img else "Unknown"
            
            table_data.append([
                Paragraph(fname, body_style),
                Paragraph(r.prediction_label, body_style),
                Paragraph(f"{round(r.confidence_score * 100, 1)}%", body_style),
                Paragraph(r.engine_type, body_style),
                Paragraph(f"{r.latency_ms}ms", body_style)
            ])
            
        t = Table(table_data, colWidths=[200, 110, 70, 90, 60])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        story.append(t)
    
    # Disclaimer Box
    story.append(Spacer(1, 20))
    story.append(Paragraph("<b>Clinical Validation Disclaimers:</b>", disclaimer_title_style))
    story.append(Paragraph("1. This report is generated automatically for workflow validation inside the MedResearchOps clinical prototype environment.", disclaimer_body_style))
    story.append(Paragraph("2. The predictions, labels, and heatmaps contained herein are for research interpretation only, not clinical decision-making.", disclaimer_body_style))
    story.append(Paragraph("3. None of the referenced models or results have been clinically validated or approved for patient diagnosis.", disclaimer_body_style))
    
    # Build Document
    doc.build(story)
    
    # 5. Log audit action EXPORT_PDF
    log_audit(
        db=db,
        user_id=current_user.id,
        action="EXPORT_PDF",
        entity_type="experiments",
        entity_id=experiment.id,
        details={
            "experiment_id": experiment.id,
            "project_id": project.id,
            "result_count": len(results),
            "export_type": "pdf"
        }
    )
    
    buffer.seek(0)
    filename_clean = f"experiment_{experiment.id}_report.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename_clean}"}
    )





