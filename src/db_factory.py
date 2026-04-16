import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import VECTOR_DB_TYPE


def get_vector_db(db_type: str = None):
    db_type = db_type or VECTOR_DB_TYPE

    if db_type == "chromadb":
        from src.vector_db import ProductVectorDB
        return ProductVectorDB()
    elif db_type == "milvus":
        from src.milvus_db import MilvusVectorDB
        return MilvusVectorDB()
    else:
        raise ValueError(f"Unknown database type: {db_type}. Supported: chromadb, milvus")
