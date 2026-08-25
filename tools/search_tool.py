from core.llm_client import get_text_embedding
from core.vector_store import get_vector_store

async def run(query: str):
    """根据问题检索知识库Top5相关文档片段"""
    vec = get_text_embedding(query)
    # 向量检索改走统一抽象接口，返回结构保持原样
    results = await get_vector_store().search(vec, 5)
    return {
        "tool": "vector_search",
        "query": query,
        "related_docs": results
    }