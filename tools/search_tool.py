import os
import yaml
from dashvector import Client
from core.llm_client import get_text_embedding

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]

async def run(query: str):
    """根据问题检索知识库Top5相关文档片段"""
    vec_client = Client(
        endpoint=VEC_CFG["endpoint"],
        api_key=os.getenv("DASHVECTOR_KEY")
    )
    # dashvector v1.0.23: 使用 get() 获取集合
    coll = vec_client.get(VEC_CFG["collection_name"])

    vec = get_text_embedding(query)
    resp = coll.query(
        vector=vec,
        topk=5,
        output_fields=["text", "file_name"]
    )
    results = []
    if resp and resp.output is not None:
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