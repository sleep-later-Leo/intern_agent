"""
本地 Chroma 持久化向量库实现（开发默认）

限制说明：
1. Chroma 嵌入式底层为 SQLite（单写者），uvicorn 启动禁止使用 --workers>1，
   只能单进程运行（--reload 可用，其 watcher 进程不持有应用实例，安全）。
2. Chroma 只保存文本块、元数据、向量，不存储原始 PDF 文件
   （原始文件由 main.py 解析后仅传入文本内容）。
"""
import asyncio
import uuid
import yaml
import chromadb
from chromadb.config import Settings

from core.vector_store.base import VectorStoreBase

# 与全项目一致：相对路径读配置，CWD=项目根目录（本模块为懒 import，首次调用时读取）
with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]

# Chroma 持久化目录（已加入 .gitignore，不入版本库）
CHROMA_PATH = "./data/vector_db"
# 与 DashVector 共用集合名（config/tools.yaml 中 collection_name）
COLLECTION_NAME = VEC_CFG["collection_name"]


class ChromaStore(VectorStoreBase):
    """ChromaPersistentClient 持久化实现。

    同步 SDK 调用统一用 asyncio.to_thread 包装，适配 FastAPI 异步路由；
    cosine 空间下 Chroma 返回距离，对外转换为相似度 score=1-distance，
    与 DashVector 的余弦分数语义对齐。
    """

    def __init__(self, path: str = CHROMA_PATH, collection_name: str = COLLECTION_NAME):
        # 关闭匿名遥测；hnsw:space=cosine 与 DashVector 的距离度量对齐
        self._client = chromadb.PersistentClient(
            path=path,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    async def add_documents(self, documents: list[dict]) -> None:
        ids, embeddings, texts, metadatas = [], [], [], []
        for doc in documents:
            # id 由本实现生成：uuid 保证重复上传同名文档不覆盖旧数据
            #（与 DashVector 不传 id、服务端生成新 id 的追加语义一致）
            ids.append(f"{doc['file_name']}-{uuid.uuid4().hex}")
            embeddings.append(doc["vector"])
            texts.append(doc["text"])
            metadatas.append({"file_name": doc["file_name"]})
        if ids:
            # Chroma SDK 为同步 API，用 asyncio.to_thread 包装避免阻塞事件循环
            await asyncio.to_thread(
                self._collection.add,
                ids=ids,
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
            )

    async def search(self, vector: list[float], topk: int = 5) -> list[dict]:
        result = await asyncio.to_thread(
            self._collection.query,
            query_embeddings=[vector],
            n_results=topk,
            include=["metadatas", "documents", "distances"],
        )
        docs = []
        # Chroma 返回嵌套列表 [[...]]；空库时各列表为空，zip 自然跳过
        # 余弦距离 → 相似度：score = 1 - distance（与 DashVector 分数对齐）
        for meta, text, dist in zip(
            result["metadatas"][0], result["documents"][0], result["distances"][0]
        ):
            docs.append({
                "doc_name": meta["file_name"],
                "content": text,
                "score": 1.0 - dist,
            })
        return docs

    async def delete_by_file_name(self, file_name: str) -> int:
        # Chroma 无按条件删除 API：先按 metadata 过滤取 ids，再批量删除；
        # delete 不返回数量，故以 ids 长度为准（无 DashVector 的 topk=100 上限）
        result = await asyncio.to_thread(
            self._collection.get,
            where={"file_name": file_name},
            include=["metadatas"],  # 不要传 include=[]（API 边界情况）；此处只需 ids
        )
        ids = result["ids"]
        if ids:
            await asyncio.to_thread(self._collection.delete, ids=ids)
        return len(ids)

    async def count(self) -> dict:
        def _count():
            total = self._collection.count()
            # 本地库全量扫描去重文档名：精确值
            #（DashVector 版为 topk=10 零向量采样，是近似值）
            metadatas = self._collection.get(include=["metadatas"])["metadatas"]
            unique = len({m["file_name"] for m in metadatas if m and "file_name" in m})
            return {"total_vector_chunk": total, "unique_document_count": unique}
        return await asyncio.to_thread(_count)
