import yaml
from core.llm_client import llm_chat
from tools import (
    upload_tool, search_tool, stat_tool, export_tool, delete_tool,
    resume_parse, jd_parse, match_tool, resume_optimize, interview_tool
)

# 读取全部工具定义
with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
ALL_TOOLS = cfg["tools"]
MAX_LOOP = cfg["llm"]["max_loop"]

# 工具映射表：工具名 → 对应执行函数
tool_mapping = {
    "document_upload": upload_tool.run,
    "vector_search": search_tool.run,
    "doc_statistics": stat_tool.run,
    "export_qa_record": export_tool.run,
    "delete_doc": delete_tool.run,
    "resume_parse": resume_parse.run,
    "jd_parse": jd_parse.run,
    "resume_match": match_tool.run,
    "resume_optimize": resume_optimize.run,
    "generate_interview_question": interview_tool.run
}

async def agent_run(user_query: str, file_text: str = None, file_name: str = None):
    """
    Agent主调度循环
    :param user_query: 用户提问文本
    :param file_text: 上传文档文本（知识库/简历上传时传入）
    :param file_name: 上传文档名称
    """
    messages = [{"role": "user", "content": user_query}]
    loop_count = 0

    # 首次携带上传文件信息
    if file_text and file_name:
        messages.append({
            "role": "system",
            "content": f"本次上传文档：{file_name}，文档内容：{file_text[:6000]}"
        })

    while loop_count < MAX_LOOP:
        loop_count += 1
        # 调用大模型，判断是否需要调用工具
        msg = llm_chat(messages, ALL_TOOLS)
        # 无工具调用，直接返回最终回答
        if not msg.tool_calls:
            return {
                "success": True,
                "answer": msg.content,
                "loop_times": loop_count
            }
        # 执行工具
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            args = eval(tool_call.function.arguments)
            func = tool_mapping[tool_name]
            tool_result = await func(**args)
            # 将工具执行结果回填对话上下文
            messages.append(msg.model_dump())
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": str(tool_result)
            })
    # 达到最大循环限制，终止
    return {
        "success": False,
        "answer": "工具调用次数已达上限，请简化你的需求重新提问",
        "loop_times": loop_count
    }