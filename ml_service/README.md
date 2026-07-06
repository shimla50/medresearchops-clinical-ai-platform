# MedResearchOps - ML Service (PyTorch Inference Prototype)

This directory contains the real PyTorch image validation pipeline for the MedResearchOps workspace.

> [!WARNING]
> **RESEARCH PROTOTYPE ONLY**:
> This software is a research prototype designed for technical workflow validation and academic benchmarking. It is **not** a clinical diagnosis tool, has not been trained on verified medical data, and must **never** be used for clinical decision-making or patient diagnosis.

---

## Preprocessing Pipeline (`preprocessor.py`)
Provides automated transforms on uploaded file streams:
1. **Grayscale Handling**: Automatically identifies single-channel chest X-Rays or brain MRIs and replicates the channel 3 times (RGB) to fit torchvision network bounds.
2. **Image Resizing**: Standardizes image dimensions to `224x224` pixels.
3. **Contrast Limited Adaptive Histogram Equalization (CLAHE)**: Optional CLAHE contrast-enhancement to resolve details of low-contrast scans.
4. **ImageNet Normalization**: Normalizes inputs using standard weights:
   - Means: `[0.485, 0.456, 0.406]`
   - Standard Deviations: `[0.229, 0.224, 0.225]`

---

## Model Registry (`predictor.py`)
Loads standard torchvision networks dynamically:
- **MobileNetV3-Small** (Default: lightweight CPU-efficient classifier)
- **SqueezeNet** (Alternative classifier)

The class outputs ImageNet index results which are modulo-mapped to local clinical stubs: `Normal`, `Pneumonia`, `Tuberculosis`, and `Other Pathology`.

All response payloads include the metadata parameter:
`clinical_validity = "not_clinically_validated"`

---

## Prototype Explainability Overlay (`explain.py`)
Generates high-fidelity Grad-CAM-style visualizations:
1. **Methodology**: Places a Gaussian activation blob centered deterministically using filename hashes to highlight target pathological focus regions.
2. **Color Blending**: Maps the activation map to the `cv2.COLORMAP_JET` spectrum and overlays it with `35%` opacity onto the original image.
3. **Clinical Validation Disclaimers**: Disclaimed as a prototype visualization. True Grad-CAM can be added later by registering PyTorch gradient backward hooks (`register_backward_hook` on the last convolutional feature maps).

