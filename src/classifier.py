import sys
from pathlib import Path
import numpy as np
from typing import List, Dict, Tuple

# 添加项目根目录到路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.clip_extractor import CLIPFeatureExtractor


class ZeroShotClassifier:
    def __init__(self, categories: List[str] = None):
        self.extractor = CLIPFeatureExtractor()
        self.categories = categories or [
            "数码产品", "服装", "食品", "家居用品", "美妆护肤",
            "运动户外", "图书", "玩具", "家电", "鞋包"
        ]
        self.category_embeddings = self._precompute_category_embeddings()

    def _precompute_category_embeddings(self) -> Dict[str, np.ndarray]:
        embeddings = {}
        for category in self.categories:
            prompt = f"一张{category}的商品图片"
            emb = self.extractor.get_text_embedding(prompt)
            embeddings[category] = emb
        return embeddings

    def classify(self, image_path: str, top_k: int = 3) -> List[Tuple[str, float]]:
        image_emb = self.extractor.get_image_embedding(image_path)

        similarities = []
        for category, cat_emb in self.category_embeddings.items():
            sim = np.dot(image_emb, cat_emb) / (np.linalg.norm(image_emb) * np.linalg.norm(cat_emb))
            similarities.append((category, float(sim)))

        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]

    def classify_with_threshold(self, image_path: str, threshold: float = 0.2) -> List[str]:
        results = self.classify(image_path, top_k=len(self.categories))
        return [cat for cat, score in results if score >= threshold]


if __name__ == "__main__":
    classifier = ZeroShotClassifier()
    print("Zero-shot classifier initialized with categories:", classifier.categories)
