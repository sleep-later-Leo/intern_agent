"""
云端 DashVector 向量库实现（.env 设 VECTOR_STORE_TYPE=dashvector 启用）

原 tools/*_tool.py 中 4 个工具的 DashVector 业务逻辑原样迁移于此，未删减：
- 客户端初始化（Client + get 集合）
- Doc 对象构造插入（v1.0.23 必须 Doc 对象，dict 会报 -2999）
- 零向量 query 的删除/统计采样逻辑（1024 维，topk 上限保留原值）
- stats() 替代 count()（v1.0.23）
"""
import os
import yaml
from dashvector import Client, Doc

from core.vector_store.base import VectorStoreBase

# 与全项目一致：相对路径读配置，CWD=项目根目录
with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]


class DashVectorStore(VectorStoreBase):
    """DashVector 云端实现。

    DashVector SDK 为同步调用，原工具即为 async 函数内直接同步调用，
    此处保持同步调用不包 to_thread，忠实原行为。
    """

    def __init__(self):
        # 原 4 个工具 run() 内的客户端初始化，迁移到单例构造（每进程仅建连一次）
        self._vec_client = Client(
            endpoint=VEC_CFG["endpoint"],
            api_key=os.getenv("DASHVECTOR_KEY")
        )
        # 兼容新旧双版本自动适配
        # dashvector v1.0.23: 使用 get() 获取集合
        self._coll = self._vec_client.get(VEC_CFG["collection_name"])

    async def add_documents(self, documents: list[dict]) -> None:
        insert_list = []
        for doc in documents:
            # dashvector v1.0.23: 必须使用 Doc 对象，dict 格式会返回 -2999 错误
            # 不传 id，由服务端生成（与 Chroma 侧 uuid 自生成语义一致：重复上传=追加）
            insert_list.append(Doc(
                vector=doc["vector"],
                fields={
                    "text": doc["text"],
                    "file_name": doc["file_name"]
                }
            ))
        # 批量插入向量库
        if insert_list:
            self._coll.insert(insert_list)

    async def search(self, vector: list[float], topk: int = 5) -> list[dict]:
        resp = self._coll.query(
            vector=vector,
            topk=topk,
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
        return results

    async def delete_by_file_name(self, file_name: str) -> int:
        # 使用 1024 维零向量（与 text-embedding-v3 输出维度一致）
        # 注意：topk 上限 100，单文档切片 >100 时仅删前 100 条（原逻辑的既有限制，保持原样）
        zero_vec = [0.0] * 1024
        resp = self._coll.query(vector=zero_vec, topk=100, output_fields=["file_name"])
        delete_ids = []
        if resp and resp.output is not None:
            for item in resp.output:
                if item.fields.get("file_name") == file_name:
                    delete_ids.append(item.id)
        if delete_ids:
            self._coll.delete(ids=delete_ids)
        return len(delete_ids)

    async def count(self) -> dict:
        # dashvector v1.0.23: stats() 替代 count()，输出为 CollectionStats 对象
        stats_resp = self._coll.stats()
        stats_output = stats_resp.output
        # CollectionStats 有属性: total_doc_count, index_completeness, partitions
        total_count = stats_output.total_doc_count if stats_output else 0
        # 使用 1024 维零向量（与 text-embedding-v3 输出维度一致）
        # topk=10 采样去重文档名：近似值（Chroma 版为全量精确去重）
        zero_vec = [0.0] * 1024
        resp = self._coll.query(vector=zero_vec, topk=10, output_fields=["file_name"])
        doc_names = set()
        if resp and resp.output is not None:
            for item in resp.output:
                file_name = item.fields.get("file_name", "未知文档")
                doc_names.add(file_name)

        unique_doc_num = len(doc_names)
        return {
            "total_vector_chunk": total_count,
            "unique_document_count": unique_doc_num
        }
