import os
import sys
import json
import shutil
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加项目根目录到路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.vector_db import ProductVectorDB
from src.classifier import ZeroShotClassifier

app = FastAPI(title="Product Catalog API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = ProductVectorDB()
classifier = ZeroShotClassifier()

UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    min_price: Optional[float] = None
    max_price: Optional[float] = None


class ProductResponse(BaseModel):
    id: str
    name: str
    description: str
    price: float
    category: str


@app.post("/upload")
async def upload_product(
    image: UploadFile = File(...),
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(0),
    category: str = Form("")
):
    product_id = f"product_{len(list(UPLOAD_DIR.glob('*')))}"

    image_ext = Path(image.filename).suffix
    image_path = UPLOAD_DIR / f"{product_id}{image_ext}"
    with open(image_path, "wb") as f:
        shutil.copyfileobj(image.file, f)

    if not category:
        categories = classifier.classify(str(image_path), top_k=1)
        category = categories[0][0] if categories else "未分类"

    metadata = {
        "name": name,
        "description": description,
        "price": price,
        "category": category
    }

    json_path = UPLOAD_DIR / f"{product_id}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False)

    try:
        db.import_data(str(UPLOAD_DIR), str(UPLOAD_DIR), batch_size=1)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "status": "success",
        "product_id": product_id,
        "category": category,
        "message": f"商品 '{name}' 上传成功，自动分类为 '{category}'"
    }


@app.post("/search/text")
async def search_by_text(request: SearchRequest):
    results = db.search_by_text(request.query, top_k=request.top_k)

    if request.min_price is not None or request.max_price is not None:
        filtered = []
        for r in results:
            price = r.get("metadata", {}).get("price", 0)
            if request.min_price is not None and price < request.min_price:
                continue
            if request.max_price is not None and price > request.max_price:
                continue
            filtered.append(r)
        results = filtered

    return {"results": results}


@app.post("/search/image")
async def search_by_image(image: UploadFile = File(...), top_k: int = Form(5)):
    temp_path = UPLOAD_DIR / f"temp_{image.filename}"
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(image.file, f)

    results = db.search_by_image(str(temp_path), top_k=top_k)
    os.remove(temp_path)

    return {"results": results}


@app.get("/categories")
async def get_categories():
    return {"categories": classifier.categories}


@app.get("/stats")
async def get_stats():
    return {"total_products": db.get_collection_count()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
