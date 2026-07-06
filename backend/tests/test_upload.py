import io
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

# Database override dependency helper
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
    # Scaffold tables fresh for every test run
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
        password_hash=hash_password("password456"),
        full_name="James Carter",
        role="radiologist"
    )
    db.add(u1)
    db.add(u2)
    db.commit()
    
    # 2. Seed test projects (u1 owns p1, u2 owns p2)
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
    db.close()
    
    yield
    Base.metadata.drop_all(bind=engine)
    # Clean up file-based test db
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


# --- Upload Test Cases ---

def test_upload_valid_png():
    # 1. Prepare small fake PNG payload
    file_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x01\x00"
    file_name = "chest_xray.png"
    
    headers = get_auth_headers("researcher@medops.ai")
    files = {"file": (file_name, io.BytesIO(file_content), "image/png")}
    
    # 2. Upload to p1 (owned by researcher u1)
    response = client.post("/api/v1/projects/p1/upload", headers=headers, files=files)
    
    assert response.status_code == 200
    data = response.json()
    assert data["original_filename"] == "chest_xray.png"
    assert data["file_extension"] == "png"
    assert data["mime_type"] == "image/png"
    assert data["is_dicom"] is False
    assert data["preview_available"] is True
    assert data["thumbnail_path"] is not None
    assert data["uploaded_by"] == "u1"
    assert "checksum_sha256" in data


def test_upload_valid_dicom_placeholder_behavior():
    # 1. Prepare mock DICOM data
    file_content = b"\x00" * 128 + b"DICM" + b"\x02\x00\x00\x00"
    file_name = "patient_scan.dcm"
    
    headers = get_auth_headers("researcher@medops.ai")
    files = {"file": (file_name, io.BytesIO(file_content), "application/dicom")}
    
    # 2. Upload to p1 (owned by researcher u1)
    response = client.post("/api/v1/projects/p1/upload", headers=headers, files=files)
    
    assert response.status_code == 200
    data = response.json()
    assert data["original_filename"] == "patient_scan.dcm"
    assert data["file_extension"] == "dcm"
    assert data["is_dicom"] is True
    assert data["preview_available"] is False
    assert data["thumbnail_path"] is None  # DICOM preview is not ready in Phase 3
    assert data["anonymization_status"] == "pending"


def test_upload_oversized_file_rejection():
    # 1. Create a large payload > 10MB (10.1 MB)
    large_content = b"\x00" * (10 * 1024 * 1024 + 100)
    file_name = "large_image.jpg"
    
    headers = get_auth_headers("researcher@medops.ai")
    files = {"file": (file_name, io.BytesIO(large_content), "image/jpeg")}
    
    # 2. Request upload
    response = client.post("/api/v1/projects/p1/upload", headers=headers, files=files)
    
    assert response.status_code == 400
    assert "exceeds" in response.json()["detail"]


def test_upload_unsupported_extension_rejection():
    # 1. Try uploading text file
    file_content = b"Patient reports severe chest pain. Diagnostic code 405."
    file_name = "clinical_report.txt"
    
    headers = get_auth_headers("researcher@medops.ai")
    files = {"file": (file_name, io.BytesIO(file_content), "text/plain")}
    
    # 2. Request upload
    response = client.post("/api/v1/projects/p1/upload", headers=headers, files=files)
    
    assert response.status_code == 400
    assert "Unsupported file format" in response.json()["detail"]


def test_upload_unauthorized_project_rejection():
    # 1. Researcher u1 tries to upload to p2 (owned by radiologist u2)
    file_content = b"\x89PNG\r\n"
    file_name = "test_image.png"
    
    headers = get_auth_headers("researcher@medops.ai")  # u1
    files = {"file": (file_name, io.BytesIO(file_content), "image/png")}
    
    # 2. Request upload to p2
    response = client.post("/api/v1/projects/p2/upload", headers=headers, files=files)
    
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]


def test_upload_missing_project_rejection():
    # 1. Upload to non-existent project
    file_content = b"\x89PNG\r\n"
    file_name = "test_image.png"
    
    headers = get_auth_headers("researcher@medops.ai")
    files = {"file": (file_name, io.BytesIO(file_content), "image/png")}
    
    response = client.post("/api/v1/projects/invalid_project_uuid/upload", headers=headers, files=files)
    
    assert response.status_code == 404
    assert "Project not found" in response.json()["detail"]


def test_list_projects_scoped_to_owner():
    headers_u1 = get_auth_headers("researcher@medops.ai")
    headers_u2 = get_auth_headers("radiologist@medops.ai")

    res_u1 = client.get("/api/v1/projects", headers=headers_u1)
    assert res_u1.status_code == 200
    u1_projects = res_u1.json()
    assert len(u1_projects) == 1
    assert u1_projects[0]["id"] == "p1"

    res_u2 = client.get("/api/v1/projects", headers=headers_u2)
    assert res_u2.status_code == 200
    u2_projects = res_u2.json()
    assert len(u2_projects) == 1
    assert u2_projects[0]["id"] == "p2"


def test_get_project_forbidden_for_non_owner():
    headers = get_auth_headers("radiologist@medops.ai")
    response = client.get("/api/v1/projects/p1", headers=headers)
    assert response.status_code == 403
    assert "Not authorized" in response.json()["detail"]
