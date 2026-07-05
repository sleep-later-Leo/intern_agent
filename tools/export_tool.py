import os
from datetime import datetime


async def run(question: str, answer: str, reference_docs: list):
    """
    将本次问答记录及引用的参考文档导出为Markdown文件
    保存至 exports/ 目录，文件名带时间戳便于追溯
    """
    # 确保导出目录存在
    export_dir = "exports"
    os.makedirs(export_dir, exist_ok=True)

    # 生成带时间戳的文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_question = question[:30].replace(" ", "_").replace("/", "_")
    file_name = f"qa_{timestamp}_{safe_question}.md"
    file_path = os.path.join(export_dir, file_name)

    # 构建Markdown内容
    lines = []
    lines.append(f"# 问答记录\n")
    lines.append(f"**导出时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"---\n")
    lines.append(f"## 用户提问\n\n{question}\n")
    lines.append(f"---\n")
    lines.append(f"## AI回答\n\n{answer}\n")

    if reference_docs:
        lines.append(f"---\n")
        lines.append(f"## 参考文档\n")
        for i, doc in enumerate(reference_docs, 1):
            lines.append(f"{i}. {doc}\n")

    # 写入文件
    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines(lines)

    return {
        "tool": "export_qa_record",
        "file_name": file_name,
        "file_path": os.path.abspath(file_path),
        "status": "导出成功"
    }
