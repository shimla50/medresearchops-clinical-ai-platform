import os
import pytest
import sys
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup test environment variables before importing app
os.environ["DATABASE_URL"] = "sqlite:///./test_medops.db"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEMO_USERS"] = "false"
os.environ["JWT_SECRET"] = "test-jwt-secret-for-pytest"

# Add project root to sys.path for ml_service imports
root_path = Path(__file__).resolve().parent.parent.parent
if str(root_path) not in sys.path:
    sys.path.append(str(root_path))

from app.main import app, get_db

from app.database import Base
from app import models
from app.auth import hash_password
from tests.helpers import get_auth_headers as _get_auth_headers

# Configure test database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_medops.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # 1. Seed test users
    u1 = models.User(
        id="u1",
        email="researcher@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Sarah Chen",
        role="researcher"
    )
    u2 = models.User(
        id="u2",
        email="unauthorized@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Dr. Rogue",
        role="researcher"
    )
    db.add(u1)
    db.add(u2)
    db.commit()
    
    # 2. Seed test project
    p1 = models.ResearchProject(
        id="p1",
        name="Chest X-Ray Experiment",
        description="Chest path verification",
        modality="xray",
        body_part="Chest",
        owner_id="u1"
    )
    db.add(p1)
    db.commit()
    
    # 3. Seed dataset and images under p1
    d1 = models.Dataset(
        id="d1",
        project_id="p1",
        name="TestDataset",
        image_count=1,
        created_by="u1"
    )
    db.add(d1)
    db.commit()
    
    # PNG Image
    img1 = models.UploadedImage(
        id="img1",
        dataset_id="d1",
        original_filename="=cxr_injection.png",  # Test CSV injection protection (starts with =)
        stored_filename="cxr_injection_stored.png",
        file_extension="png",
        mime_type="image/png",
        file_size_bytes=100,
        storage_path="./cxr_injection.png",
        public_url="http://localhost:8000/static/uploads/p1/cxr_injection.png",
        checksum_sha256="abc123sha",
        is_dicom=False,
        thumbnail_path=None,
        preview_available=True,
        anonymization_status="completed",
        processing_status="completed",
        uploaded_by="u1"
    )
    db.add(img1)
    db.commit()
    
    # 4. Seed experiments under p1
    exp1 = models.Experiment(
        id="exp1",
        project_id="p1",
        name="CXR MobileNet Run",
        description="Evaluating MobileNetV3 model",
        model_name="MockBaseline-CXR",
        model_version="v0.5",
        status="created",
        created_by="u1"
    )
    exp_empty = models.Experiment(
        id="exp_empty",
        project_id="p1",
        name="Empty Run",
        description="No results in this experiment",
        model_name="MockBaseline-CXR",
        model_version="v0.5",
        status="created",
        created_by="u1"
    )
    db.add(exp1)
    db.add(exp_empty)
    db.commit()
    
    # 5. Seed inference result for exp1
    res1 = models.InferenceResult(
        id="res1",
        experiment_id="exp1",
        image_id="img1",
        model_id="m1",
        model_name="MockBaseline-CXR",
        model_version="v0.5",
        prediction_label="Normal",
        confidence_score=0.92,
        logits={"Normal": 0.92, "Pneumonia": 0.08},
        predictions={"clinical_validity": "not_clinically_validated"},
        engine_type="mock_fallback",
        preprocessing_config={"clahe": True},
        latency_ms=120,
        status="completed"
    )
    db.add(res1)
    db.commit()
    db.close()
    
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_medops.db"):
        try:
            os.remove("./test_medops.db")
        except Exception:
            pass


def get_auth_headers(email: str):
    db = TestingSessionLocal()
    try:
        return _get_auth_headers(db, email)
    finally:
        db.close()


# --- CSV Export Unit Tests ---

def test_export_csv_success():
    headers = get_auth_headers("researcher@medops.ai")
    response = client.get("/api/v1/experiments/exp1/export/csv", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    
    content = response.text
    # Verify headers exist
    assert "Project Name" in content
    assert "Confidence Score" in content
    assert "Preprocessing CLAHE" in content
    
    # Verify cell values & CSV injection protection (prepends single quote to values starting with =)
    assert "'=cxr_injection.png" in content
    assert "mock_fallback" in content

    # Verify audit log entry
    db = TestingSessionLocal()
    audit = db.query(models.AuditLog).filter(models.AuditLog.action == "EXPORT_CSV").first()
    assert audit is not None
    assert audit.user_id == "u1"
    assert audit.details["result_count"] == 1
    db.close()


def test_export_csv_unauthorized_rejection():
    rogue_headers = get_auth_headers("unauthorized@medops.ai")
    response = client.get("/api/v1/experiments/exp1/export/csv", headers=rogue_headers)
    assert response.status_code == 403


# --- PDF Export Unit Tests ---

def test_export_pdf_success():
    headers = get_auth_headers("researcher@medops.ai")
    response = client.get("/api/v1/experiments/exp1/export/pdf", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    
    # PDF stream is binary
    assert len(response.content) > 0

    # Verify audit log entry
    db = TestingSessionLocal()
    audit = db.query(models.AuditLog).filter(models.AuditLog.action == "EXPORT_PDF").first()
    assert audit is not None
    assert audit.user_id == "u1"
    assert audit.details["result_count"] == 1
    db.close()


def test_export_pdf_empty_results():
    headers = get_auth_headers("researcher@medops.ai")
    response = client.get("/api/v1/experiments/exp_empty/export/pdf", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    
    # Check that audit log has result_count = 0
    db = TestingSessionLocal()
    audit = db.query(models.AuditLog).filter(
        models.AuditLog.action == "EXPORT_PDF",
        models.AuditLog.entity_id == "exp_empty"
    ).first()
    assert audit is not None
    assert audit.details["result_count"] == 0
    db.close()


def test_export_pdf_unauthorized_rejection():
    rogue_headers = get_auth_headers("unauthorized@medops.ai")
    response = client.get("/api/v1/experiments/exp1/export/pdf", headers=rogue_headers)
    assert response.status_code == 403
