from core.vector_store import get_vector_store

async def run():
    """查询知识库文档统计信息"""
    # 统计逻辑改走统一抽象接口，返回字段保持原样
    stats = await get_vector_store().count()
    return {
        "tool": "doc_statistics",
        "total_vector_chunk": stats["total_vector_chunk"],
        "unique_document_count": stats["unique_document_count"],
        "tips": "total_vector_chunk是所有文本切片数量，unique_document_count是去重后的独立文档数"
    }