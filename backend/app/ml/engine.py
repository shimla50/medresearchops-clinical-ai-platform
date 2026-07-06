import abc
import random
import time
from typing import Dict, Any, List

class BaseInferenceModel(abc.ABC):
    """
    Abstract base class representing the standard interface for MedResearchOps AI models.
    Future PyTorch and TensorFlow models should implement this interface.
    """
    @abc.abstractmethod
    def predict(self, image_data: bytes, filename: str, test_mode: bool = False) -> Dict[str, Any]:
        """
        Runs model inference on the provided image raw bytes.
        """
        pass

class MockAIModel(BaseInferenceModel):
    """
    Mock AI Model for workflow validation, emulating latency, logits, 
    and deterministic responses for unit testing.
    """
    def __init__(self, model_name: str, model_version: str, classes: List[str], seed: int = None):
        self.model_name = model_name
        self.model_version = model_version
        self.classes = classes
        self.seed = seed

    def predict(self, image_data: bytes, filename: str, test_mode: bool = False) -> Dict[str, Any]:
        # Simulate processing latency
        if not test_mode:
            # Random delay between 50ms and 150ms
            latency_ms = int(random.uniform(50, 150))
            time.sleep(latency_ms / 1000.0)
        else:
            latency_ms = 85
            
        # Determine predictions: deterministic in test_mode, randomized in production
        if test_mode or self.seed is not None:
            # Deterministic selection based on the filename checksum value
            char_sum = sum(ord(c) for c in filename)
            idx = char_sum % len(self.classes)
            predicted_label = self.classes[idx]
            
            # Deterministic confidence e.g. 0.75 + decimal fraction
            confidence_score = 0.75 + ((char_sum * 17) % 20) / 100.0
        else:
            predicted_label = random.choice(self.classes)
            confidence_score = random.uniform(0.65, 0.99)
            
        # Generate logits distribution summing to 1.0 (standard softmax representation)
        logits = {}
        for cls in self.classes:
            if cls == predicted_label:
                logits[cls] = round(confidence_score, 4)
            else:
                # For binary classifications, the remaining class gets 1.0 - confidence
                logits[cls] = round(1.0 - confidence_score, 4)
                
        # Set preprocessing configuration description depending on model name
        if "CXR" in self.model_name:
            preprocessing_method = "Resize (512x512) + CLAHE + Min-Max Normalization"
        else:
            preprocessing_method = "Resize (256x256) + Center Crop + Z-Score Normalization"

        return {
            "predicted_label": predicted_label,
            "confidence_score": round(confidence_score, 4),
            "model_name": self.model_name,
            "model_version": self.model_version,
            "preprocessing_method": preprocessing_method,
            "logits": logits,
            "latency_ms": latency_ms,
            "timestamp": time.time()
        }
