# Product Requirement Document (PRD) - MedResearchOps

## 1. Introduction & Objectives
MedResearchOps is an industrial-quality Clinical AI Experiment Management Platform designed for medical imaging researchers and clinical AI engineers. It provides a structured environment to manage medical image datasets, configure preprocessing pipelines, execute model inference, generate explainability (XAI) heatmaps, and compile standardized research reports. 

> [!IMPORTANT]
> This platform is a research prototype and experiment registry. It is **not** a clinical diagnosis system or medical device, and it must not be used for direct patient care.

The core objective is to solve the reproducibility and traceability crisis in clinical AI research by maintaining a strict data lineage from raw DICOM/image uploads through preprocessing, model evaluation, and final explainability verification.

---

## 2. Key Personas & User Roles
1. **Medical AI Researcher / Engineer**:
   - Primary user who uploads datasets, designs preprocessing workflows, registers ML models, runs evaluations, and creates reports.
2. **Clinical Observer / Collaborator**:
   - Secondary user (e.g., a radiologist advising the research team) who reviews inference results, views explainability maps, and leaves qualitative feedback or annotations.
3. **Platform Administrator**:
   - Manages user access, monitors system performance, and configures storage/compute integrations.

---

## 3. Scope & Key Features

### 3.1 Dataset Management
- **Image Upload**: Support for standard formats (PNG, JPG) and medical imaging standard format (DICOM).
- **PHI De-identification (Crucial for Medical Data)**: Automated stripping of Protected Health Information (PHI) from DICOM headers (e.g., patient name, birthdate, medical record number) upon upload, keeping only essential research metadata (e.g., modality, body part, manufacturer).
- **Metadata Tagging**: Categorize datasets by modality (X-Ray, CT, MRI, Ultrasound), anatomical region (Chest, Abdomen, Brain), and disease category.

### 3.2 Preprocessing Pipelines
- **Visual Builder/Selector**: A UI to configure sequential preprocessing steps (e.g., Resizing, Min-Max Normalization, Contrast Limited Adaptive Histogram Equalization [CLAHE], Center Cropping).
- **Interactive Verification**: Side-by-side comparison of the raw image and the preprocessed output to verify crop or contrast quality before initiating large runs.
- **Runs Tracking**: Log preprocessing runs so researchers can trace exactly what parameters were used to prepare training or evaluation data.

### 3.3 Model Registry & Inference Runs
- **Model Registry**: Track model metadata including architecture (e.g., ResNet50, UNet), task type (Classification, Segmentation, Detection), model weight file links, and hyperparameters.
- **Inference Engine**: Run single-image or batch predictions.
- **Output Visualization**: Display segmentation masks as overlays with adjustable transparency, bounding boxes with class labels, or classification probability distributions.

### 3.4 Explainability & Interpretability (XAI)
- **Attribution Mapping**: Support visual explainability outputs, primarily **Grad-CAM** (Gradient-weighted Class Activation Mapping) for classification models.
- **Overlay UI**: A dedicated interface allowing users to adjust the transparency of the Grad-CAM heatmap overlaid on the original medical image, supporting visual verification of whether the model is focusing on relevant pathological areas (e.g., opacity in pneumonia) or shortcut features (e.g., surgical staples, text labels).

### 3.5 Research & Experiment Reports
- **Report Builder**: Aggregate dataset characteristics, preprocessing settings, model performance metrics (Accuracy, F1-score, Dice Coefficient), and selected Grad-CAM visualizations.
- **Exporting**: Generate exportable, print-ready PDF and JSON reports for scientific publication appendices or regulatory audit submissions.

---

## 4. Non-Functional Requirements
- **Traceability & Lineage**: Every inference output must link back to a specific `InferenceRun`, which points to a `ModelVersion`, a `PreprocessedImage`, and ultimately the source `RawImage`.
- **Performance**: ML processing (inference and Grad-CAM generation) can be computationally heavy. The backend must handle execution asynchronously, providing real-time status updates (Pending, Running, Completed, Failed) via WebSockets or polling.
- **User Interface (Aesthetics & UX)**:
  - Dark-mode optimized, high-contrast UI tailored for medical imaging environments.
  - Interactive canvas for zooming, panning, and adjusting window width/level (contrast) of medical images.
  - Premium design using modern typography, glassmorphism, and smooth transitions.
- **Scalability**: Decoupled architecture where the Next.js frontend, FastAPI backend, and PyTorch ML Service can scale independently.

---

## 5. Compliance & Security Boundaries
- Since this is a prototype, data is stored in secure object storage with strict access controls.
- Any DICOM file containing unstripped PHI must be rejected or de-identified in memory before persisting.
- Audit trails for all data reads/writes to ensure research integrity.
