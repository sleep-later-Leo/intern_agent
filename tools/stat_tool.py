import os
import yaml
from dashvector import Client

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]

async def run():
    """查询知识库文档统计信息"""
    vec_client = Client(
        endpoint=VEC_CFG["endpoint"],
        api_key=os.getenv("DASHVECTOR_KEY")
    )
    # dashvector v1.0.23: 使用 get() 获取集合
    coll = vec_client.get(VEC_CFG["collection_name"])

    # dashvector v1.0.23: stats() 替代 count()，输出为 CollectionStats 对象
    stats_resp = coll.stats()
    stats_output = stats_resp.output
    # CollectionStats 有属性: total_doc_count, index_completeness, partitions
    total_count = stats_output.total_doc_count if stats_output else 0
    # 使用 1024 维零向量（与 text-embedding-v3 输出维度一致）
    zero_vec = [0.0] * 1024
    resp = coll.query(vector=zero_vec, topk=10, output_fields=["file_name"])
    doc_names = set()

    if resp and resp.output is not None:
        for item in resp.output:
            file_name = item.fields.get("file_name", "未知文档")
            doc_names.add(file_name)

    unique_doc_num = len(doc_names)
    return {
        "tool": "doc_statistics",
        "total_vector_chunk": total_count,
        "unique_document_count": unique_doc_num,
        "tips": "total_vector_chunk是所有文本切片数量，unique_document_count是去重后的独立文档数"
    }