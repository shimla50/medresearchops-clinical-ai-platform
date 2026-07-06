import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["DATABASE_URL"] = "sqlite:///./test_dashboard.db"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEMO_USERS"] = "false"
os.environ["JWT_SECRET"] = "test-jwt-secret-for-pytest"

from app.main import app, get_db
from app.database import Base
from app import models
from app.auth import hash_password
from tests.helpers import get_auth_headers as _get_auth_headers

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_dashboard.db"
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

    u1 = models.User(
        id="u1",
        email="researcher@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Sarah Chen",
        role="researcher",
    )
    u2 = models.User(
        id="u2",
        email="radiologist@medops.ai",
        password_hash=hash_password("password123"),
        full_name="James Carter",
        role="radiologist",
    )
    admin = models.User(
        id="admin1",
        email="admin@medops.ai",
        password_hash=hash_password("password123"),
        full_name="Platform Admin",
        role="admin",
    )
    db.add(u1)
    db.add(u2)
    db.add(admin)
    db.commit()

    p1 = models.ResearchProject(
        id="p1",
        name="Chest X-Ray Experiment",
        description="u1 project",
        modality="xray",
        body_part="Chest",
        owner_id="u1",
    )
    p2 = models.ResearchProject(
        id="p2",
        name="Brain MRI Experiment",
        description="u2 project",
        modality="mri",
        body_part="Brain",
        owner_id="u2",
    )
    db.add(p1)
    db.add(p2)
    db.commit()

    d1 = models.Dataset(
        id="d1",
        project_id="p1",
        name="U1 Dataset",
        image_count=1,
        created_by="u1",
    )
    d2 = models.Dataset(
        id="d2",
        project_id="p2",
        name="U2 Dataset",
        image_count=0,
        created_by="u2",
    )
    db.add(d1)
    db.add(d2)
    db.commit()

    img1 = models.UploadedImage(
        id="img1",
        dataset_id="d1",
        original_filename="cxr.png",
        stored_filename="cxr_stored.png",
        file_extension="png",
        mime_type="image/png",
        file_size_bytes=1000,
        storage_path="./cxr.png",
        public_url="http://localhost:8000/static/uploads/p1/cxr.png",
        checksum_sha256="abc123",
        is_dicom=False,
        preview_available=True,
        anonymization_status="completed",
        processing_status="completed",
        uploaded_by="u1",
    )
    db.add(img1)
    db.commit()

    exp1 = models.Experiment(
        id="exp1",
        project_id="p1",
        name="CXR Run",
        model_name="ResNet50-CXR",
        model_version="v1.0",
        status="completed",
        created_by="u1",
    )
    db.add(exp1)
    db.commit()

    ir1 = models.InferenceResult(
        id="ir1",
        experiment_id="exp1",
        image_id="img1",
        model_name="ResNet50-CXR",
        model_version="v1.0",
        prediction_label="Normal",
        confidence_score=0.91,
        predictions={"Normal": 0.91, "Pneumonia": 0.09},
        latency_ms=120,
        status="completed",
    )
    db.add(ir1)
    db.commit()
    db.close()

    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_dashboard.db"):
        try:
            os.remove("./test_dashboard.db")
        except Exception:
            pass


def get_auth_headers(email: str):
    db = TestingSessionLocal()
    try:
        return _get_auth_headers(db, email)
    finally:
        db.close()


def test_list_datasets_scoped_to_owner():
    u1_headers = get_auth_headers("researcher@medops.ai")
    u2_headers = get_auth_headers("radiologist@medops.ai")

    u1_res = client.get("/api/v1/datasets", headers=u1_headers)
    assert u1_res.status_code == 200
    assert len(u1_res.json()) == 1
    assert u1_res.json()[0]["id"] == "d1"

    u2_res = client.get("/api/v1/datasets", headers=u2_headers)
    assert u2_res.status_code == 200
    assert len(u2_res.json()) == 1
    assert u2_res.json()[0]["id"] == "d2"


def test_list_inference_runs_scoped_to_owner():
    u1_headers = get_auth_headers("researcher@medops.ai")
    u2_headers = get_auth_headers("radiologist@medops.ai")

    u1_res = client.get("/api/v1/inference/runs", headers=u1_headers)
    assert u1_res.status_code == 200
    assert len(u1_res.json()) == 1
    assert u1_res.json()[0]["id"] == "ir1"

    u2_res = client.get("/api/v1/inference/runs", headers=u2_headers)
    assert u2_res.status_code == 200
    assert u2_res.json() == []


def test_dashboard_stats_for_normal_user():
    headers = get_auth_headers("researcher@medops.ai")
    res = client.get("/api/v1/dashboard/stats", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["total_projects"] == 1
    assert data["total_datasets"] == 1
    assert data["total_uploaded_images"] == 1
    assert data["total_experiments"] == 1
    assert data["total_inference_results"] == 1
    assert len(data["recent_inference_results"]) == 1
    assert data["recent_inference_results"][0]["model_name"] == "ResNet50-CXR"


def test_dashboard_stats_other_user_isolated():
    headers = get_auth_headers("radiologist@medops.ai")
    res = client.get("/api/v1/dashboard/stats", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["total_projects"] == 1
    assert data["total_datasets"] == 1
    assert data["total_uploaded_images"] == 0
    assert data["total_experiments"] == 0
    assert data["total_inference_results"] == 0
    assert data["recent_inference_results"] == []


def test_dashboard_stats_admin_sees_all():
    headers = get_auth_headers("admin@medops.ai")
    res = client.get("/api/v1/dashboard/stats", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["total_projects"] == 2
    assert data["total_datasets"] == 2
    assert data["total_uploaded_images"] == 1
    assert data["total_experiments"] == 1
    assert data["total_inference_results"] == 1
