import json
import yaml
from core.llm_client import llm_chat, llm_chat_stream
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

# 工具中文名映射，用于流式状态提示
TOOL_CN_NAMES = {
    "document_upload": "文档上传入库",
    "vector_search": "知识库语义检索",
    "doc_statistics": "文档统计查询",
    "export_qa_record": "问答记录导出",
    "delete_doc": "文档删除",
    "resume_parse": "简历信息解析",
    "jd_parse": "岗位JD解析",
    "resume_match": "人岗匹配诊断",
    "resume_optimize": "简历措辞优化",
    "generate_interview_question": "面试题生成"
}


async def agent_run(user_query: str, file_text: str = None, file_name: str = None):
    """
    Agent主调度循环（一次性返回模式）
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
        messages.append(msg.model_dump())  # assistant 消息只添加一次
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)  # json.loads 替代 eval，安全
            func = tool_mapping[tool_name]
            tool_result = await func(**args)
            # 将工具执行结果回填对话上下文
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


async def agent_run_stream(user_query: str, file_text: str = None, file_name: str = None):
    """
    Agent主调度循环（SSE 流式模式）
    通过 async generator 逐事件推送：状态提示 → 工具进度 → Token 流 → 完成
    """
    messages = [{"role": "user", "content": user_query}]
    loop_count = 0

    if file_text and file_name:
        messages.append({
            "role": "system",
            "content": f"本次上传文档：{file_name}，文档内容：{file_text[:6000]}"
        })

    while loop_count < MAX_LOOP:
        loop_count += 1

        # 第一轮：判断是否需要工具调用（非流式，快速）
        yield f"data: {json.dumps({'event': 'status', 'data': f'正在分析你的需求... (第{loop_count}轮)'}, ensure_ascii=False)}\n\n"

        msg = llm_chat(messages, ALL_TOOLS)

        # 无工具调用 → 最终回答，直接流式输出已有的回答内容
        if not msg.tool_calls:
            # 直接 yield 已有的非流式回答，避免重复调用 LLM
            yield f"data: {json.dumps({'event': 'token', 'data': msg.content}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'event': 'done', 'data': ''}, ensure_ascii=False)}\n\n"
            return

        # 有工具调用 → 逐个执行并推送进度
        messages.append(msg.model_dump())  # assistant 消息只添加一次
        for tool_call in msg.tool_calls:
            tool_name = tool_call.function.name
            cn_name = TOOL_CN_NAMES.get(tool_name, tool_name)

            # 推送工具开始事件
            yield f"data: {json.dumps({'event': 'tool_start', 'data': cn_name}, ensure_ascii=False)}\n\n"

            # 执行工具
            try:
                args = json.loads(tool_call.function.arguments)  # json.loads 替代 eval
                func = tool_mapping[tool_name]
                tool_result = await func(**args)
            except Exception as e:
                tool_result = {"error": str(e)}

            # 推送工具完成事件（含结果摘要）
            result_summary = _summarize_result(tool_name, tool_result)
            yield f"data: {json.dumps({'event': 'tool_done', 'data': result_summary}, ensure_ascii=False)}\n\n"

            # 回填对话上下文
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": str(tool_result)
            })

    # 超限
    yield f"data: {json.dumps({'event': 'error', 'data': '工具调用次数已达上限，请简化你的需求'}, ensure_ascii=False)}\n\n"


def _summarize_result(tool_name: str, result: dict) -> str:
    """从工具返回结果中提取一句话摘要，用于前端进度展示"""
    if isinstance(result, dict):
        # 错误优先展示
        if "error" in result:
            return f"{tool_name} 执行失败: {result['error'][:80]}"
        # 优先取 msg / status / generate_notice 等字段
        for key in ("msg", "status", "generate_notice", "extract_notice",
                     "diagnose_notice", "optimize_notice", "tips"):
            if key in result:
                return str(result[key])
        # 简历匹配：取总分
        if "overall_score" in result:
            return f"匹配度: {result['overall_score']}分"
        # 搜索：取文档数
        if "related_docs" in result:
            return f"检索到 {len(result['related_docs'])} 条相关文档"
        # 删除：取删除数量
        if "deleted_chunk_count" in result:
            return f"已删除 {result['deleted_chunk_count']} 条向量数据"
    return f"{tool_name} 执行完成"
