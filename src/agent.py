import json
import re
import sys
from pathlib import Path
from typing import List, Dict, Optional, Callable
from openai import OpenAI

# 添加项目根目录到路径
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.tools import TOOLS
from src.vector_db import ProductVectorDB


class ProductAgent:
    def __init__(self, api_key: str, base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1",
                 model: str = "qwen-plus"):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.db = ProductVectorDB()
        self.system_prompt = """你是一个专业的电商客服Agent。你可以帮助用户搜索商品、回答商品相关问题。

使用ReAct模式进行推理：
Thought: 分析用户意图，思考需要什么信息
Action: 调用工具获取信息
Observation: 观察工具返回结果
Final Answer: 基于结果给出最终回复

请用中文回答，保持友好专业的客服态度。"""

    def product_search(self, query: str, min_price: Optional[float] = None,
                       max_price: Optional[float] = None, category: Optional[str] = None,
                       top_k: int = 5) -> str:
        results = self.db.search_by_text(query, top_k=top_k)

        if min_price is not None or max_price is not None:
            results = [r for r in results if r.get("metadata")]
            if min_price is not None:
                results = [r for r in results if r["metadata"].get("price", 0) >= min_price]
            if max_price is not None:
                results = [r for r in results if r["metadata"].get("price", 0) <= max_price]

        if category:
            results = [r for r in results if r.get("metadata", {}).get("category") == category]

        if not results:
            return "未找到符合条件的商品"

        output = "搜索结果：\n"
        for i, r in enumerate(results, 1):
            meta = r.get("metadata", {})
            output += f"{i}. {meta.get('name', '未知商品')}\n"
            output += f"   价格: ¥{meta.get('price', 'N/A')}\n"
            output += f"   描述: {meta.get('description', 'N/A')}\n"
            output += f"   分类: {meta.get('category', 'N/A')}\n\n"
        return output

    def run(self, user_message: str, chat_history: List[Dict] = None) -> str:
        messages = [{"role": "system", "content": self.system_prompt}]

        if chat_history:
            messages.extend(chat_history)

        messages.append({"role": "user", "content": user_message})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto"
        )

        response_message = response.choices[0].message

        if response_message.tool_calls:
            messages.append(response_message)

            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)

                if function_name == "product_search":
                    function_result = self.product_search(**function_args)
                else:
                    function_result = "Unknown function"

                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "content": function_result,
                })

            final_response = self.client.chat.completions.create(
                model=self.model,
                messages=messages
            )
            return final_response.choices[0].message.content

        return response_message.content


class ReActAgent(ProductAgent):
    def parse_react_output(self, text: str) -> Dict:
        thought_match = re.search(r"Thought:\s*(.*?)(?=Action:|Final Answer:|$)", text, re.DOTALL)
        action_match = re.search(r"Action:\s*(.*?)(?=Observation:|Final Answer:|$)", text, re.DOTALL)
        final_match = re.search(r"Final Answer:\s*(.*?)$", text, re.DOTALL)

        result = {
            "thought": thought_match.group(1).strip() if thought_match else None,
            "action": action_match.group(1).strip() if action_match else None,
            "final_answer": final_match.group(1).strip() if final_match else None
        }

        if result["action"]:
            try:
                action_json = json.loads(result["action"])
                result["action_parsed"] = action_json
            except json.JSONDecodeError:
                result["action_parsed"] = None

        return result

    def run_react(self, user_message: str, max_steps: int = 5) -> str:
        messages = [
            {"role": "system", "content": self.system_prompt + "\n请使用以下格式进行推理：\nThought: <思考>\nAction: <JSON格式的工具调用>\nObservation: <工具返回结果>\n...\nFinal Answer: <最终回答>"},
            {"role": "user", "content": user_message}
        ]

        for step in range(max_steps):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages
            )

            output = response.choices[0].message.content
            parsed = self.parse_react_output(output)

            if parsed["final_answer"]:
                return parsed["final_answer"]

            if parsed["action_parsed"]:
                func_name = parsed["action_parsed"].get("name")
                func_args = parsed["action_parsed"].get("arguments", {})

                if func_name == "product_search":
                    observation = self.product_search(**func_args)
                else:
                    observation = "Unknown action"

                messages.append({"role": "assistant", "content": output})
                messages.append({"role": "user", "content": f"Observation: {observation}"})

        return "抱歉，我无法完成您的请求，请尝试更具体的描述。"


if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()

    agent = ProductAgent(api_key=os.getenv("DASHSCOPE_API_KEY", ""))
    print("Agent initialized. Type 'quit' to exit.")

    while True:
        user_input = input("\nYou: ")
        if user_input.lower() == "quit":
            break
        response = agent.run(user_input)
        print(f"\nAgent: {response}")
