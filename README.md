# 商品智能目录系统

基于 CLIP 多模态特征提取 + 向量数据库 + Qwen Agent 的智能商品搜索与客服系统。

## 功能概述

| 功能 | 说明 |
|------|------|
| 多模态搜索 | 支持文本搜索、以图搜图 |
| 自动分类 | 上传图片自动识别商品类别 |
| 智能客服 | 基于 Qwen 的对话式商品推荐 |
| REST API | 完整的后端接口 |
| Web 界面 | Streamlit 可视化界面 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
# 配置文件
"""
cp .env.example .env
# DashScope API Key (Qwen模型)
#DASHSCOPE_API_KEY=your_api_key

# 向量数据库路径
CHROMA_DB_PATH=./chroma_db

"""

```

> API Key 获取: https://dashscope.console.aliyun.com/

### 3. 准备数据

```
task/
├── data/          # 放置商品图片 (jpg/png)
│   ├── product_001.jpg
│   └── product_002.jpg
└── style/         # 放置商品描述 JSON
    ├── product_001.json
    └── product_002.json
```

JSON 格式示例:
```json
{
  "status": {
    "code": 200,
    "requestId": "bbc1f380-6e7f-4db2-b179-cf7c1a9985cd"
  },
  "productInfo": {
    "id": 1558,
    "displayName": "Quechua Easy-to-Carry Blue Water Bottle",
    "brandName": "Quechua",
    "articleNumber": "969536",
    "gender": "Unisex",
    "ageGroup": "Adults-Unisex",
    "baseColour": "Blue"
  },
  "pricing": {
    "price": 699,
    "discountedPrice": 699,
    "vat": 14.5,
    "codEnabled": true
  },
  "categorization": {
    "masterCategory": "Accessories",
    "subCategory": "Water Bottle",
    "articleType": "Water Bottle",
    "usage": "Sports",
    "season": "Fall",
    "year": "2010"
  },
  "specifications": {
    "weight": "0",
    "size": "0.6LTR",
    "isFragile": false,
    "isReturnable": true
  },
  "description": {
    "summary": "Extremely light weight, approximately 150g. Easy to carry with a tight lid and safety latch to prevent leaks. Solvent-free, anti-flaking inner coating. 100% recyclable.",
    "rawHtml": "<p>Extremely light weight, ... [See full HTML in original]</p>"
  },
  "media": {
    "defaultImage": "http://assets.myntassets.com/v1/images/style/properties/564c1317c204066e6e7c440cfb69e7f5_images.jpg",
    "frontImage": "http://assets.myntassets.com/v1/images/style/properties/a8e5f70a0d26653749f0d34f1b1adc1c_images.jpg"
  }
}
```

### 4. 导入数据

```bash
python main.py import
```

### 5. 启动服务

```bash
# 启动 API 服务 (http://localhost:8000)
python main.py api

# 或启动 Web 界面
python main.py ui

# 或命令行对话
python main.py chat
```

## 项目结构

```
task/
├── main.py              # 主入口
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── .env.example         # 环境变量模板
├── data/                # 商品图片
├── style/               # JSON 描述
├── src/
│   ├── clip_extractor.py   # CLIP 特征提取
│   ├── vector_db.py        # 向量数据库操作
│   ├── classifier.py       # 零样本分类
│   ├── agent.py            # Qwen Agent
│   ├── tools.py            # 工具定义
│   ├── api.py              # FastAPI 接口
│   └── app.py              # Streamlit 界面
└── API_DOCUMENTATION.md    # 接口文档
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /upload | 上传商品 |
| POST | /search/text | 文本搜索 |
| POST | /search/image | 以图搜图 |
| GET | /categories | 获取分类列表 |
| GET | /stats | 获取统计信息 |

详细接口文档见 `API_DOCUMENTATION.md`
