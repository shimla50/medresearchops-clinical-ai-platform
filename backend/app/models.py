import uuid
from sqlalchemy import Column, String, Integer, Text, ForeignKey, DateTime, JSON, Boolean, Float, func
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(50), nullable=False) # e.g. "researcher", "radiologist"
    email_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    projects = relationship("ResearchProject", back_populates="owner")
    datasets = relationship("Dataset", back_populates="creator")
    uploaded_images = relationship("UploadedImage", back_populates="uploader")
    experiments = relationship("Experiment", back_populates="creator")
    audit_logs = relationship("AuditLog", back_populates="user")


class ResearchProject(Base):
    __tablename__ = "research_projects"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    modality = Column(String(50), nullable=False) # e.g. "xray", "mri", "ct"
    body_part = Column(String(100), nullable=False) # e.g. "Chest", "Brain"
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    owner = relationship("User", back_populates="projects")
    datasets = relationship("Dataset", back_populates="project", cascade="all, delete-orphan")
    experiments = relationship("Experiment", back_populates="project", cascade="all, delete-orphan")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    image_count = Column(Integer, default=0, nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    project = relationship("ResearchProject", back_populates="datasets")
    creator = relationship("User", back_populates="datasets")
    images = relationship("UploadedImage", back_populates="dataset", cascade="all, delete-orphan")


class UploadedImage(Base):
    __tablename__ = "uploaded_images"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = Column(String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_extension = Column(String(50), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    storage_path = Column(String(512), nullable=False)
    public_url = Column(String(512), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False)
    
    is_dicom = Column(Boolean, default=False, nullable=False)
    thumbnail_path = Column(String(512), nullable=True)
    preview_available = Column(Boolean, default=True, nullable=False)
    anonymization_status = Column(String(50), default="pending", nullable=False)
    processing_status = Column(String(50), default="pending", nullable=False)
    
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    patient_metadata = Column(JSON, default={}, nullable=False)
    
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    dataset = relationship("Dataset", back_populates="images")
    uploader = relationship("User", back_populates="uploaded_images")
    inference_results = relationship("InferenceResult", back_populates="image", cascade="all, delete-orphan")



class Experiment(Base):
    __tablename__ = "experiments"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("research_projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    model_name = Column(String(150), nullable=False)
    model_version = Column(String(50), nullable=False)
    status = Column(String(50), default="pending", nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    project = relationship("ResearchProject", back_populates="experiments")
    creator = relationship("User", back_populates="experiments")
    inference_results = relationship("InferenceResult", back_populates="experiment", cascade="all, delete-orphan")


class InferenceResult(Base):
    __tablename__ = "inference_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    experiment_id = Column(String(36), ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    image_id = Column(String(36), ForeignKey("uploaded_images.id", ondelete="CASCADE"), nullable=False)
    
    model_id = Column(String(36), nullable=True)
    model_name = Column(String(150), nullable=False)
    model_version = Column(String(50), nullable=False)
    prediction_label = Column(String(100), nullable=False)
    confidence_score = Column(Float, nullable=False)
    logits = Column(JSON, default={}, nullable=False)
    predictions = Column(JSON, default={}, nullable=False)
    
    engine_type = Column(String(50), default="pytorch_prototype", nullable=False)
    preprocessing_config = Column(JSON, default={}, nullable=False)
    
    # Explainability fields
    heatmap_path = Column(String(500), nullable=True)
    heatmap_url = Column(String(500), nullable=True)
    explainability_method = Column(String(100), default="Grad-CAM-style Research Overlay", nullable=True)
    explainability_version = Column(String(50), default="v1.0", nullable=True)
    heatmap_generated_at = Column(DateTime(timezone=True), nullable=True)

    latency_ms = Column(Integer, nullable=True)
    status = Column(String(50), default="pending", nullable=False)

    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    experiment = relationship("Experiment", back_populates="inference_results")
    image = relationship("UploadedImage", back_populates="inference_results")



class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action = Column(String(50), nullable=False) # e.g. "create", "update", "delete"
    entity_type = Column(String(50), nullable=False) # e.g. "projects", "datasets", "experiments"
    entity_id = Column(String(36), nullable=False)
    details = Column(JSON, default={}, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    user = relationship("User", back_populates="audit_logs")


class OTPVerification(Base):
    __tablename__ = "otp_verifications"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), nullable=False, index=True)
    purpose = Column(String(50), nullable=False)
    otp_hash = Column(String(255), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=5, nullable=False)
    consumed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    resend_count = Column(Integer, default=0, nullable=False)
    last_sent_at = Column(DateTime(timezone=True), nullable=True)


class AIModel(Base):
    __tablename__ = "models"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    display_name = Column(String(150), nullable=False)
    version = Column(String(50), nullable=False)
    modality = Column(String(50), nullable=False) # e.g. "xray"
    labels = Column(JSON, default=[], nullable=False) # e.g. ["Normal", "Pneumonia"]
    status = Column(String(50), default="active", nullable=False)
    
    framework = Column(String(50), default="pytorch", nullable=False)
    trained_on = Column(String(100), default="ImageNet-1K", nullable=False)
    clinical_validity = Column(String(100), default="not_clinically_validated", nullable=False)
    input_size = Column(String(50), default="224x224", nullable=False)
    supports_clahe = Column(Boolean, default=True, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


