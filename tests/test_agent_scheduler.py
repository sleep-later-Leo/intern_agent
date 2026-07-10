"""
agent_scheduler 模块的单元测试
覆盖 agent_run、agent_run_stream、_summarize_result 三个核心函数

依赖：conftest.py 预置的 sys.modules mock 已生效，
      import 被测模块不会触发真实的 API 初始化。
"""
import json
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

# conftest.py 已 mock 外部依赖，可以直接 import
from core import agent_scheduler


# ═══════════════════════════════════════════════════════════════
# _summarize_result 函数测试
# ═══════════════════════════════════════════════════════════════

class TestSummarizeResult:
    """_summarize_result — 工具结果摘要提取器"""

    def test_错误字段优先展示(self):
        """dict 含 error 键 → 优先返回错误摘要"""
        result = agent_scheduler._summarize_result(
            "vector_search", {"error": "向量库连接超时"}
        )
        assert "连接超时" in result
        assert "vector_search" in result

    def test_msg字段直接返回(self):
        """dict 含 msg → 直接返回其值"""
        result = agent_scheduler._summarize_result(
            "document_upload", {"msg": "文档已拆分5个文本块存入知识库"}
        )
        assert result == "文档已拆分5个文本块存入知识库"

    def test_generate_notice字段返回(self):
        """dict 含 generate_notice → 返回其值"""
        result = agent_scheduler._summarize_result(
            "generate_interview_question",
            {"generate_notice": "已生成5道面试题"}
        )
        assert result == "已生成5道面试题"

    def test_overall_score返回匹配度(self):
        """简历匹配结果 → 返回匹配度分数"""
        result = agent_scheduler._summarize_result(
            "resume_match", {"overall_score": 85}
        )
        assert "85" in result
        assert "分" in result

    def test_related_docs返回文档计数(self):
        """向量检索结果 → 返回相关文档数量"""
        result = agent_scheduler._summarize_result(
            "vector_search", {"related_docs": [{"score": 0.9}, {"score": 0.8}]}
        )
        assert "2" in result
        assert "相关文档" in result

    def test_deleted_chunk_count返回删除数量(self):
        """文档删除结果 → 返回删除向量条数"""
        result = agent_scheduler._summarize_result(
            "delete_doc", {"deleted_chunk_count": 15}
        )
        assert "15" in result
        assert "删除" in result

    def test_空字典容错(self):
        """空 dict → 返回默认提示，不崩溃"""
        result = agent_scheduler._summarize_result("unknown_tool", {})
        assert "执行完成" in result

    def test_无匹配字段字典容错(self):
        """dict 无任何已知摘要字段 → 返回默认提示"""
        result = agent_scheduler._summarize_result("some_tool", {"foo": "bar"})
        assert "执行完成" in result

    def test_非dict类型容错(self):
        """输入是字符串而非 dict → 不应崩溃"""
        result = agent_scheduler._summarize_result("some_tool", "纯字符串")
        assert "执行完成" in result

    def test_错误消息截断超长文本(self):
        """错误文本超过80字符时截断"""
        long_error = "E" * 100
        result = agent_scheduler._summarize_result(
            "tool_a", {"error": long_error}
        )
        # 截断后长度 ≤ 原始错误长度 + 前缀 + 分隔符
        assert len(result) <= 100  # 合理的上限


# ═══════════════════════════════════════════════════════════════
# agent_run 函数测试
# ═══════════════════════════════════════════════════════════════

class TestAgentRun:
    """agent_run — 非流式 Agent 主调度循环"""

    @pytest.mark.asyncio
    async def test_无需工具直接返回回答(self):
        """LLM 不要求调用工具 → 直接返回文本回答"""
        fake_msg = MagicMock()
        fake_msg.tool_calls = None
        fake_msg.content = "你好，这是直接回答"

        with patch.object(agent_scheduler, "llm_chat", return_value=fake_msg):
            result = await agent_scheduler.agent_run("测试问题")

        assert result["success"] is True
        assert result["answer"] == "你好，这是直接回答"
        assert result["loop_times"] == 1

    @pytest.mark.asyncio
    async def test_携带文件信息(self):
        """传入 file_text + file_name → messages 含 system 消息"""
        fake_msg = MagicMock()
        fake_msg.tool_calls = None
        fake_msg.content = "文件已处理"

        with patch.object(agent_scheduler, "llm_chat", return_value=fake_msg) as mock_llm:
            await agent_scheduler.agent_run(
                "分析文档",
                file_text="这是文档正文内容",
                file_name="test.pdf"
            )

        # 验证传入 messages 中包含文件信息
        _, kwargs = mock_llm.call_args
        messages = kwargs.get("messages") or mock_llm.call_args[0][0]
        system_msgs = [m for m in messages if m["role"] == "system"]
        assert len(system_msgs) == 1
        assert "test.pdf" in system_msgs[0]["content"]

    @pytest.mark.asyncio
    async def test_工具调用后返回最终回答(self):
        """第一轮调用工具 → 第二轮返回最终回答"""
        # 构造带 tool_call 的第一轮响应
        tc = MagicMock()
        tc.id = "call_001"
        tc.function.name = "resume_parse"
        tc.function.arguments = '{"resume_text": "张三简历"}'

        msg1 = MagicMock()
        msg1.tool_calls = [tc]
        msg1.content = None
        msg1.model_dump.return_value = {
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": "call_001",
                "type": "function",
                "function": {"name": "resume_parse", "arguments": '{"resume_text": "张三简历"}'}
            }]
        }

        msg2 = MagicMock()
        msg2.tool_calls = None
        msg2.content = "简历分析完成"

        mock_tool = AsyncMock(return_value={"status": "ok"})

        with patch.object(agent_scheduler, "llm_chat", side_effect=[msg1, msg2]):
            with patch.dict(agent_scheduler.tool_mapping, {"resume_parse": mock_tool}):
                result = await agent_scheduler.agent_run("解析简历")

        assert result["success"] is True
        assert result["answer"] == "简历分析完成"
        assert result["loop_times"] == 2
        mock_tool.assert_called_once_with(resume_text="张三简历")

    @pytest.mark.asyncio
    async def test_多工具并行调用(self):
        """LLM 一次返回多个 tool_calls → 逐个执行"""
        tc1 = MagicMock()
        tc1.id = "c1"
        tc1.function.name = "resume_parse"
        tc1.function.arguments = '{"resume_text": "简历A"}'

        tc2 = MagicMock()
        tc2.id = "c2"
        tc2.function.name = "jd_parse"
        tc2.function.arguments = '{"jd_text": "JD内容"}'

        msg1 = MagicMock()
        msg1.tool_calls = [tc1, tc2]
        msg1.content = None
        msg1.model_dump.return_value = {"role": "assistant", "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "resume_parse", "arguments": '{"resume_text": "简历A"}'}},
            {"id": "c2", "type": "function", "function": {"name": "jd_parse", "arguments": '{"jd_text": "JD内容"}'}}
        ]}

        msg2 = MagicMock()
        msg2.tool_calls = None
        msg2.content = "匹配结果"

        mock_parse = AsyncMock(return_value={"status": "ok"})
        mock_jd = AsyncMock(return_value={"status": "ok"})

        with patch.object(agent_scheduler, "llm_chat", side_effect=[msg1, msg2]):
            with patch.dict(agent_scheduler.tool_mapping, {
                "resume_parse": mock_parse, "jd_parse": mock_jd
            }):
                result = await agent_scheduler.agent_run("匹配")

        assert result["success"] is True
        mock_parse.assert_called_once()
        mock_jd.assert_called_once()

    @pytest.mark.asyncio
    async def test_超过最大循环返回失败(self):
        """LLM 一直要调工具超限 → 返回失败 + 提示"""
        tc = MagicMock()
        tc.id = "loop"
        tc.function.name = "resume_parse"
        tc.function.arguments = '{"resume_text": "简历"}'

        fake_msg = MagicMock()
        fake_msg.tool_calls = [tc]
        fake_msg.content = None
        fake_msg.model_dump.return_value = {"role": "assistant", "tool_calls": [
            {"id": "loop", "type": "function", "function": {"name": "resume_parse", "arguments": '{"resume_text": "简历"}'}}
        ]}

        mock_tool = AsyncMock(return_value={"status": "ok"})

        with patch.object(agent_scheduler, "MAX_LOOP", 2):
            with patch.object(agent_scheduler, "llm_chat", return_value=fake_msg):
                with patch.dict(agent_scheduler.tool_mapping, {"resume_parse": mock_tool}):
                    result = await agent_scheduler.agent_run("测试")

        assert result["success"] is False
        assert "上限" in result["answer"]


# ═══════════════════════════════════════════════════════════════
# agent_run_stream 函数测试
# ═══════════════════════════════════════════════════════════════

class TestAgentRunStream:
    """agent_run_stream — SSE 流式调度"""

    async def _collect(self, gen):
        """收集异步生成器的所有 SSE 事件"""
        events = []
        async for chunk in gen:
            events.append(json.loads(chunk.replace("data: ", "")))
        return events

    @pytest.mark.asyncio
    async def test_无需工具直接推送token和done(self):
        """LLM 无需工具 → token + done 事件"""
        fake_msg = MagicMock()
        fake_msg.tool_calls = None
        fake_msg.content = "流式回答"

        with patch.object(agent_scheduler, "llm_chat", return_value=fake_msg):
            events = await self._collect(
                agent_scheduler.agent_run_stream("你好")
            )

        types = [e["event"] for e in events]
        assert "status" in types
        assert "token" in types
        assert "done" in types

        token = next(e for e in events if e["event"] == "token")
        assert token["data"] == "流式回答"

    @pytest.mark.asyncio
    async def test_工具调用推送进度事件(self):
        """调工具时推送 tool_start + tool_done 事件"""
        tc = MagicMock()
        tc.id = "cs"
        tc.function.name = "resume_parse"
        tc.function.arguments = '{"resume_text": "简历文本"}'

        msg1 = MagicMock()
        msg1.tool_calls = [tc]
        msg1.content = None
        msg1.model_dump.return_value = {"role": "assistant", "tool_calls": [
            {"id": "cs", "type": "function", "function": {"name": "resume_parse", "arguments": '{"resume_text": "简历文本"}'}}
        ]}

        msg2 = MagicMock()
        msg2.tool_calls = None
        msg2.content = "最终回答"

        mock_tool = AsyncMock(return_value={"extract_notice": "解析完毕"})

        with patch.object(agent_scheduler, "llm_chat", side_effect=[msg1, msg2]):
            with patch.dict(agent_scheduler.tool_mapping, {"resume_parse": mock_tool}):
                events = await self._collect(
                    agent_scheduler.agent_run_stream("分析简历")
                )

        types = [e["event"] for e in events]
        assert "tool_start" in types
        assert "tool_done" in types
        assert "token" in types
        assert "done" in types

        # 工具名应映射为中文
        start_ev = next(e for e in events if e["event"] == "tool_start")
        assert "简历" in start_ev["data"]

    @pytest.mark.asyncio
    async def test_工具异常优雅降级(self):
        """工具抛出异常 → 被捕获，tool_done 含错误信息，继续流程"""
        tc = MagicMock()
        tc.id = "ce"
        tc.function.name = "vector_search"
        tc.function.arguments = '{"query": "搜索"}'

        msg1 = MagicMock()
        msg1.tool_calls = [tc]
        msg1.content = None
        msg1.model_dump.return_value = {"role": "assistant", "tool_calls": [
            {"id": "ce", "type": "function", "function": {"name": "vector_search", "arguments": '{"query": "搜索"}'}}
        ]}

        msg2 = MagicMock()
        msg2.tool_calls = None
        msg2.content = "搜索失败后的回退回答"

        crash_tool = AsyncMock(side_effect=ConnectionError("网络不可达"))

        with patch.object(agent_scheduler, "llm_chat", side_effect=[msg1, msg2]):
            with patch.dict(agent_scheduler.tool_mapping, {"vector_search": crash_tool}):
                events = await self._collect(
                    agent_scheduler.agent_run_stream("搜索")
                )

        # 异常不应中断流程
        types = [e["event"] for e in events]
        assert "tool_done" in types, "应有 tool_done 事件"
        assert "done" in types, "应继续到最终回答"

        tool_done = next(e for e in events if e["event"] == "tool_done")
        assert "失败" in tool_done["data"] or "网络不可达" in tool_done["data"]

    @pytest.mark.asyncio
    async def test_超过最大循环推送error事件(self):
        """超限 → error 事件，不是 done"""
        tc = MagicMock()
        tc.id = "cl"
        tc.function.name = "resume_parse"
        tc.function.arguments = '{"resume_text": "简历"}'

        fake_msg = MagicMock()
        fake_msg.tool_calls = [tc]
        fake_msg.content = None
        fake_msg.model_dump.return_value = {"role": "assistant", "tool_calls": [
            {"id": "cl", "type": "function", "function": {"name": "resume_parse", "arguments": '{"resume_text": "简历"}'}}
        ]}

        mock_tool = AsyncMock(return_value={"status": "ok"})

        with patch.object(agent_scheduler, "MAX_LOOP", 2):
            with patch.object(agent_scheduler, "llm_chat", return_value=fake_msg):
                with patch.dict(agent_scheduler.tool_mapping, {"resume_parse": mock_tool}):
                    events = await self._collect(
                        agent_scheduler.agent_run_stream("测试")
                    )

        assert any(e["event"] == "error" for e in events)
        err_ev = next(e for e in events if e["event"] == "error")
        assert "上限" in err_ev["data"]
