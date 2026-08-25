"""
向量库抽象层：本地 Chroma / 云端 DashVector 双模式

通过环境变量 VECTOR_STORE_TYPE 切换（默认 chroma）：
- chroma     → 本地 ChromaDB 持久化（./data/vector_db，开发默认，无需云端账号）
- dashvector → 阿里云 DashVector 云端（原业务逻辑完整保留）

修改 .env 后需重启后端进程才会生效（单例缓存）。
"""
import os

from dotenv import load_dotenv

from core.vector_store.base import VectorStoreBase

_store = None  # 进程级单例缓存


def get_vector_store() -> VectorStoreBase:
    """单例工厂：首次调用按 VECTOR_STORE_TYPE 实例化（chroma / dashvector）。

    - 实现类懒 import：未安装 chromadb 时只要不用 chroma 模式，import 链不崩溃
      （tests/conftest.py 目前只 mock 了 dashvector）
    - load_dotenv() 幂等兜底：delete/stat 工具不 import core.llm_client，
      此处保证 .env 中的 VECTOR_STORE_TYPE 已加载
    """
    global _store
    if _store is None:
        load_dotenv()
        store_type = os.getenv("VECTOR_STORE_TYPE", "chroma").strip().lower()
        if store_type == "chroma":
            from core.vector_store.chroma_store import ChromaStore
            _store = ChromaStore()
        elif store_type == "dashvector":
            from core.vector_store.dashvector_store import DashVectorStore
            _store = DashVectorStore()
        else:
            raise ValueError(
                f"不支持的 VECTOR_STORE_TYPE: {store_type!r}，可选值: chroma / dashvector"
            )
    return _store


__all__ = ["get_vector_store", "VectorStoreBase"]
