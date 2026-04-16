# 商品智能目录系统 - 接口文档

## 目录
- [一、REST API 接口](#一rest-api-接口)
- [二、Agent 工具接口](#二agent-工具接口)
- [三、核心模块接口](#三核心模块接口)

---

## 一、REST API 接口

> 服务地址: `http://localhost:8000`
> 文件位置: `src/api.py`

### 1.1 上传商品

**接口地址**: `POST /upload`

**作用**: 上传商品图片和描述信息，自动提取特征并存入向量数据库，支持自动分类

**调用位置**: `src/app.py` 商品上传页面、`src/api.py`

**请求参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image | File | 是 | 商品图片文件 (jpg/jpeg/png) |
| name | string | 是 | 商品名称 |
| description | string | 否 | 商品描述，默认空 |
| price | float | 否 | 商品价格，默认0 |
| category | string | 否 | 商品分类，留空则自动识别 |

**响应参数**:

```json
{
    "status": "success",
    "product_id": "product_001",
    "category": "数码产品",
    "message": "商品 '无线蓝牙耳机' 上传成功，自动分类为 '数码产品'"
}
```

**错误响应**:

```json
{
    "detail": "错误描述信息"
}
```

---

### 1.2 文本搜索商品

**接口地址**: `POST /search/text`

**作用**: 通过文本关键词搜索相似商品，支持价格区间过滤

**调用位置**: `src/app.py` 多模态搜索页面

**请求参数** (JSON Body):

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| query | string | 是 | 搜索关键词 |
| top_k | int | 否 | 返回结果数量，默认5 |
| min_price | float | 否 | 最低价格过滤 |
| max_price | float | 否 | 最高价格过滤 |

**请求示例**:

```json
{
    "query": "无线耳机",
    "top_k": 5,
    "min_price": 100,
    "max_price": 500
}
```

**响应参数**:

```json
{
    "results": [
        {
            "id": "product_001",
            "distance": 0.15,
            "metadata": {
                "name": "无线蓝牙耳机",
                "description": "高品质无线蓝牙5.0耳机，降噪功能，续航30小时",
                "price": 299.0,
                "category": "数码产品",
                "image_path": "./uploads/product_001.jpg"
            }
        }
    ]
}
```

---

### 1.3 以图搜图

**接口地址**: `POST /search/image`

**作用**: 上传图片搜索相似商品

**调用位置**: `src/app.py` 多模态搜索页面

**请求参数** (Multipart Form):

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image | File | 是 | 查询图片文件 |
| top_k | int | 否 | 返回结果数量，默认5 |

**响应参数**:

```json
{
    "results": [
        {
            "id": "product_002",
            "distance": 0.08,
            "metadata": {
                "name": "纯棉T恤",
                "description": "100%纯棉材质，舒适透气",
                "price": 89.0,
                "category": "服装",
                "image_path": "./uploads/product_002.jpg"
            }
        }
    ]
}
```

---

### 1.4 获取分类列表

**接口地址**: `GET /categories`

**作用**: 获取系统支持的所有商品分类标签

**调用位置**: `src/app.py` 商品分类页面

**请求参数**: 无

**响应参数**:

```json
{
    "categories": [
        "数码产品",
        "服装",
        "食品",
        "家居用品",
        "美妆护肤",
        "运动户外",
        "图书",
        "玩具",
        "家电",
        "鞋包"
    ]
}
```

---

### 1.5 获取统计信息

**接口地址**: `GET /stats`

**作用**: 获取数据库中的商品总数

**调用位置**: `src/app.py` 首页统计展示

**请求参数**: 无

**响应参数**:

```json
{
    "total_products": 156
}
```

---

## 二、Agent 工具接口

> 文件位置: `src/tools.py`, `src/agent.py`

### 2.1 product_search 工具

**作用**: 供Qwen Agent调用的商品搜索工具，用于Function Calling

**调用位置**: `src/agent.py` ProductAgent类的run方法

**工具定义**:

```json
{
    "type": "function",
    "function": {
        "name": "product_search",
        "description": "Search for products in the catalog using text query or image",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "搜索关键词"
                },
                "min_price": {
                    "type": "number",
                    "description": "最低价格（可选）"
                },
                "max_price": {
                    "type": "number",
                    "description": "最高价格（可选）"
                },
                "category": {
                    "type": "string",
                    "description": "商品分类过滤（可选）"
                },
                "top_k": {
                    "type": "integer",
                    "description": "返回结果数量，默认5",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    }
}
```

**返回格式**: 字符串格式的商品列表

```
搜索结果：
1. 无线蓝牙耳机
   价格: ¥299.0
   描述: 高品质无线蓝牙5.0耳机
   分类: 数码产品
```

---

### 2.2 Agent 对话接口

**类名**: `ProductAgent`

**方法**: `run(user_message, chat_history) -> str`

**作用**: 处理用户对话，自动判断是否需要调用搜索工具

**调用位置**: `src/app.py` 智能客服页面, `main.py` CLI对话模式

**参数说明**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| user_message | string | 是 | 用户输入的消息 |
| chat_history | List[Dict] | 否 | 历史对话记录 |

**返回值**: Agent的回复文本

---

### 2.3 ReAct Agent 接口

**类名**: `ReActAgent`

**方法**: `run_react(user_message, max_steps) -> str`

**作用**: 使用ReAct推理模式处理用户请求

**调用位置**: `src/agent.py` 独立运行模式

**参数说明**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| user_message | string | 是 | 用户输入的消息 |
| max_steps | int | 否 | 最大推理步数，默认5 |

**返回值**: 最终回答文本

---

## 三、核心模块接口

### 3.1 CLIPFeatureExtractor

> 文件位置: `src/clip_extractor.py`
> 作用: CLIP模型特征提取

#### 3.1.1 get_image_embedding

**作用**: 提取图片的特征向量

**调用位置**: `vector_db.py`, `classifier.py`

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_input | Union[str, Image, List] | 是 | 图片路径/PIL Image/路径列表 |

**返回值**: `np.ndarray` - 归一化的特征向量（单张512维，批量Nx512维）

#### 3.1.2 get_text_embedding

**作用**: 提取文本的特征向量

**调用位置**: `vector_db.py`, `classifier.py`, `agent.py`

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| text_input | Union[str, List[str]] | 是 | 文本字符串或字符串列表 |

**返回值**: `np.ndarray` - 归一化的特征向量

#### 3.1.3 fuse_multimodal

**作用**: 融合图像和文本向量

**调用位置**: `vector_db.py` import_data方法

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_embedding | np.ndarray | 是 | 图像特征向量 |
| text_embedding | np.ndarray | 是 | 文本特征向量 |
| image_weight | float | 否 | 图像权重，默认0.6 |
| text_weight | float | 否 | 文本权重，默认0.4 |
| method | string | 否 | 融合方式：weighted/concat |

**返回值**: `np.ndarray` - 融合后的特征向量

---

### 3.2 ProductVectorDB

> 文件位置: `src/vector_db.py`
> 作用: 向量数据库操作

#### 3.2.1 import_data

**作用**: 批量导入商品数据到向量数据库

**调用位置**: `main.py` import命令, `api.py` upload接口

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_dir | string | 是 | 图片目录路径 |
| json_dir | string | 是 | JSON描述文件目录路径 |
| batch_size | int | 否 | 批量大小，默认32 |

**返回值**: 无（打印导入进度）

#### 3.2.2 search_by_text

**作用**: 通过文本搜索相似商品

**调用位置**: `api.py`, `agent.py`

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| text | string | 是 | 搜索文本 |
| top_k | int | 否 | 返回数量，默认5 |

**返回值**: `List[Dict]` - 商品列表，每项包含id, distance, metadata

#### 3.2.3 search_by_image

**作用**: 通过图片搜索相似商品

**调用位置**: `api.py`, `app.py`

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_path | string | 是 | 图片文件路径 |
| top_k | int | 否 | 返回数量，默认5 |

**返回值**: `List[Dict]` - 商品列表

#### 3.2.4 search_by_price_range

**作用**: 按价格区间筛选商品

**调用位置**: `api.py`

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| min_price | float | 是 | 最低价格 |
| max_price | float | 是 | 最高价格 |
| top_k | int | 否 | 返回数量，默认10 |

**返回值**: `List[Dict]` - 商品列表

#### 3.2.5 get_collection_count

**作用**: 获取数据库中的商品总数

**调用位置**: `api.py` stats接口

**参数**: 无

**返回值**: `int` - 商品数量

---

### 3.3 ZeroShotClassifier

> 文件位置: `src/classifier.py`
> 作用: 零样本商品分类

#### 3.3.1 classify

**作用**: 对图片进行分类，返回Top-K分类结果及置信度

**调用位置**: `api.py` upload接口, `app.py` 商品分类页面

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_path | string | 是 | 图片文件路径 |
| top_k | int | 否 | 返回前K个分类，默认3 |

**返回值**: `List[Tuple[str, float]]` - [(分类名, 相似度分数), ...]

#### 3.3.2 classify_with_threshold

**作用**: 按阈值过滤分类结果

**调用位置**: 内部使用

**参数**:

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| image_path | string | 是 | 图片文件路径 |
| threshold | float | 否 | 相似度阈值，默认0.2 |

**返回值**: `List[str]` - 符合阈值的分类名列表

---

## 四、调用关系图

```
┌─────────────────────────────────────────────────────────────┐
│                        Web界面 (app.py)                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ 商品上传  │  │ 多模态搜索│  │ 商品分类  │  │ 智能客服  │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
└───────┼─────────────┼─────────────┼─────────────┼───────────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI 接口层 (api.py)                    │
│  POST /upload    POST /search/*   GET /categories            │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        ▼               ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│  VectorDB    │ │  Classifier  │ │    Agent     │
│ vector_db.py │ │classifier.py │ │  agent.py    │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       └────────────────┼────────────────┘
                        ▼
              ┌──────────────────┐
              │ CLIP Extractor   │
              │ clip_extractor.py│
              └──────────────────┘
```
