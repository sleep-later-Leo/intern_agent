"""
向量库统一抽象接口

本地 Chroma / 云端 DashVector 双实现共同遵守的契约：
- 全部为异步接口，Chroma 实现内部用 asyncio.to_thread 包装同步 SDK 调用
- 返回结构统一为纯 dict / 基础类型，上层（agent_scheduler、前端）不感知具体向量库
"""
from abc import ABC, abstractmethod


class VectorStoreBase(ABC):
    """向量库抽象基类，定义 4 个统一异步接口"""

    @abstractmethod
    async def add_documents(self, documents: list[dict]) -> None:
        """批量写入文本块。

        documents 每项：{"vector": list[float], "text": str, "file_name": str}
        id 由实现内部生成（重复上传=追加，不做去重覆盖）
        """

    @abstractmethod
    async def search(self, vector: list[float], topk: int = 5) -> list[dict]:
        """向量相似检索。

        返回 [{"doc_name": str, "content": str, "score": float}]，
        score 为余弦相似度（越大越相似），与 DashVector 分数语义对齐
        """

    @abstractmethod
    async def delete_by_file_name(self, file_name: str) -> int:
        """按文件名删除该文档的全部相关向量，返回删除条数"""

    @abstractmethod
    async def count(self) -> dict:
        """知识库统计。

        返回 {"total_vector_chunk": int, "unique_document_count": int}
        """
