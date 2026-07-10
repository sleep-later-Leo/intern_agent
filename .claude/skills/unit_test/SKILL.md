---
description: 为Python代码自动创建单元测试、执行并生成结构化测试报告。传入文件或目录路径即可。
argument-hint: [文件或目录路径]
allowed-tools: Read, Write, Bash, Edit, Glob, Grep
---

# /unit_test — Python 单元测试技能

## 触发方式
```
/unit_test core/agent_scheduler.py     # 单个文件
/unit_test tools/                       # 整个目录
/unit_test                              # 不传参 = 当前 IDE 打开的文件
```

---

## 执行流程（严格按顺序执行）

### 第一步：确定目标
1. 如果用户传了参数（`$ARGUMENTS`），以参数为准
2. 如果没传参，使用 IDE 当前打开的文件
3. 排除：`__init__.py`、`venv/`、`__pycache__/`、`node_modules/` 下的文件
4. 列出待测文件，告知用户

### 第二步：分析代码
对每个目标文件，分析：
- 所有函数签名（参数类型、返回值、async 标记）
- 所有类及其方法
- 业务逻辑分支（正常路径、边界条件、异常路径）
- 外部依赖（网络、文件、数据库 → 这些需要 mock）

### 第三步：生成测试代码
在 `tests/` 目录下生成 `test_<原文件名>.py`。

**本项目已有的测试基础设施（参考使用，不要重复造轮子）：**

`tests/conftest.py` 已预置：
- `sys.modules` mock：阻止 `core.llm_client`、`dashvector`、`openai` 等模块的全局初始化
- `mock_llm_chat` fixture：可配置的 LLM 调用 mock
- `mock_embedding` fixture：返回固定 1024 维向量
- `sample_resume_text` / `sample_jd_text` fixtures：常用测试数据
- async event loop fixture

**生成测试时注意：**
- 使用 `pytest` + `unittest.mock`（`patch`, `MagicMock`, `AsyncMock`）
- 异步函数用 `@pytest.mark.asyncio`
- 每个函数至少：正常输入、边界值、异常处理 三类用例
- 测试函数命名：`test_<函数名>_<场景描述>`
- 添加中文注释说明测试意图
- **优先使用 conftest.py 中已有的 fixtures**，避免重复 mock

### 第四步：执行测试
1. 确保依赖就绪：`pip install pytest pytest-asyncio -q`
2. 执行：
   ```bash
   cd <项目根目录> && python -m pytest tests/test_<目标>.py -v --tb=short 2>&1
   ```
3. 如果测试了多个文件，执行整个 tests 目录：
   ```bash
   cd <项目根目录> && python -m pytest tests/ -v --tb=short 2>&1
   ```

### 第五步：解析结果并输出报告
解析 pytest 的终端输出，按以下格式呈现报告：

```
╔══════════════════════════════════════════════════════════════╗
║                    📋 单元测试报告                              ║
╠══════════════════════════════════════════════════════════════╣
║  测试目标: core/agent_scheduler.py                             ║
║  测试文件: tests/test_agent_scheduler.py                       ║
╠══════════════════════════════════════════════════════════════╣

📊 测试统计
  ✅ 通过:  N 个
  ❌ 失败:  N 个
  ⏭️  跳过:  N 个
  📦 总计:  N 个
  📈 通过率: XX%

📝 测试明细
  ✅ test_agent_run_无工具调用         PASSED
  ❌ test_agent_run_异常处理           FAILED
     └─ AssertionError: 预期 "错误" 但得到 "成功"

🔍 覆盖情况
  函数/方法总数: N  已覆盖: N  未覆盖: N
  未覆盖: xxx_func, yyy_method

💡 建议
  - （根据失败情况给出具体修复方向）
  - （根据未覆盖函数提示补充测试）

╚══════════════════════════════════════════════════════════════╝
```

---

## 注意事项
- 仅处理 `.py` 文件
- 如果 `tests/` 已有同名测试文件，追加而非覆盖
- 对于只有简单字典返回的工具函数（如 `resume_parse.py`），生成基础 smoke test 即可
- 生成测试代码**不得引入 `requirements.txt` 之外的第三方库**
- conftest.py 已处理了模块级副作用，生成测试时直接 `import` 被测模块即可
