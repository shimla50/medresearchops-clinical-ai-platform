import io
import cv2
import numpy as np
import torch

class MedicalImagePreprocessor:
    """
    Standard preprocessing pipeline for medical scans (CXR / MRI):
    - Decodes image bytes.
    - Applies CLAHE contrast adjustments (optional).
    - Resolves channel size (grayscale-to-RGB conversion).
    - Resizes to standard torchvision input sizes (224x224).
    - Normalizes channel pixels to ImageNet mean/std format.
    """
    def __init__(self, target_size: tuple = (224, 224)):
        self.target_size = target_size
        self.mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        self.std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)

    def preprocess(self, raw_bytes: bytes, clahe: bool = False) -> torch.Tensor:
        # 1. Decode image bytes via OpenCV
        nparr = np.frombuffer(raw_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
        
        if img is None:
            # Fallback if image byte loading fails
            img = np.zeros((self.target_size[0], self.target_size[1], 3), dtype=np.uint8)

        # 2. Grayscale-to-RGB handling & CLAHE filtering
        if len(img.shape) == 2:
            # Image is Grayscale (single channel)
            if clahe:
                clahe_filter = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                img = clahe_filter.apply(img)
            # Expand to 3 channels (RGB)
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB)
        elif len(img.shape) == 3:
            # Image is color (BGR/RGB or BGRA)
            if img.shape[2] == 4:
                # Drop alpha channel
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
            
            # Convert BGR to RGB
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            if clahe:
                # For RGB, convert to LAB color space, apply CLAHE to L (luminance) channel, convert back
                lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
                l, a, b = cv2.split(lab)
                clahe_filter = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                cl = clahe_filter.apply(l)
                limg = cv2.merge((cl, a, b))
                img = cv2.cvtColor(limg, cv2.COLOR_LAB2RGB)

        # 3. Resize to network dimensions
        img = cv2.resize(img, self.target_size, interpolation=cv2.INTER_AREA)

        # 4. Normalize and convert to PyTorch float tensor
        # Scale to [0.0, 1.0]
        tensor = torch.from_numpy(img).float() / 255.0
        # Permute shape from (H, W, C) to (C, H, W)
        tensor = tensor.permute(2, 0, 1)
        # Apply standard ImageNet normalization offsets
        tensor = (tensor - self.mean) / std if 'std' in globals() else (tensor - self.mean) / self.std
        # Add batch dimension: (1, C, H, W)
        tensor = tensor.unsqueeze(0)
        
        return tensor
