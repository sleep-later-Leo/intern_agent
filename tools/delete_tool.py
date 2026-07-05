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


async def run(file_name: str):
    """
    按文件名删除知识库中对应的全部向量数据
    流程：扫描找到匹配文档的所有向量ID → 批量删除
    """
    # 第一步：按file_name扫描所有匹配的向量ID
    ids_to_delete = []
    next_token = None
    while True:
        result = coll.scan(limit=1000, next_token=next_token)
        for item in result.output:
            if item.fields.get("file_name") == file_name:
                ids_to_delete.append(item.id)
        if not result.next_token:
            break
        next_token = result.next_token

    # 第二步：若未找到匹配文档则提前返回
    if not ids_to_delete:
        return {
            "tool": "delete_doc",
            "file_name": file_name,
            "deleted_count": 0,
            "status": "未找到该文档的向量数据，无需删除"
        }

    # 第三步：批量删除匹配的向量
    coll.delete(ids_to_delete)

    return {
        "tool": "delete_doc",
        "file_name": file_name,
        "deleted_count": len(ids_to_delete),
        "status": f"已删除 {len(ids_to_delete)} 条向量数据"
    }
