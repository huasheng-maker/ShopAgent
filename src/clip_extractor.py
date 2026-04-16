import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from typing import Union, List


class CLIPFeatureExtractor:
    def __init__(self, model_name: str = "openai/clip-vit-base-patch32"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = CLIPModel.from_pretrained(model_name).to(self.device)
        self.processor = CLIPProcessor.from_pretrained(model_name)
        self.model.eval()

    def _normalize(self, tensor: torch.Tensor) -> torch.Tensor:
        return F.normalize(tensor, p=2, dim=-1)

    def _extract_features(self, outputs, feature_type: str) -> torch.Tensor:
        if feature_type == "image":
            if hasattr(outputs, "image_embeds"):
                return outputs.image_embeds
            elif hasattr(outputs, "pooler_output"):
                return outputs.pooler_output
        elif feature_type == "text":
            if hasattr(outputs, "text_embeds"):
                return outputs.text_embeds
            elif hasattr(outputs, "pooler_output"):
                return outputs.pooler_output
        raise ValueError(f"Cannot extract {feature_type} features from model output")

    def get_image_embedding(self, image_input: Union[str, Image.Image, List]) -> np.ndarray:
        if isinstance(image_input, str):
            image = Image.open(image_input).convert("RGB")
        elif isinstance(image_input, Image.Image):
            image = image_input.convert("RGB")
        elif isinstance(image_input, list):
            images = [Image.open(p).convert("RGB") if isinstance(p, str) else p.convert("RGB") for p in image_input]
            inputs = self.processor(images=images, return_tensors="pt", padding=True).to(self.device)
            with torch.no_grad():
                outputs = self.model.get_image_features(**inputs)
            embeddings = self._extract_features(outputs, "image")
            embeddings = self._normalize(embeddings)
            return embeddings.cpu().numpy()
        else:
            raise ValueError("Unsupported image input type")

        inputs = self.processor(images=image, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model.get_image_features(**inputs)
        embedding = self._extract_features(outputs, "image")
        embedding = self._normalize(embedding)
        return embedding.cpu().numpy()[0]

    def get_text_embedding(self, text_input: Union[str, List[str]]) -> np.ndarray:
        if isinstance(text_input, str):
            text_input = [text_input]
        inputs = self.processor(text=text_input, return_tensors="pt", padding=True, truncation=True).to(self.device)
        with torch.no_grad():
            outputs = self.model.get_text_features(**inputs)
        embeddings = self._extract_features(outputs, "text")
        embeddings = self._normalize(embeddings)
        if len(text_input) == 1:
            return embeddings.cpu().numpy()[0]
        return embeddings.cpu().numpy()

    def fuse_multimodal(self, image_embedding: np.ndarray, text_embedding: np.ndarray,
                        image_weight: float = 0.6, text_weight: float = 0.4,
                        method: str = "weighted") -> np.ndarray:
        if method == "weighted":
            fused = image_weight * image_embedding + text_weight * text_embedding
            fused = fused / np.linalg.norm(fused)
        elif method == "concat":
            fused = np.concatenate([image_embedding, text_embedding])
            fused = fused / np.linalg.norm(fused)
        else:
            raise ValueError(f"Unsupported fusion method: {method}")
        return fused


if __name__ == "__main__":
    extractor = CLIPFeatureExtractor()
    print("CLIP feature extractor initialized successfully")
    print(f"Using device: {extractor.device}")
