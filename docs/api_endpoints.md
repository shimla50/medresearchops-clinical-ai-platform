# API Endpoint Specification - MedResearchOps

This document details the REST API endpoints exposed by the FastAPI backend server. All endpoints are prefixed with `/api/v1`. Request and response body structures are represented as JSON schema equivalents.

---

## 1. Authentication (`/api/v1/auth`)

### 1.1 POST `/auth/register`
- **Description**: Registers a new researcher or observer.
- **Request Body**:
  ```json
  {
    "email": "researcher@medops.ai",
    "password": "SecurePassword123!",
    "full_name": "Dr. Sarah Chen",
    "role": "researcher"
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "id": "u438e120-efd2-430b-93ff-18306087b7a1",
    "email": "researcher@medops.ai",
    "full_name": "Dr. Sarah Chen",
    "role": "researcher"
  }
  ```

### 1.2 POST `/auth/token`
- **Description**: Authenticates user credentials and returns a JWT access token.
- **Request Body (OAuth2 Form Data)**:
  - `username` (email)
  - `password`
- **Response (200 OK)**:
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer"
  }
  ```

---

## 2. Dataset Management (`/api/v1/datasets`)

### 2.1 GET `/datasets`
- **Description**: List all datasets accessible to the user.
- **Query Params**:
  - `modality` (optional, filter by modality)
  - `body_part` (optional, filter by anatomy)
- **Response (200 OK)**:
  ```json
  [
    {
      "id": "d132a0c8-6627-4a0b-8d07-772fe244a0e9",
      "name": "MIMIC-CXR Pneumonia Subsample",
      "description": "500 chest X-rays with pneumonia classifications.",
      "modality": "xray",
      "body_part": "Chest",
      "owner_id": "u438e120...",
      "image_count": 500,
      "created_at": "2026-07-02T00:00:00Z"
    }
  ]
  ```

### 2.2 POST `/datasets`
- **Description**: Create a new empty dataset container.
- **Request Body**:
  ```json
  {
    "name": "Brain Tumor Segmentation MRI",
    "description": "T2-weighted MRI scans for segmentation.",
    "modality": "mri",
    "body_part": "Brain"
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "id": "b90901e1-e129-4d66-88c9-21a4fbcc18c1",
    "name": "Brain Tumor Segmentation MRI",
    "modality": "mri",
    "body_part": "Brain",
    "owner_id": "u438e120...",
    "created_at": "2026-07-02T11:00:00Z"
  }
  ```

### 2.3 POST `/datasets/{dataset_id}/upload`
- **Description**: Upload raw DICOM or PNG images. Performs in-memory PHI scrubbing for DICOMs.
- **Request (Multipart Form-Data)**:
  - `files`: File[] (binary upload)
- **Response (202 Accepted)**:
  ```json
  {
    "dataset_id": "b90901e1-e129-4d66-88c9-21a4fbcc18c1",
    "uploaded_files": ["img_001.dcm", "img_002.png"],
    "job_id": "job_e983ef11-19ab-4228",
    "message": "Files queued for de-identification and ingestion."
  }
  ```

### 2.4 GET `/datasets/{dataset_id}/images`
- **Description**: Retrieve images in the dataset. Supports pagination.
- **Response (200 OK)**:
  ```json
  {
    "images": [
      {
        "id": "img_f7238210-9cb9-4a4b",
        "original_filename": "img_001.dcm",
        "file_path": "https://storage.medops.ai/images/anonymized_001.png",
        "dicom_metadata": {
          "Modality": "CXR",
          "BodyPartExamined": "CHEST",
          "PixelSpacing": [0.143, 0.143]
        },
        "uploaded_at": "2026-07-02T11:05:00Z"
      }
    ],
    "total_count": 1,
    "page": 1,
    "page_size": 20
  }
  ```

### 2.5 POST `/projects/{project_id}/upload`
- **Description**: Upload a chest X-ray/MRI image (PNG, JPG, JPEG, or DCM) under a specific research project. Renames file to unique UUID `{uuid}.{ext}` on disk and returns complete validation metadata.
- **Request (Multipart Form-Data)**:
  - `file`: Binary file stream (max 10MB)
- **Response (200 OK)**:
  ```json
  {
    "id": "img_f7238210-9cb9-4a4b",
    "dataset_id": "d132a0c8-6627-4a0b-8d07-772fe244a0e9",
    "original_filename": "chest_xray.png",
    "stored_filename": "f7238210-9cb9-4a4b.png",
    "file_extension": "png",
    "mime_type": "image/png",
    "file_size_bytes": 1850230,
    "storage_path": "/static/uploads/p1/f7238210-9cb9-4a4b.png",
    "public_url": "http://localhost:8000/static/uploads/p1/f7238210-9cb9-4a4b.png",
    "checksum_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "is_dicom": false,
    "thumbnail_path": "http://localhost:8000/static/uploads/p1/f7238210-9cb9-4a4b.png",
    "preview_available": true,
    "anonymization_status": "completed",
    "processing_status": "pending",
    "uploaded_by": "u1",
    "patient_metadata": {},
    "uploaded_at": "2026-07-02T11:30:00Z"
  }
  ```

### 2.6 GET `/projects/{project_id}/images`
- **Description**: Retrieve list of all uploaded images associated with datasets inside a specific project.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": "img_f7238210-9cb9-4a4b",
      "dataset_id": "d132a0c8-6627-4a0b-8d07-772fe244a0e9",
      "original_filename": "chest_xray.png",
      "stored_filename": "f7238210-9cb9-4a4b.png",
      "file_extension": "png",
      "mime_type": "image/png",
      "file_size_bytes": 1850230,
      "storage_path": "/static/uploads/p1/f7238210-9cb9-4a4b.png",
      "public_url": "http://localhost:8000/static/uploads/p1/f7238210-9cb9-4a4b.png",
      "checksum_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "is_dicom": false,
      "thumbnail_path": "http://localhost:8000/static/uploads/p1/f7238210-9cb9-4a4b.png",
      "preview_available": true,
      "anonymization_status": "completed",
      "processing_status": "pending",
      "uploaded_by": "u1",
      "patient_metadata": {},
      "uploaded_at": "2026-07-02T11:30:00Z"
    }
  ]
  ```

---


## 3. Preprocessing Pipelines (`/api/v1/preprocessing`)

### 3.1 POST `/preprocessing/configs`
- **Description**: Save a reusable preprocessing pipeline recipe.
- **Request Body**:
  ```json
  {
    "name": "CXR Standard Prep",
    "description": "Standardize CXR images for ResNet inference.",
    "steps": [
      {"type": "resize", "params": {"width": 512, "height": 512}},
      {"type": "clahe", "params": {"clip_limit": 2.0, "grid_size": [8, 8]}},
      {"type": "normalize", "params": {"mean": [0.485], "std": [0.229]}}
    ]
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "id": "cfg_9281ad12-cd12",
    "name": "CXR Standard Prep",
    "steps": [...],
    "created_at": "2026-07-02T11:10:00Z"
  }
  ```

### 3.2 POST `/preprocessing/runs`
- **Description**: Run a preprocessing configuration on a set of images or an entire dataset.
- **Request Body**:
  ```json
  {
    "config_id": "cfg_9281ad12-cd12",
    "image_ids": ["img_f7238210-9cb9-4a4b"]
  }
  ```
- **Response (202 Accepted)**:
  ```json
  {
    "run_id": "prun_c39e2b10-8bde",
    "status": "pending",
    "queued_images": 1
  }
  ```

### 3.3 GET `/preprocessing/runs/{run_id}`
- **Description**: Check status of preprocessing run.
- **Response (200 OK)**:
  ```json
  {
    "run_id": "prun_c39e2b10-8bde",
    "status": "completed", -- "pending", "processing", "completed", "failed"
    "total_images": 1,
    "completed_images": 1,
    "failed_images": 0,
    "outputs": [
      {
        "preprocessed_image_id": "pimg_832bd1a2-ff81",
        "raw_image_id": "img_f7238210-9cb9-4a4b",
        "file_path": "https://storage.medops.ai/preprocessed/pimg_832bd1a2-ff81.png",
        "runtime_ms": 245
      }
    ]
  }
  ```

---

## 4. Model Registry (`/api/v1/models`)

### 4.1 GET `/models`
- **Description**: Fetch all registered ML models.
- **Response (200 OK)**:
  ```json
  [
    {
      "id": "mdl_721da811-ad77",
      "name": "DenseNet121-Pneumonia",
      "version": "v1.2",
      "task_type": "classification",
      "classes": ["Normal", "Pneumonia"],
      "hyperparameters": {"backbone": "densenet121", "image_size": [512, 512]}
    }
  ]
  ```

### 4.2 POST `/models/register`
- **Description**: Register model details and weight file paths.
- **Request Body**:
  ```json
  {
    "name": "DenseNet121-Pneumonia",
    "version": "v1.2",
    "task_type": "classification",
    "classes": ["Normal", "Pneumonia"],
    "weight_file_path": "models/weights/densenet121_pneumonia_v1.2.pth",
    "hyperparameters": {"backbone": "densenet121"}
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "id": "mdl_721da811-ad77",
    "name": "DenseNet121-Pneumonia",
    "version": "v1.2",
    "status": "registered"
  }
  ```

---

## 5. Model Inference (`/api/v1/inference`)

### 5.1 POST `/inference/run`
- **Description**: Execute a model prediction on a preprocessed image.
- **Request Body**:
  ```json
  {
    "model_id": "mdl_721da811-ad77",
    "preprocessed_image_id": "pimg_832bd1a2-ff81",
    "generate_xai": true
  }
  ```
- **Response (202 Accepted)**:
  ```json
  {
    "inference_run_id": "irun_bb1902ee-9118",
    "status": "pending"
  }
  ```

### 5.2 GET `/inference/runs/{run_id}`
- **Description**: Fetch results of inference, including probabilities and Grad-CAM paths if calculated.
- **Response (200 OK)**:
  ```json
  {
    "inference_run_id": "irun_bb1902ee-9118",
    "status": "completed",
    "prediction_results": {
      "predictions": [
        {"class": "Normal", "probability": 0.12},
        {"class": "Pneumonia", "probability": 0.88}
      ],
      "inference_latency_ms": 112
    },
    "xai_results": {
      "method": "grad_cam",
      "target_layer": "features.denseblock4.denselayer16",
      "heatmap_file_path": "https://storage.medops.ai/xai/irun_bb1902ee-9118_gradcam.png"
    }
  }
  ```

---

## 6. Reports (`/api/v1/reports`)

### 6.1 POST `/reports`
- **Description**: Generate an aggregated experiment report for a dataset and model.
- **Request Body**:
  ```json
  {
    "name": "Pneumonia Validation Report July 2026",
    "dataset_id": "d132a0c8-6627-4a0b-8d07-772fe244a0e9",
    "model_id": "mdl_721da811-ad77",
    "highlight_inference_ids": ["irun_bb1902ee-9118"],
    "notes": "Excellent performance on lateral X-rays, minor false positives on staples."
  }
  ```
- **Response (201 Created)**:
  ```json
  {
    "report_id": "rep_cf001229-ea21",
    "name": "Pneumonia Validation Report July 2026",
    "pdf_report_path": "https://storage.medops.ai/reports/rep_cf001229-ea21.pdf",
    "created_at": "2026-07-02T11:25:00Z"
  }
  ```
