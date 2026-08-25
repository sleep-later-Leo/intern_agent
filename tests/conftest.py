"""
pytest 全局配置 — 为 ai-intern-agent 项目提供共享测试基础设施

本项目特点：
- 模块 import 时会触发 OpenAI/DashVector 客户端初始化（模块级副作用）
- 工具函数全为 async def run(...)
- 大量模块读取 config/tools.yaml（相对路径，需从项目根目录运行）

本 conftest.py 预置 mock，使测试可以不依赖真实 API 即可运行。
"""
import sys
import pytest
from unittest.mock import MagicMock, AsyncMock


# ═══════════════════════════════════════════════════════════════
# 模块级 mock — 在任何人 import 被测模块之前生效
# ═══════════════════════════════════════════════════════════════

def _install_module_mocks():
    """在 sys.modules 中插入伪造模块，阻止真实的 API 客户端初始化"""
    mocks = {
        # 阿里云百炼 / OpenAI 兼容客户端
        "core.llm_client": MagicMock(),
        # 阿里云 DashVector 向量数据库
        "dashvector": MagicMock(),
        # 本地 Chroma 向量库（防御性 mock：懒 import 下现有测试不触发，
        # 防止未来直测工具函数时未安装 chromadb 导致 ImportError）
        "chromadb": MagicMock(),
        # 文件解析库
        "PyPDF2": MagicMock(),
        "docx": MagicMock(),
        # FastAPI 相关（避免启动应用服务器）
        "fastapi": MagicMock(),
        "uvicorn": MagicMock(),
        "starlette": MagicMock(),
    }
    for mod_name, mock_mod in mocks.items():
        if mod_name not in sys.modules:
            sys.modules[mod_name] = mock_mod

_install_module_mocks()


# ═══════════════════════════════════════════════════════════════
# 共享 Fixtures
# ═══════════════════════════════════════════════════════════════

@pytest.fixture
def mock_llm_chat():
    """
    可配置的 LLM 对话 mock。
    使用方式：
        mock_llm_chat.return_value = MagicMock(content="回答", tool_calls=None)
    """
    from unittest.mock import MagicMock
    return MagicMock(name="llm_chat")


@pytest.fixture
def mock_embedding():
    """
    模拟文本向量，返回固定 1024 维向量（与 text-embedding-v3 一致）
    """
    return [0.1] * 1024


@pytest.fixture
def sample_resume_text():
    """示例简历文本，供简历工具测试使用"""
    return """
    张三 | 男 | 1998年 | 求职意向：Python后端开发

    教育背景：
    2016-2020 清华大学 计算机科学与技术 本科

    技术栈：
    Python, Django, FastAPI, MySQL, Redis, Docker, Git

    项目经历：
    1. 电商后台管理系统 — 负责订单模块开发，使用FastAPI+Django ORM，日处理订单10万+
    2. 实时数据看板 — 使用WebSocket推送数据，前端Vue3+ECharts

    实习经历：
    2020.06-2020.09 字节跳动 后端开发实习生
    """


@pytest.fixture
def sample_jd_text():
    """示例岗位 JD 文本，供 JD 解析和匹配工具测试使用"""
    return """
    岗位名称：高级Python后端开发工程师

    岗位要求：
    1. 3年以上Python开发经验，熟悉Django/FastAPI/Flask至少一种框架
    2. 熟悉MySQL、Redis、消息队列等中间件
    3. 有微服务架构设计和分布式系统开发经验
    4. 熟悉Docker、K8s容器化部署
    5. 良好的系统设计能力和编码习惯

    加分项：
    - 有高并发系统开发经验
    - 了解机器学习/AIGC相关技术
    """


@pytest.fixture
def mock_tool_result():
    """通用工具返回结果模板"""
    return {
        "tool": "mock_tool",
        "status": "ok",
        "msg": "模拟工具执行成功"
    }
