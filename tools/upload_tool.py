import os
import yaml
from dashvector import Client, Doc
from core.llm_client import get_text_embedding

# 仅加载配置，不在模块初始化时创建向量库实例
with open("config/tools.yaml", "r", encoding="utf-8") as f:
    GLOBAL_CFG = yaml.safe_load(f)
VEC_CFG = GLOBAL_CFG["vector_store"]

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
    # 把向量库初始化放到函数内部，启动导入时不会执行
    vec_client = Client(
        endpoint=VEC_CFG["endpoint"],
        api_key=os.getenv("DASHVECTOR_KEY")
    )
    # 兼容新旧双版本自动适配
    # dashvector v1.0.23: 使用 get() 获取集合
    coll = vec_client.get(VEC_CFG["collection_name"])

    chunks = split_text(file_text)
    insert_list = []
    for chunk in chunks:
        vec = get_text_embedding(chunk)
        # dashvector v1.0.23: 必须使用 Doc 对象，dict 格式会返回 -2999 错误
        insert_list.append(Doc(
            vector=vec,
            fields={
                "text": chunk,
                "file_name": file_name
            }
        ))
    # 批量插入向量库
    if insert_list:
        coll.insert(insert_list)
    return {
        "tool": "document_upload",
        "file_name": file_name,
        "chunk_num": len(chunks),
        "msg": f"文档{file_name}已拆分{len(chunks)}个文本块存入知识库"
    }