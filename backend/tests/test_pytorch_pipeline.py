import io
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

# Import our new ML service modules
try:
    import torch
    from ml_service.preprocessor import MedicalImagePreprocessor
    from ml_service.predictor import PyTorchInferencePipeline
    HAS_PYTORCH_LIBS = True
except (ImportError, OSError):
    HAS_PYTORCH_LIBS = False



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
    
    # 1. Seed test user
    u1 = models.User(
        id="u1",
        email="researcher@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Sarah Chen",
        role="researcher"
    )
    db.add(u1)
    db.commit()
    
    # 2. Seed AI models
    m1 = models.AIModel(
        id="m1",
        display_name="MobileNetV3-Small",
        version="v1.0",
        modality="xray",
        labels=["Normal", "Pneumonia", "Tuberculosis", "Other Pathology"],
        status="active",
        framework="pytorch",
        trained_on="ImageNet-1K",
        clinical_validity="not_clinically_validated",
        input_size="224x224",
        supports_clahe=True
    )
    db.add(m1)
    db.commit()
    
    # 3. Seed test project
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
    
    # 4. Seed dataset and images under p1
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
    
    # 5. Seed experiment under p1
    exp1 = models.Experiment(
        id="exp1",
        project_id="p1",
        name="CXR MobileNet Run",
        description="Evaluating MobileNetV3 model",
        model_name="MobileNetV3-Small",
        model_version="v1.0",
        status="created",
        created_by="u1"
    )
    db.add(exp1)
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


# --- Preprocessing Pipeline Unit Tests ---

@pytest.mark.skipif(not HAS_PYTORCH_LIBS, reason="PyTorch/OpenCV not fully compiled in current environment")
def test_preprocessor_grayscale_conversion():
    # 1. Create mock single channel (grayscale) image
    gray_img = np.zeros((100, 100), dtype=np.uint8)
    _, encoded = cv2.imencode(".png", gray_img)
    raw_bytes = encoded.tobytes()
    
    # 2. Run preprocessing
    preprocessor = MedicalImagePreprocessor()
    tensor = preprocessor.preprocess(raw_bytes, clahe=False)
    
    # 3. Check shape: (batch_size=1, channels=3, height=224, width=224)
    assert tensor.shape == (1, 3, 224, 224)


@pytest.mark.skipif(not HAS_PYTORCH_LIBS, reason="PyTorch/OpenCV not fully compiled in current environment")
def test_preprocessor_clahe_contrast():
    # 1. Create grayscale image
    gray_img = np.zeros((100, 100), dtype=np.uint8)
    _, encoded = cv2.imencode(".png", gray_img)
    raw_bytes = encoded.tobytes()
    
    # 2. Run preprocessing with CLAHE enabled
    preprocessor = MedicalImagePreprocessor()
    tensor = preprocessor.preprocess(raw_bytes, clahe=True)
    
    assert tensor.shape == (1, 3, 224, 224)


# --- PyTorch Model Inference Pipeline Unit Tests ---

@pytest.mark.skipif(not HAS_PYTORCH_LIBS, reason="PyTorch not fully compiled in current environment")
def test_pytorch_inference_outputs():
    # 1. Create mock image bytes
    color_img = np.zeros((100, 100, 3), dtype=np.uint8)
    _, encoded = cv2.imencode(".png", color_img)
    raw_bytes = encoded.tobytes()
    
    # 2. Run prediction
    pipeline = PyTorchInferencePipeline(model_name="MobileNetV3-Small")
    res = pipeline.predict(raw_bytes, "test_file.png", clahe=False)
    
    # 3. Verify output dictionary fields
    assert res["predicted_label"] in ["Normal", "Pneumonia", "Tuberculosis", "Other Pathology"]
    assert res["confidence_score"] >= 0.65
    assert res["model_name"] == "MobileNetV3-Small"
    assert res["clinical_validity"] == "not_clinically_validated"
    assert res["engine_type"] == "pytorch_prototype"
    assert "logits" in res
    assert len(res["logits"]) == 4


# --- REST API Endpoint & Fallback Tests ---

def test_api_run_inference_dicom_rejection():
    # 1. Try running batch run on a DICOM file (.dcm)
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": ["img2"],  # img2 is DICOM
        "clahe": True,
        "test_mode": True
    }
    
    response = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    
    # If PyTorch engine is loaded, it should return completed:0, failed:1 with a controlled error message.
    # If Mock fallback is active, it runs successfully because mock fallback supports DICOM stubs.
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    summary = data["summary"]
    
    results = data["results"]
    assert len(results) == 1
    
    if results[0]["engine_type"] == "pytorch_prototype":
        assert summary["failed"] == 1
        assert "DICOM parsing" in results[0]["predictions"]["error"]
    else:
        assert summary["completed"] == 1
        assert results[0]["engine_type"] == "mock_fallback"


def test_api_run_inference_png_success():
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": ["img1"], # img1 is PNG
        "clahe": True,
        "test_mode": True
    }
    
    response = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    assert response.status_code == 200
    data = response.json()
    
    summary = data["summary"]
    assert summary["total_images"] == 1
    assert summary["completed"] == 1
    
    results = data["results"]
    assert len(results) == 1
    assert results[0]["image_id"] == "img1"
    assert results[0]["preprocessing_config"] == {"clahe": True}
    assert results[0]["engine_type"] in ["pytorch_prototype", "mock_fallback"]
