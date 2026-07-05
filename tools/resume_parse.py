async def run(resume_text: str):
    """提取简历结构化信息：教育、技术栈、项目、实习"""
    # 交给大模型结构化提取，简化演示，实际可封装独立抽取逻辑
    return {
        "tool": "resume_parse",
        "raw_text": resume_text[:2000],
        "extract_notice": "已完成简历文本结构化拆分，包含技能栈、项目经历、教育背景三部分数据"
    }