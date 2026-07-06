import os
import cv2
import numpy as np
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

# Import our new ML service explainability modules
from ml_service.explain import ExplainabilityGenerator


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
    # Re-assert this module's DB override so cross-module import order can't
    # leave a different engine (whose file was dropped) active.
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
        image_count=2,
        created_by="u1"
    )
    db.add(d1)
    db.commit()
    
    # PNG Image
    img1 = models.UploadedImage(
        id="img1",
        dataset_id="d1",
        original_filename="cxr_normal.png",
        stored_filename="cxr_normal_stored.png",
        file_extension="png",
        mime_type="image/png",
        file_size_bytes=100,
        storage_path="./cxr_normal.png",
        public_url="http://localhost:8000/static/uploads/p1/cxr_normal.png",
        checksum_sha256="abc123sha",
        is_dicom=False,
        thumbnail_path="http://localhost:8000/static/uploads/p1/cxr_normal.png",
        preview_available=True,
        anonymization_status="completed",
        processing_status="completed",
        uploaded_by="u1"
    )
    # DICOM Image
    img2 = models.UploadedImage(
        id="img2",
        dataset_id="d1",
        original_filename="cxr_scan.dcm",
        stored_filename="cxr_scan_stored.dcm",
        file_extension="dcm",
        mime_type="application/dicom",
        file_size_bytes=200,
        storage_path="./cxr_scan.dcm",
        public_url="http://localhost:8000/static/uploads/p1/cxr_scan.dcm",
        checksum_sha256="def456sha",
        is_dicom=True,
        thumbnail_path=None,
        preview_available=False,
        anonymization_status="pending",
        processing_status="pending",
        uploaded_by="u1"
    )
    db.add(img1)
    db.add(img2)
    db.commit()
    
    # 4. Seed experiment under p1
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
    db.add(exp1)
    db.commit()
    db.close()
    
    # Create physical dummy PNG file for testing
    dummy_img = np.zeros((100, 100, 3), dtype=np.uint8)
    cv2.imwrite("./cxr_normal.png", dummy_img)
    
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_medops.db"):
        try:
            os.remove("./test_medops.db")
        except Exception:
            pass
    if os.path.exists("./cxr_normal.png"):
        try:
            os.remove("./cxr_normal.png")
        except Exception:
            pass


def get_auth_headers(email: str):
    db = TestingSessionLocal()
    try:
        return _get_auth_headers(db, email)
    finally:
        db.close()


# --- Unit Tests ---

def test_explainability_generator_png():
    generator = ExplainabilityGenerator(upload_dir="./test_uploads")
    res = generator.generate_heatmap(
        image_id="img1",
        project_id="p1",
        original_path="./cxr_normal.png",
        filename="cxr_normal.png",
        prediction_label="Normal"
    )
    
    assert res["success"] is True
    assert "heatmap_path" in res
    assert "heatmap_url" in res
    
    # Verify file is physically written to disk
    dest = res["heatmap_path"]
    assert os.path.exists(dest) is True
    
    # Clean up test directories
    if os.path.exists(dest):
        os.remove(dest)
        try:
            os.rmdir(os.path.dirname(dest))
            os.rmdir(os.path.dirname(os.path.dirname(dest)))
            os.rmdir(os.path.dirname(os.path.dirname(os.path.dirname(dest))))
        except Exception:
            pass


def test_explainability_generator_dicom_rejection():
    generator = ExplainabilityGenerator(upload_dir="./test_uploads")
    res = generator.generate_heatmap(
        image_id="img2",
        project_id="p1",
        original_path="./cxr_scan.dcm",
        filename="cxr_scan.dcm",
        prediction_label="Normal"
    )
    
    assert res["success"] is False
    assert "not supported" in res["error"]


def test_explainability_endpoint_authorization_and_audit():
    # 1. Run inference to generate db_res entry with a heatmap
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": ["img1"],
        "clahe": False,
        "test_mode": True
    }
    
    run_res = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    assert run_res.status_code == 200
    run_data = run_res.json()
    inf_id = run_data["results"][0]["id"]
    
    # 2. Test explainability retrieval endpoint with AUTHORIZED user
    explain_res = client.get(f"/api/v1/inference/{inf_id}/explain", headers=headers)
    assert explain_res.status_code == 200
    explain_data = explain_res.json()
    
    assert explain_data["inference_id"] == inf_id
    assert "highlights regions" in explain_data["explanation"]
    assert "not a clinically validated" in explain_data["clinical_disclaimer"]
    
    # Verify audit log was created for VIEW_EXPLAINABILITY
    db = TestingSessionLocal()
    audit = db.query(models.AuditLog).filter(models.AuditLog.action == "VIEW_EXPLAINABILITY").first()
    assert audit is not None
    assert audit.user_id == "u1"
    
    # 3. Test explainability retrieval endpoint with UNAUTHORIZED user
    rogue_headers = get_auth_headers("unauthorized@medops.ai")
    failed_res = client.get(f"/api/v1/inference/{inf_id}/explain", headers=rogue_headers)
    assert failed_res.status_code == 403
