# Development Phases & Roadmap - MedResearchOps

This document maps out the end-to-end development roadmap to build and deploy the MedResearchOps platform, split into logical, testable milestones.

---

## Roadmap Overview

```
Phase 1: Setup & DB  ──>  Phase 2: Ingestion  ──>  Phase 3: Sandbox  ──>  Phase 4: ML & XAI  ──>  Phase 5: Reports  ──>  Phase 6: Deploy
```

---

## 1. Breakdown of Phases

### Phase 1: Foundation & Local Environment Setup
* **Milestones**:
  - Setup repository structure (Next.js, FastAPI, ML Service folders).
  - Configure `docker-compose.yml` for local services: PostgreSQL, MinIO (local S3 replacement for object storage).
  - Build database migrations using Alembic and establish SQLAlchemy connections.
  - Implement basic JWT/Auth signup/login routes in FastAPI and frontend login page.
* **Verification**: Verify that the Next.js app builds, the FastAPI swagger UI loads at `/docs`, and PostgreSQL connections succeed.

### Phase 2: Ingestion & Anonymization Pipeline
* **Milestones**:
  - Implement DICOM processing service in the ML module using `pydicom` and `numpy`.
  - Build the de-identification controller (erasing PHI, maintaining relational metadata).
  - Create the backend `/datasets/{id}/upload` multipart ingestion route.
  - Build the frontend dataset page, including the drag-and-drop file uploader and a grid list of uploaded raw assets.
* **Verification**: Upload a real DICOM file (e.g. from public datasets like NIH or MIMIC), check the DB to ensure no patient names are stored, and verify the converted PNG shows up in local storage.

### Phase 3: Interactive Preprocessing Sandbox
* **Milestones**:
  - Write standard OpenCV-based image processors (Resize, CLAHE, Normalize).
  - Create backend API `/preprocessing/configs` and `/preprocessing/runs`.
  - Build Next.js Interactive Workspace: Side-by-side split screen showing original image on the left and preprocessed image on the right.
  - Implement parameter sliders on the frontend that call the backend dynamically to re-render the preprocessed preview.
* **Verification**: Slide CLAHE clip limit from `1.0` to `4.0` and verify the contrast-enhanced image updates visually.

### Phase 4: Model Registry, Inference & Explainability
* **Milestones**:
  - Configure the ML service with PyTorch loader.
  - Download and package pre-trained weights for Chest X-Ray pneumonia classification.
  - Implement `/inference/run` route, triggering the forward pass and Grad-CAM generation.
  - Implement Grad-CAM colormap overlay code in the ML service.
  - Build the Next.js Inference panel: display predictions bar chart and the medical image viewer with the Grad-CAM opacity slider.
* **Verification**: Run model inference on a pneumonia X-ray, verify the heatmap highlights the lung zones, and use the slider to adjust overlay transparency between `0` and `100%`.

### Phase 5: Experiment Reporting & Lineage
* **Milestones**:
  - Implement the `/reports` API to compile a markdown summary of the experiment.
  - Integrate a PDF rendering library (e.g., WeasyPrint, ReportLab, or headless browser print style).
  - Build the frontend Report Dashboard: custom comments textbox for clinical reviewers to leave annotations and a PDF download button.
  - Implement the data lineage panel: trace a report back through its model, preprocessing config, and raw dataset source.
* **Verification**: Click "Generate Report", view the compiled preview containing dataset name, image parameters, prediction charts, and Grad-CAM screenshots, and download a clean PDF copy.

### Phase 6: Production Deployment & Verification
* **Milestones**:
  - Set up Supabase PostgreSQL and Supabase Storage for production cloud database & files.
  - Deploy Next.js to **Vercel** with environment variables connected to production backend.
  - Build Docker containers for the FastAPI backend and the PyTorch ML Service, deploying them to **Render** or **Railway**.
  - Execute end-to-end integration tests (Ingestion -> Preprocess -> Infer -> Report) in the staging/production environment.
* **Verification**: Access the public Vercel URL, sign in, upload a test dataset, run model analysis, and view the outputs in real-time.
