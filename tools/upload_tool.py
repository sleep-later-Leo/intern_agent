from core.llm_client import get_text_embedding
from core.vector_store import get_vector_store

# 文本分块工具
def split_text(text: str, chunk_size: int = 500, overlap: int = 80):
    chunks = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = min(start + chunk_size, text_len)
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

async def run(file_name: str, file_text: str):
    """上传文档，切片+向量化入库"""
    chunks = split_text(file_text)
    # 切片 + embedding 逻辑 100% 原样保留，仅向量库写入改走统一抽象接口
    # （本地 Chroma / 云端 DashVector 由 .env 的 VECTOR_STORE_TYPE 决定）
    documents = []
    for chunk in chunks:
        vec = get_text_embedding(chunk)
        documents.append({
            "vector": vec,
            "text": chunk,
            "file_name": file_name
        })
    await get_vector_store().add_documents(documents)
    return {
        "tool": "document_upload",
        "file_name": file_name,
        "chunk_num": len(chunks),
        "msg": f"文档{file_name}已拆分{len(chunks)}个文本块存入知识库"
    }