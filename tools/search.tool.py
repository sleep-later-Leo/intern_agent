import os
import yaml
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

async def run(query: str):
    """根据问题检索知识库Top5相关文档片段"""
    vec = get_text_embedding(query)
    resp = coll.query(
        vector=vec,
        top_k=5,
        include_fields=["text", "file_name"]
    )
    results = []
    for item in resp.output:
        results.append({
            "doc_name": item.fields["file_name"],
            "content": item.fields["text"],
            "score": item.score
        })
    return {
        "tool": "vector_search",
        "query": query,
        "related_docs": results
    }