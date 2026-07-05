import os
import yaml
import uuid
from dashvector import Client

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
vec_cfg = cfg["vector_store"]
from core.llm_client import get_text_embedding

# 初始化DashVector客户端
vec_client = Client(
    endpoint=vec_cfg["endpoint"],
    api_key=os.getenv("DASHVECTOR_KEY")
)
coll = vec_client.get_collection(vec_cfg["collection_name"])

# 文本分块参数
CHUNK_SIZE = 800   # 每块最大字符数
CHUNK_OVERLAP = 100  # 块间重叠字符数


def _split_text(text: str) -> list:
    """将长文本按固定大小切分为重叠块，便于向量检索"""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= len(text):
            break
        start = end - CHUNK_OVERLAP
    return chunks


async def run(file_name: str, file_text: str):
    """
    上传企业文档到云端知识库
    流程：文本分块 → 逐块生成向量 → 批量写入DashVector
    """
    # 第一步：将文档文本切分为重叠块
    chunks = _split_text(file_text)

    # 第二步：逐块生成向量并构建插入数据
    docs_to_insert = []
    for i, chunk in enumerate(chunks):
        vec = get_text_embedding(chunk)
        doc_id = f"{file_name}_{uuid.uuid4().hex[:8]}"
        docs_to_insert.append({
            "id": doc_id,
            "vector": vec,
            "fields": {
                "file_name": file_name,
                "text": chunk,
                "chunk_index": i
            }
        })

    # 第三步：批量写入DashVector集合
    coll.insert(docs_to_insert)

    return {
        "tool": "document_upload",
        "file_name": file_name,
        "chunk_count": len(chunks),
        "status": "上传成功，文本已分块并向量化存入知识库"
    }
