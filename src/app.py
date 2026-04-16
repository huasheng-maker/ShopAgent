import streamlit as st
import os
import json
from pathlib import Path
from PIL import Image
from dotenv import load_dotenv

load_dotenv()

from vector_db import ProductVectorDB
from classifier import ZeroShotClassifier
from agent import ProductAgent

st.set_page_config(page_title="智能商品目录系统", page_icon="🛒", layout="wide")

@st.cache_resource
def init_components():
    db = ProductVectorDB()
    classifier = ZeroShotClassifier()
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    agent = ProductAgent(api_key=api_key) if api_key else None
    return db, classifier, agent

db, classifier, agent = init_components()

st.title("智能商品目录系统")

tab1, tab2, tab3, tab4 = st.tabs(["商品上传", "多模态搜索", "商品分类", "智能客服"])

with tab1:
    st.header("上传新商品")
    with st.form("upload_form"):
        uploaded_image = st.file_uploader("上传商品图片", type=["jpg", "jpeg", "png"])
        name = st.text_input("商品名称")
        description = st.text_area("商品描述")
        price = st.number_input("价格", min_value=0.0, step=0.01)
        category = st.text_input("分类（留空自动识别）")

        submitted = st.form_submit_button("上传")

        if submitted and uploaded_image:
            upload_dir = Path("./uploads")
            upload_dir.mkdir(exist_ok=True)

            product_id = f"product_{len(list(upload_dir.glob('*')))}"
            image_path = upload_dir / f"{product_id}.jpg"
            with open(image_path, "wb") as f:
                f.write(uploaded_image.getbuffer())

            if not category:
                categories = classifier.classify(str(image_path), top_k=1)
                auto_category = categories[0][0] if categories else "未分类"
                st.info(f"自动识别分类: {auto_category}")
                category = auto_category

            metadata = {"name": name, "description": description, "price": price, "category": category}
            json_path = upload_dir / f"{product_id}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, ensure_ascii=False)

            st.success(f"商品 '{name}' 上传成功！")

with tab2:
    st.header("多模态搜索")
    search_type = st.radio("搜索方式", ["文本搜索", "以图搜图"])

    if search_type == "文本搜索":
        query = st.text_input("输入搜索关键词")
        col1, col2 = st.columns(2)
        with col1:
            min_price = st.number_input("最低价格", min_value=0.0, value=0.0)
        with col2:
            max_price = st.number_input("最高价格", min_value=0.0, value=99999.0)

        if st.button("搜索") and query:
            results = db.search_by_text(query, top_k=5)
            st.subheader("搜索结果")
            for r in results:
                meta = r.get("metadata", {})
                with st.expander(f"{meta.get('name', '未知')} - ¥{meta.get('price', 'N/A')}"):
                    st.write(f"**描述:** {meta.get('description', 'N/A')}")
                    st.write(f"**分类:** {meta.get('category', 'N/A')}")
                    if meta.get("image_path"):
                        try:
                            st.image(meta["image_path"], width=200)
                        except:
                            pass

    else:
        query_image = st.file_uploader("上传搜索图片", type=["jpg", "jpeg", "png"], key="search_img")
        if st.button("搜索图片") and query_image:
            temp_path = "temp_search.jpg"
            with open(temp_path, "wb") as f:
                f.write(query_image.getbuffer())

            results = db.search_by_image(temp_path, top_k=5)
            st.subheader("相似商品")
            for r in results:
                meta = r.get("metadata", {})
                with st.expander(f"{meta.get('name', '未知')} - 相似度: {1 - r.get('distance', 0):.2%}"):
                    st.write(f"**价格:** ¥{meta.get('price', 'N/A')}")
                    st.write(f"**描述:** {meta.get('description', 'N/A')}")

with tab3:
    st.header("商品分类识别")
    classify_image = st.file_uploader("上传图片进行分类", type=["jpg", "jpeg", "png"], key="classify_img")

    if classify_image:
        col1, col2 = st.columns(2)
        with col1:
            st.image(classify_image, caption="上传的图片", width=300)

        temp_path = "temp_classify.jpg"
        with open(temp_path, "wb") as f:
            f.write(classify_image.getbuffer())

        with col2:
            results = classifier.classify(temp_path, top_k=5)
            st.subheader("分类结果")
            for cat, score in results:
                st.progress(score, text=f"{cat}: {score:.2%}")

with tab4:
    st.header("智能客服")
    if not agent:
        st.warning("请设置 DASHSCOPE_API_KEY 环境变量以启用智能客服功能")
    else:
        if "messages" not in st.session_state:
            st.session_state.messages = []

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        if prompt := st.chat_input("请输入您的问题..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                with st.spinner("思考中..."):
                    response = agent.run(prompt, chat_history=st.session_state.messages[:-1])
                st.markdown(response)
            st.session_state.messages.append({"role": "assistant", "content": response})
