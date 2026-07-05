import os
import yaml
from dashvector import Client

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
vec_cfg = cfg["vector_store"]

# 初始化DashVector客户端
vec_client = Client(
    endpoint=vec_cfg["endpoint"],
    api_key=os.getenv("DASHVECTOR_KEY")
)
coll = vec_client.get_collection(vec_cfg["collection_name"])


async def run():
    """
    查询知识库统计信息：文档总数、文本块总量
    通过遍历集合内全部向量并按file_name去重得到文档数
    """
    # 获取集合基础统计（向量总量即文本块总量）
    stats = coll.get_stats()

    # 扫描全部向量，按文件名去重统计文档数量
    doc_names = set()
    # 使用scan接口遍历全量数据（每次最多取1000条）
    next_token = None
    while True:
        result = coll.scan(limit=1000, next_token=next_token)
        for item in result.output:
            doc_names.add(item.fields.get("file_name", "unknown"))
        if not result.next_token:
            break
        next_token = result.next_token

    return {
        "tool": "doc_statistics",
        "total_docs": len(doc_names),
        "total_chunks": stats.get("total", 0),
        "doc_list": sorted(list(doc_names))
    }
