from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, EmailStr

class Token(BaseModel):
    access_token: str
    token_type: str
    user_email: str
    user_name: str
    role: str

class UserProfile(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: str

    class Config:
        from_attributes = True


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "researcher"


class EmailRequest(BaseModel):
    email: EmailStr


class OTPRequest(BaseModel):
    email: EmailStr
    purpose: str = "email_verification"


class OTPVerifyRequest(BaseModel):
    email: EmailStr
    otp: str


class PasswordResetRequest(BaseModel):
    email: EmailStr
    otp: str
    new_password: str


class CompleteRegistrationRequest(BaseModel):
    registration_token: str
    full_name: str
    password: str
    confirm_password: str


class DashboardInferenceSummary(BaseModel):
    id: str
    project_id: str
    image_id: Optional[str] = None
    experiment_id: Optional[str] = None
    model_id: Optional[str] = None
    model_name: str
    image_filename: str
    prediction_label: Optional[str] = None
    confidence_score: Optional[float] = None
    engine_type: Optional[str] = None
    status: str
    predictions: List[Dict[str, Any]]
    latency_ms: Optional[int] = None
    created_at: str


class DashboardStatsOut(BaseModel):
    total_projects: int
    total_datasets: int
    total_uploaded_images: int
    total_experiments: int
    total_inference_results: int
    recent_inference_results: List[DashboardInferenceSummary]

# --- Project Schemas ---
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    modality: str
    body_part: str

class ProjectCreate(ProjectBase):
    pass

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    modality: Optional[str] = None
    body_part: Optional[str] = None

class ProjectOut(ProjectBase):
    id: str
    owner_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- Experiment Schemas ---
class ExperimentBase(BaseModel):
    name: str
    description: Optional[str] = None
    model_name: str
    model_version: str

class ExperimentCreate(ExperimentBase):
    project_id: str

class ExperimentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    status: Optional[str] = None

class ExperimentOut(ExperimentBase):
    id: str
    project_id: str
    status: str
    created_by: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- Dataset Schemas ---
class DatasetOut(BaseModel):
    id: str
    project_id: str
    name: str
    description: Optional[str]
    image_count: int
    created_by: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- UploadedImage Schemas ---
class UploadedImageOut(BaseModel):
    id: str
    dataset_id: str
    original_filename: str
    stored_filename: str
    file_extension: str
    mime_type: str
    file_size_bytes: int
    storage_path: str
    public_url: str
    checksum_sha256: str
    is_dicom: bool
    thumbnail_path: Optional[str] = None
    preview_available: bool
    anonymization_status: str
    processing_status: str
    uploaded_by: Optional[str] = None
    patient_metadata: Dict[str, Any]
    uploaded_at: datetime


    class Config:
        from_attributes = True

# --- InferenceResult Schemas ---
class InferenceResultOut(BaseModel):
    id: str
    experiment_id: str
    image_id: str
    
    model_id: Optional[str] = None
    model_name: str
    model_version: str
    prediction_label: str
    confidence_score: float
    logits: Dict[str, float]
    predictions: Dict[str, Any]
    
    engine_type: str
    preprocessing_config: Dict[str, Any]
    
    heatmap_url: Optional[str] = None
    explainability_method: Optional[str] = None
    explainability_version: Optional[str] = None
    heatmap_generated_at: Optional[datetime] = None

    latency_ms: Optional[int]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class ExplainabilityResponse(BaseModel):
    inference_id: str
    original_image_url: str
    heatmap_url: str
    explainability_method: str
    explainability_version: str
    explanation: str
    clinical_disclaimer: str
    heatmap_generated_at: datetime


class BatchInferenceSummary(BaseModel):
    total_images: int
    completed: int
    failed: int
    average_confidence: float
    label_distribution: Dict[str, int]

class BatchInferenceResponse(BaseModel):
    summary: BatchInferenceSummary
    results: List[InferenceResultOut]

class InferenceRunRequest(BaseModel):
    image_ids: List[str]
    clahe: Optional[bool] = False
    test_mode: Optional[bool] = False



# --- AuditLog Schemas ---
class AuditLogOut(BaseModel):
    id: str
    user_id: Optional[str]
    action: str
    entity_type: str
    entity_id: str
    details: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# --- AIModel Schemas ---
class AIModelOut(BaseModel):
    id: str
    display_name: str
    version: str
    modality: str
    labels: List[str]
    status: str
    
    framework: str
    trained_on: str
    clinical_validity: str
    input_size: str
    supports_clahe: bool
    
    created_at: datetime

    class Config:
        from_attributes = True


