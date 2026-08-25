from core.vector_store import get_vector_store

async def run(file_name: str):
    """根据文档名称删除对应向量数据"""
    # 删除逻辑改走统一抽象接口，返回删除条数
    deleted = await get_vector_store().delete_by_file_name(file_name)
    return {
        "tool": "delete_doc",
        "target_file": file_name,
        "deleted_chunk_count": deleted,
        "msg": f"已删除文档{file_name}对应的{deleted}个文本向量切片"
    }