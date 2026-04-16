# 向量数据库配置
VECTOR_DB_TYPE = "chromadb"  # 可选: chromadb, milvus

# ChromaDB配置
CHROMADB_CONFIG = {
    "path": "./chroma_db",           # 本地存储路径
    "collection": "product_catalog",  # 集合名称
    "distance_metric": "cosine"       # 距离度量: cosine, l2, ip
}

# Milvus配置（如需使用）
MILVUS_CONFIG = {
    "host": "localhost",
    "port": 19530,
    "collection": "product_catalog",
    "dimension": 512,                 # CLIP向量维度
    "index_type": "IVF_FLAT",
    "metric_type": "COSINE"
}

# CLIP模型配置
CLIP_CONFIG = {
    "model_name": "openai/clip-vit-base-patch32",
    "device": "auto"  # auto, cuda, cpu
}

# 向量融合配置
FUSION_CONFIG = {
    "method": "weighted",  # weighted, concat
    "image_weight": 0.6,
    "text_weight": 0.4
}
