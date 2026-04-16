import argparse
import os
import sys
import subprocess
from pathlib import Path

# 确保项目根目录在 Python 路径中
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))


def run_api():
    """启动 FastAPI 服务"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)
    subprocess.run(
        [sys.executable, "-m", "uvicorn", "src.api:app", "--reload", "--host", "0.0.0.0", "--port", "8000"],
        cwd=str(ROOT_DIR),
        env=env
    )


def run_streamlit():
    """启动 Streamlit UI"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "src/app.py"],
        cwd=str(ROOT_DIR),
        env=env
    )


def run_import(data_dir: str, style_dir: str):
    """导入数据到向量数据库"""
    from src.vector_db import ProductVectorDB
    db = ProductVectorDB()
    db.import_data(data_dir, style_dir)
    print(f"Import complete. Total products: {db.get_collection_count()}")


def run_chat():
    """启动命令行对话"""
    from dotenv import load_dotenv
    from src.agent import ProductAgent

    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("Error: 请在 .env 文件中设置 DASHSCOPE_API_KEY")
        print("1. 复制 .env.example 为 .env")
        print("2. 在阿里云 DashScope 获取 API Key")
        print("3. 将 API Key 填入 .env 文件")
        return

    agent = ProductAgent(api_key=api_key)
    print("智能客服已启动，输入 'quit' 退出\n")

    while True:
        user_input = input("You: ")
        if user_input.lower() == "quit":
            break
        response = agent.run(user_input)
        print(f"\nAgent: {response}\n")


def main():
    parser = argparse.ArgumentParser(description="商品智能目录系统")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("api", help="启动 FastAPI 服务 (http://localhost:8000)")
    subparsers.add_parser("ui", help="启动 Streamlit Web 界面")
    subparsers.add_parser("chat", help="启动命令行对话")

    import_parser = subparsers.add_parser("import", help="导入数据到向量数据库")
    import_parser.add_argument("--data", default="./data", help="图片目录路径")
    import_parser.add_argument("--style", default="./styles", help="JSON 描述文件目录路径")

    args = parser.parse_args()

    if args.command == "api":
        run_api()
    elif args.command == "ui":
        run_streamlit()
    elif args.command == "chat":
        run_chat()
    elif args.command == "import":
        run_import(args.data, args.style)
    else:
        print("=" * 50)
        print("        商品智能目录系统")
        print("=" * 50)
        print()
        print("使用方法:")
        print("  python main.py import   # 导入数据")
        print("  python main.py api      # 启动 API 服务")
        print("  python main.py ui       # 启动 Web 界面")
        print("  python main.py chat     # 命令行对话")
        print()


if __name__ == "__main__":
    main()
