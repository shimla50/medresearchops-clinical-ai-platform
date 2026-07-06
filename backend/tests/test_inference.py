import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Setup test environment variables before importing app
os.environ["DATABASE_URL"] = "sqlite:///./test_medops.db"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEMO_USERS"] = "false"
os.environ["JWT_SECRET"] = "test-jwt-secret-for-pytest"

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
        email="radiologist@medops.ai",
        password_hash=hash_password("password123"),
        full_name="James Carter",
        role="radiologist"
    )
    u3 = models.User(
        id="u3",
        email="admin@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Site Admin",
        role="admin"
    )
    db.add(u1)
    db.add(u2)
    db.add(u3)
    db.commit()
    
    # 2. Seed mock models
    m1 = models.AIModel(
        id="m1",
        display_name="ResNet50-CXR",
        version="v1.0",
        modality="xray",
        labels=["Normal", "Pneumonia"],
        status="active"
    )
    m2 = models.AIModel(
        id="m2",
        display_name="DenseNet121-CXR",
        version="v1.2",
        modality="xray",
        labels=["Normal", "Pneumonia"],
        status="active"
    )
    db.add(m1)
    db.add(m2)
    db.commit()
    
    # 3. Seed test projects (u1 owns p1, u2 owns p2)
    p1 = models.ResearchProject(
        id="p1",
        name="Chest X-Ray Experiment",
        description="Chest path verification",
        modality="xray",
        body_part="Chest",
        owner_id="u1"
    )
    p2 = models.ResearchProject(
        id="p2",
        name="Brain MRI Experiment",
        description="Brain tumor segmentation",
        modality="mri",
        body_part="Brain",
        owner_id="u2"
    )
    db.add(p1)
    db.add(p2)
    db.commit()
    
    # 4. Seed dataset and images under p1 (u1 owns p1)
    d1 = models.Dataset(
        id="d1",
        project_id="p1",
        name="TestDataset",
        image_count=2,
        created_by="u1"
    )
    db.add(d1)
    db.commit()
    
    img1 = models.UploadedImage(
        id="img1",
        dataset_id="d1",
        original_filename="cxr_normal.png",
        stored_filename="cxr_normal_stored.png",
        file_extension="png",
        mime_type="image/png",
        file_size_bytes=1000,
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
    img2 = models.UploadedImage(
        id="img2",
        dataset_id="d1",
        original_filename="cxr_pneumonia.png",
        stored_filename="cxr_pneumonia_stored.png",
        file_extension="png",
        mime_type="image/png",
        file_size_bytes=1020,
        storage_path="./cxr_pneumonia.png",
        public_url="http://localhost:8000/static/uploads/p1/cxr_pneumonia.png",
        checksum_sha256="def456sha",
        is_dicom=False,
        thumbnail_path="http://localhost:8000/static/uploads/p1/cxr_pneumonia.png",
        preview_available=True,
        anonymization_status="completed",
        processing_status="completed",
        uploaded_by="u1"
    )
    db.add(img1)
    db.add(img2)
    db.commit()
    
    # 5. Seed experiment under p1 (u1 owns p1)
    exp1 = models.Experiment(
        id="exp1",
        project_id="p1",
        name="CXR Evaluation Run",
        description="Evaluating ResNet50 model",
        model_name="ResNet50-CXR",
        model_version="v1.0",
        status="created",
        created_by="u1"
    )
    db.add(exp1)
    db.commit()
    db.close()
    
    yield
    Base.metadata.drop_all(bind=engine)
    import os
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


# --- Test Cases ---

def test_list_models():
    headers = get_auth_headers("researcher@medops.ai")
    response = client.get("/api/v1/models", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["display_name"] == "ResNet50-CXR"
    assert data[1]["display_name"] == "DenseNet121-CXR"


def test_run_inference_success():
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": ["img1", "img2"],
        "test_mode": True
    }
    
    response = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert "summary" in data
    assert "results" in data
    
    summary = data["summary"]
    assert summary["total_images"] == 2
    assert summary["completed"] == 2
    assert summary["failed"] == 0
    assert summary["average_confidence"] > 0.0
    assert "Normal" in summary["label_distribution"] or "Pneumonia" in summary["label_distribution"]
    
    results = data["results"]
    assert len(results) == 2
    assert results[0]["image_id"] == "img1"
    assert results[0]["model_name"] == "ResNet50-CXR"
    assert results[0]["prediction_label"] in ["Normal", "Pneumonia"]
    assert "Normal" in results[0]["logits"]
    
    # Check experiment status transition in database
    db = TestingSessionLocal()
    exp = db.query(models.Experiment).filter(models.Experiment.id == "exp1").first()
    assert exp.status == "completed"
    db.close()


def test_run_inference_empty_batch_rejection():
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": [],
        "test_mode": True
    }
    response = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    assert response.status_code == 400
    assert "at least one image ID" in response.json()["detail"]


def test_run_inference_unauthorized_rejection():
    # User u2 (radiologist@medops.ai) tries to run inference for exp1 (owned by researcher u1)
    headers = get_auth_headers("radiologist@medops.ai")
    payload = {
        "image_ids": ["img1"],
        "test_mode": True
    }
    response = client.post("/api/v1/experiments/exp1/run", headers=headers, json=payload)
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]


def test_run_inference_missing_experiment_rejection():
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "image_ids": ["img1"],
        "test_mode": True
    }
    response = client.post("/api/v1/experiments/non_existent_exp/run", headers=headers, json=payload)
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


def test_inference_runs_include_image_id_and_prediction():
    # Run inference, then confirm the runs listing exposes the fields the frontend maps on.
    headers = get_auth_headers("researcher@medops.ai")
    run = client.post(
        "/api/v1/experiments/exp1/run",
        headers=headers,
        json={"image_ids": ["img1", "img2"], "test_mode": True},
    )
    assert run.status_code == 200

    listing = client.get("/api/v1/inference/runs?project_id=p1", headers=headers)
    assert listing.status_code == 200
    runs = listing.json()
    assert len(runs) == 2
    entry = runs[0]
    for key in ("image_id", "prediction_label", "confidence_score", "engine_type", "model_name"):
        assert key in entry
    assert entry["image_id"] in ["img1", "img2"]
    assert entry["prediction_label"] in ["Normal", "Pneumonia"]


def test_get_project_images_forbidden_for_non_owner():
    # u2 (radiologist) cannot list images belonging to u1's project p1.
    headers = get_auth_headers("radiologist@medops.ai")
    response = client.get("/api/v1/projects/p1/images", headers=headers)
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]


def test_admin_can_run_inference_on_any_project():
    # Admin role may run analysis on a project it does not own.
    headers = get_auth_headers("admin@medops.ai")
    response = client.post(
        "/api/v1/experiments/exp1/run",
        headers=headers,
        json={"image_ids": ["img1"], "test_mode": True},
    )
    assert response.status_code == 200
    assert response.json()["summary"]["completed"] == 1


def test_admin_can_list_any_project_images():
    headers = get_auth_headers("admin@medops.ai")
    response = client.get("/api/v1/projects/p1/images", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


# --- Experiment CRUD authorization ---

def test_create_experiment_from_body_project_id():
    # Frontend posts project_id inside the JSON body (not as a query param).
    headers = get_auth_headers("researcher@medops.ai")
    payload = {
        "project_id": "p1",
        "name": "New Run",
        "description": "desc",
        "model_name": "ResNet50-CXR",
        "model_version": "v1.0",
    }
    response = client.post("/api/v1/experiments", headers=headers, json=payload)
    assert response.status_code == 201
    assert response.json()["project_id"] == "p1"


def test_create_experiment_forbidden_for_non_owner():
    headers = get_auth_headers("radiologist@medops.ai")  # u2 does not own p1
    payload = {
        "project_id": "p1",
        "name": "Sneaky Run",
        "description": "desc",
        "model_name": "ResNet50-CXR",
        "model_version": "v1.0",
    }
    response = client.post("/api/v1/experiments", headers=headers, json=payload)
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]


def test_get_experiment_forbidden_for_non_owner():
    headers = get_auth_headers("radiologist@medops.ai")
    response = client.get("/api/v1/experiments/exp1", headers=headers)
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]


def test_update_experiment_forbidden_for_non_owner():
    headers = get_auth_headers("radiologist@medops.ai")
    response = client.put(
        "/api/v1/experiments/exp1",
        headers=headers,
        json={"name": "Hijacked"},
    )
    assert response.status_code == 403


def test_delete_experiment_forbidden_for_non_owner():
    headers = get_auth_headers("radiologist@medops.ai")
    response = client.delete("/api/v1/experiments/exp1", headers=headers)
    assert response.status_code == 403


def test_owner_can_get_and_admin_can_get_experiment():
    owner = get_auth_headers("researcher@medops.ai")
    admin = get_auth_headers("admin@medops.ai")
    assert client.get("/api/v1/experiments/exp1", headers=owner).status_code == 200
    assert client.get("/api/v1/experiments/exp1", headers=admin).status_code == 200


def test_list_experiments_scoped_to_owner():
    u1 = get_auth_headers("researcher@medops.ai")
    u2 = get_auth_headers("radiologist@medops.ai")
    res_u1 = client.get("/api/v1/experiments", headers=u1)
    assert res_u1.status_code == 200
    assert all(e["project_id"] == "p1" for e in res_u1.json())
    res_u2 = client.get("/api/v1/experiments", headers=u2)
    assert res_u2.status_code == 200
    assert res_u2.json() == []
