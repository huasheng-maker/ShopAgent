try:
    from pymilvus import connections, Collection, CollectionSchema, FieldSchema, DataType, utility
    MILVUS_AVAILABLE = True
except ImportError:
    MILVUS_AVAILABLE = False

import numpy as np
import json
from pathlib import Path
from typing import List, Dict, Optional
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import MILVUS_CONFIG, CLIP_CONFIG, FUSION_CONFIG
from src.clip_extractor import CLIPFeatureExtractor


class MilvusVectorDB:
    def __init__(self):
        if not MILVUS_AVAILABLE:
            raise ImportError("pymilvus not installed. Run: pip install pymilvus")

        connections.connect(
            alias="default",
            host=MILVUS_CONFIG["host"],
            port=MILVUS_CONFIG["port"]
        )

        self.collection_name = MILVUS_CONFIG["collection"]
        self.dimension = MILVUS_CONFIG["dimension"]
        self.extractor = CLIPFeatureExtractor(model_name=CLIP_CONFIG["model_name"])

        self._create_collection()

    def _create_collection(self):
        if utility.has_collection(self.collection_name):
            self.collection = Collection(self.collection_name)
            return

        fields = [
            FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=100),
            FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=self.dimension),
            FieldSchema(name="name", dtype=DataType.VARCHAR, max_length=500),
            FieldSchema(name="description", dtype=DataType.VARCHAR, max_length=2000),
            FieldSchema(name="price", dtype=DataType.DOUBLE),
            FieldSchema(name="category", dtype=DataType.VARCHAR, max_length=100),
            FieldSchema(name="image_path", dtype=DataType.VARCHAR, max_length=500)
        ]

        schema = CollectionSchema(fields=fields, description="Product catalog")
        self.collection = Collection(name=self.collection_name, schema=schema)

        index_params = {
            "index_type": MILVUS_CONFIG["index_type"],
            "metric_type": MILVUS_CONFIG["metric_type"],
            "params": {"nlist": 128}
        }
        self.collection.create_index(field_name="vector", index_params=index_params)

    def import_data(self, image_dir: str, json_dir: str, batch_size: int = 32):
        image_dir = Path(image_dir)
        json_dir = Path(json_dir)
        json_files = list(json_dir.glob("*.json"))

        batch_data = {"id": [], "vector": [], "name": [], "description": [],
                      "price": [], "category": [], "image_path": []}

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

                batch_data["id"].append(product_id)
                batch_data["vector"].append(fused_emb.tolist())
                batch_data["name"].append(metadata.get("name", ""))
                batch_data["description"].append(metadata.get("description", ""))
                batch_data["price"].append(float(metadata.get("price", 0)))
                batch_data["category"].append(metadata.get("category", ""))
                batch_data["image_path"].append(str(image_path))

                if len(batch_data["id"]) >= batch_size or idx == len(json_files) - 1:
                    self.collection.insert([
                        batch_data["id"], batch_data["vector"], batch_data["name"],
                        batch_data["description"], batch_data["price"],
                        batch_data["category"], batch_data["image_path"]
                    ])
                    print(f"Imported {len(batch_data['id'])} products")
                    batch_data = {"id": [], "vector": [], "name": [], "description": [],
                                  "price": [], "category": [], "image_path": []}

            except Exception as e:
                print(f"Error processing {product_id}: {e}")

        self.collection.flush()

    def search_by_text(self, text: str, top_k: int = 5) -> List[Dict]:
        embedding = self.extractor.get_text_embedding(text)
        return self._search(embedding, top_k)

    def search_by_image(self, image_path: str, top_k: int = 5) -> List[Dict]:
        embedding = self.extractor.get_image_embedding(image_path)
        return self._search(embedding, top_k)

    def _search(self, embedding: np.ndarray, top_k: int) -> List[Dict]:
        self.collection.load()
        results = self.collection.search(
            data=[embedding.tolist()],
            anns_field="vector",
            param={"metric_type": MILVUS_CONFIG["metric_type"], "params": {"nprobe": 16}},
            limit=top_k,
            output_fields=["name", "description", "price", "category", "image_path"]
        )

        formatted = []
        for hits in results:
            for hit in hits:
                formatted.append({
                    "id": hit.id,
                    "distance": hit.distance,
                    "metadata": {
                        "name": hit.entity.get("name"),
                        "description": hit.entity.get("description"),
                        "price": hit.entity.get("price"),
                        "category": hit.entity.get("category"),
                        "image_path": hit.entity.get("image_path")
                    }
                })
        return formatted

    def get_collection_count(self) -> int:
        return self.collection.num_entities
