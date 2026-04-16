import chromadb
import numpy as np
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Optional, Union
from PIL import Image

# 添加项目根目录到路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from config import CHROMADB_CONFIG, CLIP_CONFIG, FUSION_CONFIG
from src.clip_extractor import CLIPFeatureExtractor


class ProductVectorDB:
    def __init__(self, db_path: str = None, collection_name: str = None):
        db_path = db_path or CHROMADB_CONFIG["path"]
        collection_name = collection_name or CHROMADB_CONFIG["collection"]
        distance_metric = CHROMADB_CONFIG.get("distance_metric", "cosine")

        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": distance_metric}
        )
        self.extractor = CLIPFeatureExtractor(model_name=CLIP_CONFIG["model_name"])

    def import_data(self, image_dir: str, json_dir: str, batch_size: int = 32):
        image_dir = Path(image_dir)
        json_dir = Path(json_dir)

        json_files = list(json_dir.glob("*.json"))
        print(f"Found {len(json_files)} JSON files")

        batch_ids = []
        batch_embeddings = []
        batch_metadatas = []

        for idx, json_file in enumerate(json_files):
            with open(json_file, "r", encoding="utf-8") as f:
                metadata = json.load(f)

            product_id = json_file.stem
            image_path = image_dir / f"{product_id}.jpg"
            if not image_path.exists():
                for ext in [".png", ".jpeg", ".webp"]:
                    image_path = image_dir / f"{product_id}{ext}"
                    if image_path.exists():
                        break

            if not image_path.exists():
                print(f"Warning: No image found for {product_id}")
                continue

            try:
                img_emb = self.extractor.get_image_embedding(str(image_path))
                text = f"{metadata.get('name', '')} {metadata.get('description', '')}"
                txt_emb = self.extractor.get_text_embedding(text)
                fused_emb = self.extractor.fuse_multimodal(
                    img_emb, txt_emb,
                    image_weight=FUSION_CONFIG["image_weight"],
                    text_weight=FUSION_CONFIG["text_weight"],
                    method=FUSION_CONFIG["method"]
                )

                batch_ids.append(product_id)
                batch_embeddings.append(fused_emb.tolist())
                batch_metadatas.append({
                    "name": metadata.get("name", ""),
                    "description": metadata.get("description", ""),
                    "price": float(metadata.get("price", 0)),
                    "category": metadata.get("category", ""),
                    "image_path": str(image_path)
                })

                if len(batch_ids) >= batch_size or idx == len(json_files) - 1:
                    self.collection.add(
                        ids=batch_ids,
                        embeddings=batch_embeddings,
                        metadatas=batch_metadatas
                    )
                    print(f"Imported {len(batch_ids)} products")
                    batch_ids = []
                    batch_embeddings = []
                    batch_metadatas = []

            except Exception as e:
                print(f"Error processing {product_id}: {e}")

    def search_by_image(self, image_path: str, top_k: int = 5) -> List[Dict]:
        embedding = self.extractor.get_image_embedding(image_path)
        results = self.collection.query(
            query_embeddings=[embedding.tolist()],
            n_results=top_k
        )
        return self._format_results(results)

    def search_by_text(self, text: str, top_k: int = 5) -> List[Dict]:
        embedding = self.extractor.get_text_embedding(text)
        results = self.collection.query(
            query_embeddings=[embedding.tolist()],
            n_results=top_k
        )
        return self._format_results(results)

    def search_by_price_range(self, min_price: float, max_price: float, top_k: int = 10) -> List[Dict]:
        results = self.collection.get(
            where={"$and": [{"price": {"$gte": min_price}}, {"price": {"$lte": max_price}}]}
        )
        formatted = []
        for i in range(min(len(results["ids"]), top_k)):
            formatted.append({
                "id": results["ids"][i],
                "metadata": results["metadatas"][i],
            })
        return formatted

    def _format_results(self, results) -> List[Dict]:
        formatted = []
        if results["ids"] and len(results["ids"]) > 0:
            for i in range(len(results["ids"][0])):
                formatted.append({
                    "id": results["ids"][0][i],
                    "distance": results["distances"][0][i] if results["distances"] else None,
                    "metadata": results["metadatas"][0][i] if results["metadatas"] else None,
                })
        return formatted

    def get_collection_count(self) -> int:
        return self.collection.count()


if __name__ == "__main__":
    db = ProductVectorDB()
    print(f"Collection count: {db.get_collection_count()}")
