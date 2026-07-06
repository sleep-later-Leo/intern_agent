import os
import yaml
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量与配置
load_dotenv()
with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

llm_cfg = cfg["llm"]
embedding_cfg = cfg["embedding"]

# 初始化阿里云百炼兼容OpenAI客户端
client = OpenAI(
    base_url=llm_cfg["base_url"],
    api_key=os.getenv("DASHSCOPE_KEY")
)

def llm_chat(messages: list, tools: list = None):
    """通用对话接口，支持Function Calling"""
    params = {
        "model": llm_cfg["model_name"],
        "messages": messages,
        "tool_choice": "auto"
    }
    if tools:
        params["tools"] = tools
    resp = client.chat.completions.create(**params)
    return resp.choices[0].message


def llm_chat_stream(messages: list, tools: list = None):
    """
    流式对话接口，逐 token 返回
    用于 SSE 实时推送场景，配合 agent_run_stream 使用
    """
    params = {
        "model": llm_cfg["model_name"],
        "messages": messages,
        "stream": True
    }
    if tools:
        params["tools"] = tools
        params["tool_choice"] = "auto"
    stream = client.chat.completions.create(**params)
    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content

def get_text_embedding(text: str):
    """调用百炼向量接口生成文本向量"""
    resp = client.embeddings.create(
        model=embedding_cfg["model_name"],
        input=text
    )
    return resp.data[0].embedding