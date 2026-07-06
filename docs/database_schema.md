# Database Schema Specification - MedResearchOps

This document details the relational database schema designed for PostgreSQL (or Supabase). It covers table definitions, data types, relationships, and index optimizations to ensure high-performance queries on medical metadata and experiment logs.

---

## 1. Entity-Relationship Diagram (Logical representation)

```
 [Users] 
    │ (1)
    ├───has many───> [Datasets] 
    │                   │ (1)
    │                   └───contains many───> [Images (Raw)]
    │                                             │ (1)
    │                                             ├───has many───> [Preprocessed Images]
    │                                             │                     │ (1)
    │                                             │                     └───evaluated by───┐
    │                                             │                                        │
    │ (1)                                         │                                        ▼
 [Models] ───generates many───────────────────────┼────────────────────────────────> [Inference Runs]
    │                                             │                                        │ (1)
    │                                             │                                        └───has one───> [XAI Runs]
    │                                             │
    └─author of──> [Reports] <──aggregates────────┘
```

---

## 2. Table Definitions (DDL)

### 2.1 Users Table
Stores identity, credentials, and access roles.
```sql
CREATE TYPE user_role AS ENUM ('researcher', 'observer', 'admin');

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL, -- Omitted if using external auth (e.g., Supabase Auth)
    full_name VARCHAR(100) NOT NULL,
    role user_role NOT NULL DEFAULT 'researcher',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.2 Datasets Table
Groups raw medical images under logical research groupings.
```sql
CREATE TYPE image_modality AS ENUM ('xray', 'ct', 'mri', 'ultrasound', 'other');

CREATE TABLE datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    description TEXT,
    modality image_modality NOT NULL,
    body_part VARCHAR(100) NOT NULL, -- e.g., Chest, Brain, Abdomen
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.3 Images (Raw) Table
Stores details of the de-identified raw medical images.
```sql
CREATE TABLE images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    original_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(512) NOT NULL, -- Pointer to Object Storage (anonymized raw PNG/DICOM)
    width INTEGER,
    height INTEGER,
    dicom_metadata JSONB DEFAULT '{}', -- De-identified DICOM header tags (e.g. SliceThickness, kVp)
    uploaded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.4 Preprocessing Configurations Table
Saves reusable preprocessing recipe pipelines.
```sql
CREATE TABLE preprocessing_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    description TEXT,
    steps JSONB NOT NULL, -- e.g., [{"type": "resize", "width": 512, "height": 512}, {"type": "clahe", "clip_limit": 2.0}]
    created_by UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.5 Preprocessed Images Table
Links a raw image to its post-processed equivalent.
```sql
CREATE TYPE processing_status AS ENUM ('pending', 'processing', 'completed', 'failed');

CREATE TABLE preprocessed_images (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_image_id UUID NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    config_id UUID NOT NULL REFERENCES preprocessing_configs(id) ON DELETE RESTRICT,
    file_path VARCHAR(512), -- Pointer to Object Storage containing processed PNG
    status processing_status NOT NULL DEFAULT 'pending',
    error_message TEXT,
    runtime_ms INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.6 Models Table
Registers ML models and parameters.
```sql
CREATE TYPE ml_task_type AS ENUM ('classification', 'segmentation', 'detection');

CREATE TABLE models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    version VARCHAR(50) NOT NULL,
    task_type ml_task_type NOT NULL,
    classes VARCHAR(50)[] NOT NULL, -- e.g., ['Normal', 'Pneumonia', 'COVID-19']
    weight_file_path VARCHAR(512) NOT NULL, -- Path to weight file in Storage
    hyperparameters JSONB DEFAULT '{}', -- e.g. {"backbone": "resnet50", "input_size": [512, 512]}
    registered_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, version)
);
```

### 2.7 Inference Runs Table
Stores model prediction instances.
```sql
CREATE TABLE inference_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID NOT NULL REFERENCES models(id) ON DELETE CASCADE,
    preprocessed_image_id UUID NOT NULL REFERENCES preprocessed_images(id) ON DELETE CASCADE,
    status processing_status NOT NULL DEFAULT 'pending',
    prediction_results JSONB, -- Stores logits, classification probabilities, bounding box coordinates, etc.
    latency_ms INTEGER,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.8 XAI (Explainability) Runs Table
Links to an inference run and contains details about the generated explainability mapping.
```sql
CREATE TYPE xai_method AS ENUM ('grad_cam', 'integrated_gradients', 'saliency');

CREATE TABLE xai_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    inference_run_id UUID NOT NULL REFERENCES inference_runs(id) ON DELETE CASCADE,
    method xai_method NOT NULL DEFAULT 'grad_cam',
    target_layer VARCHAR(100), -- Layer name target for Grad-CAM
    heatmap_file_path VARCHAR(512) NOT NULL, -- Path to output overlay in Storage
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

### 2.9 Reports Table
Saves aggregated research results.
```sql
CREATE TABLE reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(150) NOT NULL,
    description TEXT,
    dataset_id UUID NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    created_by UUID NOT NULL REFERENCES users(id) ON DELETE SET NULL,
    metrics JSONB NOT NULL, -- Summary metrics e.g., {"accuracy": 0.94, "sens": 0.92, "spec": 0.96}
    visual_assets JSONB DEFAULT '[]', -- Array of file paths to highlight images / heatmaps in report
    clinician_comments JSONB DEFAULT '[]', -- Feedback list: [{"reviewer_id": "uuid", "text": "...", "date": "..."}]
    pdf_report_path VARCHAR(512), -- URL or path to generated PDF
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
```

---

## 3. Indexing Strategy
To optimize fast filtering and retrieval inside the platform:
- **Foreign Keys**: Index all foreign keys to speed up joins.
  ```sql
  CREATE INDEX idx_images_dataset ON images(dataset_id);
  CREATE INDEX idx_preprocessed_raw ON preprocessed_images(raw_image_id);
  CREATE INDEX idx_inference_model ON inference_runs(model_id);
  CREATE INDEX idx_inference_image ON inference_runs(preprocessed_image_id);
  CREATE INDEX idx_xai_inference ON xai_runs(inference_run_id);
  ```
- **Metadata Search**: GIN index on `images.dicom_metadata` for quick lookup of specific DICOM metadata fields (like BodyPart or Manufacturer).
  ```sql
  CREATE INDEX idx_images_dicom_meta ON images USING gin (dicom_metadata);
  ```
- **Compound Lookup**: Index for checking if a model predictions run already exists for a particular preprocessed image:
  ```sql
  CREATE UNIQUE INDEX idx_inference_model_image ON inference_runs(model_id, preprocessed_image_id);
  ```
