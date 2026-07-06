# MVP Feature Scope - MedResearchOps

This document defines the Minimum Viable Product (MVP) features for the initial release of MedResearchOps. The MVP is designed to showcase the complete pipeline (Upload -> Anonymize -> Preprocess -> Infer -> Explain -> Report) in a robust, verifiable setup.

---

## 1. Core Scoped MVP Features

### 1.1 Ingestion & DICOM Anonymization (MVP)
- **File Upload**: Direct drag-and-drop file upload for `.dcm` (DICOM) and `.png`/`.jpg` images. Limit upload sizes to 50MB per batch for MVP.
- **Anonymizer Engine**: In-memory scrubbing of primary DICOM tags:
  - Strips: Patient Name (`0010,0010`), Patient ID (`0010,0020`), Patient Birth Date (`0010,0030`), Institution Name (`0008,0080`), and Accession Number (`0008,0050`).
  - Preserves: Modality (`0008,0060`), Body Part Examined (`0018,0015`), Patient Sex (`0010,0040`), and Pixel Spacing (`0028,0030`).
- **PNG Extractor**: Decodes the 12-bit/16-bit pixel array from the DICOM, applies standard min-max windowing, and saves it as a 8-bit web-compatible PNG in local storage.

### 1.2 Interactive Preprocessing Sandbox (MVP)
- **Fixed Operators**: Implement three standard medical imaging preprocessors:
  1. **Resize** (Target dimensions input, e.g., 256x256, 512x512).
  2. **CLAHE** (Contrast enhancement with adjustable Clip Limit slider).
  3. **Normalization** (Toggle to standard ImageNet mean/std or Min-Max scaling).
- **Interactive Inspector**: Side-by-side layout: Left is raw de-identified image; Right is preprocessed image generated on-the-fly upon adjusting parameters.

### 1.3 Model Registry & Inference (MVP)
- **Preloaded Models**: Instead of a complex dynamic weights compiler, preload two pre-trained PyTorch models in the ML service:
  1. **ResNet50-CXR-Pneumonia**: Binary classification model classifying Chest X-Rays into `Normal` vs `Pneumonia`.
  2. **Dummy Segmentation Model**: A simple pre-trained or structured output mock segmenter returning a mockup lung bounding box/mask for demo.
- **Single-Image Inference**: Trigger button on the dashboard to process a single image.
- **Result Panels**: Display predictions using probability charts (normal vs. disease).

### 1.4 Explainability (XAI) Overlay (MVP)
- **Grad-CAM Engine**: Implemented on the final convolutional layer of the classification model (e.g. `layer4` on ResNet50).
- **Interactive Visualizer**: 
  - Overlays the colored heatmap (Jet colormap) on the original greyscale image.
  - A transparency slider (opacity from `0%` to `100%`) allowing clinical observers to inspect whether the model's highlights align with anatomical lungs or unwanted artifacts.

### 1.5 Experiment Reports (MVP)
- **Report Template**: Standardized grid showing:
  - Original image details and de-identified metadata.
  - Preprocessing configuration used.
  - Model name & version.
  - Quantitative prediction logits.
  - Embedded Grad-CAM heatmap.
- **Save & PDF Export**: Compile the report into a PDF using standard browser print styles or a backend report compiler, saving the file reference in PostgreSQL.

---

## 2. Out of Scope for MVP (Future Enhancements)
- Multi-user organization permission tiers (e.g., hospital-level multi-tenancy).
- Active training of ML models in the platform (platform is strictly for inference/evaluation).
- Real-time video/ultrasound streaming analytics.
- Direct PACS (Picture Archiving and Communication System) DICOM listener integrations (e.g., C-STORE, C-FIND protocol integrations) - these will be replaced with manual upload for simplicity.
