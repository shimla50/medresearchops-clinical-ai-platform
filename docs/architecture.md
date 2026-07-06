# System Architecture Design - MedResearchOps

This document outlines the system architecture for the MedResearchOps platform, detailing the tiers, data flow, and interactions between the frontend, API backend, machine learning service, and data storage.

---

## 1. High-Level Architecture Diagram

```mermaid
graph TD
    subgraph Client Tier [Client Tier - Browser]
        FE[Next.js SPA / TypeScript / Tailwind CSS]
        Viewer[Medical Image Viewer Component - CornerstoneJS/Custom Canvas]
    end

    subgraph API Gateway & Orchestration [Orchestration Tier]
        BE[FastAPI Backend - Python]
        AuthHandler[JWT / Supabase Auth Coordinator]
        TaskOrch[Async Task Coordinator - BackgroundTasks / Celery]
    end

    subgraph ML Service Tier [Computation Tier]
        ML[PyTorch ML Service]
        DicomEngine[Pydicom De-identification Engine]
        CVEngine[OpenCV & Albumentations Preprocessing]
        InferenceEngine[PyTorch / TorchVision Inference]
        XaiEngine[Grad-CAM Generator]
    end

    subgraph Data Tier [Storage & Persistence Tier]
        DB[(PostgreSQL / Supabase DB)]
        BlobStorage[(Object Storage - Supabase Storage / Local)]
    end

    %% Interactions
    FE -->|HTTPS / REST API| BE
    FE -->|WebSockets - Live Status| BE
    BE -->|PostgreSQL Queries| DB
    BE -->|Read/Write Blobs| BlobStorage
    BE -->|Internal HTTP / gRPC| ML
    ML -->|Read Raw Blobs / Write Output| BlobStorage
```

---

## 2. Component Details

### 2.1 Frontend Client (Next.js & Tailwind CSS)
- **Role**: Present a clean, high-contrast, dark-themed dashboard.
- **Key Modules**:
  - **Dataset Dashboard**: View, upload, and filter datasets.
  - **Interactive Preprocessing Sandbox**: Configure filters, adjust parameters slider, and view side-by-side changes.
  - **Inference Visualizer**: Toggle overlay opacity, choose color maps (Jet, Viridis) for Grad-CAM, and view prediction metrics.
  - **Report Builder**: Arrange widgets, edit notes, and trigger PDF compiles.
- **State Management**: React Query / SWR for data fetching, caching, and state synchronization.

### 2.2 Backend Gateway & Orchestrator (FastAPI)
- **Role**: Acts as the API gateway, manages user authentication, stores experiment configurations, handles file upload orchestrations, and tracks execution states.
- **Why FastAPI?**: 
  - Native asynchronous capability.
  - Automatic OpenAPI / Swagger generation.
  - Type validation via Pydantic matching Next.js TypeScript interfaces.
  - Fast execution speed.

### 2.3 Machine Learning & Processing Service (Python / PyTorch / OpenCV)
- **Role**: Handles heavy computation. Isolated from the API gateway to prevent blocking user requests.
- **Key Capabilities**:
  - **DICOM Parser**: Parses DICOM files using `pydicom`, extracts metadata, strips PHI, and converts pixel data into lossless PNG format for web display.
  - **Preprocessing Engine**: Applies resizing, histogram equalization (CLAHE), normalizations, and noise filtering using OpenCV and NumPy.
  - **Inference Engine**: Standardizes image inputs and feeds them into neural network models (e.g., PyTorch ResNet, DenseNet, UNet) to obtain classification logs, segmentations, or bounding boxes.
  - **XAI Processor**: Computes gradients with respect to target layers and generates Grad-CAM overlays.

### 2.4 Data Tier (PostgreSQL & Object Storage)
- **Database**: PostgreSQL storing relational tables (e.g., `datasets`, `images`, `preprocessing_runs`, `models`, `inference_runs`, `reports`).
- **Object Storage**: Holds actual file payloads.
  - `/raw/`: Unprocessed uploads (temporary, deleted after de-identification if strict).
  - `/images/`: De-identified, web-accessible medical images.
  - `/preprocessed/`: Outputs of preprocessing pipelines.
  - `/models/`: Registered weight files (.pth, .onnx).
  - `/xai/`: Generated Grad-CAM heatmaps.
  - `/reports/`: Exported PDF reports.

---

## 3. Core Data Flow & Pipelines

### 3.1 Data Ingestion & De-identification Pipeline
1. **User Uploads**: User uploads a chest X-ray DICOM file via the Frontend.
2. **Gateway Route**: Gateway receives the file and forwards it to the ML Service.
3. **De-identification**: 
   - ML Service loads the DICOM file using `pydicom`.
   - It replaces PHI fields (Patient Name, Patient ID, Patient Birth Date, Accession Number) with anonymized placeholders or strips them completely.
   - Saves anonymized DICOM metadata to PostgreSQL.
   - Extracts the high-bit depth pixel array, applies windowing, and saves it as a lossless web-compatible image (e.g., PNG/WebP) to `/images/` in Object Storage.
4. **Completion**: Next.js UI updates via WebSocket notifying the user that the image is ready for review.

### 3.2 Experiment Execution & Explainability Pipeline
```mermaid
sequenceDiagram
    autonumber
    actor Researcher as Researcher (UI)
    participant BE as FastAPI Backend
    participant ML as ML Service (PyTorch)
    participant DB as PostgreSQL
    participant Storage as Object Storage

    Researcher->>BE: Trigger Inference (Image ID, Model ID)
    BE->>DB: Create InferenceRun record (status: PENDING)
    BE->>ML: POST /inference {image_path, model_path, xai_enabled: true}
    BE-->>Researcher: Return Run ID (status: PENDING)
    
    Note over ML: Load preprocessed image & weights
    ML->>Storage: Fetch Preprocessed Image
    ML->>ML: Execute model forward pass
    ML->>ML: Compute Grad-CAM on target layer
    ML->>Storage: Save Grad-CAM heatmap PNG
    ML-->>BE: Return prediction logs & Grad-CAM file path
    
    BE->>DB: Update InferenceRun (status: COMPLETED, logits, xai_path)
    BE-->>Researcher: Broadcast WebSocket completion event
    Researcher->>BE: GET /inference/{run_id}
    BE-->>Researcher: Return predictions & paths to visual assets
```
