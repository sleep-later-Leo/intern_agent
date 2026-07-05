import os
import yaml
from dashvector import Client

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]

async def run(file_name: str):
    """根据文档名称删除对应向量数据"""
    vec_client = Client(
        endpoint=VEC_CFG["endpoint"],
        api_key=os.getenv("DASHVECTOR_KEY")
    )
    # dashvector v1.0.23: 使用 get() 获取集合
    coll = vec_client.get(VEC_CFG["collection_name"])

    # 使用 1024 维零向量（与 text-embedding-v3 输出维度一致）
    zero_vec = [0.0] * 1024
    resp = coll.query(vector=zero_vec, topk=100, output_fields=["file_name"])
    delete_ids = []
    if resp and resp.output is not None:
        for item in resp.output:
            if item.fields.get("file_name") == file_name:
                delete_ids.append(item.id)
    if delete_ids:
        coll.delete(ids=delete_ids)
    return {
        "tool": "delete_doc",
        "target_file": file_name,
        "deleted_chunk_count": len(delete_ids),
        "msg": f"已删除文档{file_name}对应的{len(delete_ids)}个文本向量切片"
    }