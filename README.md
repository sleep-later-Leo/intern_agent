# AI 智能 RAG 知识库 + 简历招聘一体化 Agent 系统

基于 **阿里云百炼 DashScope 大模型 + DashVector 云端向量数据库 + Function Calling 工具调度** 的双业务智能 Agent 系统。融合企业私有知识库 RAG 问答与简历智能招聘两大核心模块，采用 **前后端分离架构**（Vue3 + FastAPI），通过大模型自主工具调用实现全流程自动化闭环。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Python 3.10 / FastAPI / Uvicorn |
| 大模型 | 阿里云百炼 DashScope（qwen-max，兼容 OpenAI SDK） |
| 向量嵌入 | 阿里云百炼 text-embedding-v3（1024 维） |
| 向量数据库 | 阿里云 DashVector（云端集群）/ ChromaDB（本地默认，`.env` 一键切换） |
| 工具调度 | Function Calling 自动路由，模型自主决策工具调用 |
| 前端框架 | Vue 3 + Element Plus + Vue Router（独立 `web/` 目录） |
| HTTP 通信 | Axios（请求封装/超时控制/异常拦截）+ Fetch SSE 流式 |
| 文档解析 | PyPDF2（PDF）/ python-docx（DOCX）/ 原生 TXT |

## 项目核心亮点

1. **Function Calling 自动调度**：大模型根据用户意图自主判断调用向量检索 / 简历解析 / 匹配打分 / 优化 / 面试题等工具，无需人工指定执行路径
2. **完整前后端分离架构**：独立 Vue3 前端项目（`web/` 目录），分步式可视化交互界面，完整覆盖简历处理全业务流程，告别 Swagger 调试
3. **SSE 流式实时推送**：大模型回答逐 token 推送前端实时展示，工具执行进度可视化，解决长耗时任务超时问题
4. **DashVector 多版本兼容适配**：自动适配 v1.x SDK API 差异（`get()` / `topk` / `output_fields` / `Doc` 对象），解决版本升级兼容性报错
5. **全异步 IO 架构**：全部 10 个工具函数均为 `async` 实现，配合 FastAPI 异步路由 + SSE StreamingResponse，适配多并发场景
6. **文档自动分段算法**：500 字符固定窗口 + 80 字符重叠，保障语义完整性，避免上下文断裂
7. **前端异常全覆盖**：统一封装 Axios 请求，全局捕获 500 错误、超时、文件解析失败并弹窗友好提示；AbortController 管理流式连接生命周期
8. **环境密钥隔离**：`.env` 文件统一管理 API Key，配置与代码解耦，安全性高
9. **Claude Code 单元测试技能**：内置 `/unit_test` 命令，一句话自动生成 pytest 测试 + 执行 + 输出报告

## 目录结构

```
ai-intern-agent/
├── web/                          # Vue3 前端完整代码（前后端分离架构）
│   ├── package.json              # Vue3 + Element Plus + Vite 依赖
│   ├── package-lock.json
│   ├── vite.config.js            # Vite 配置 + /api 代理到后端 8000
│   ├── index.html
│   └── src/
│       ├── main.js               # Vue 入口，挂载 Element Plus + Router
│       ├── App.vue               # 根组件，顶部导航栏（知识库 / 简历优化）
│       ├── router/index.js       # 路由定义（懒加载）
│       ├── api/index.js          # Axios + Fetch SSE 统一封装
│       ├── components/
│       │   └── FileUploader.vue  # 文件拖拽上传组件（PDF/DOCX/TXT）
│       └── views/
│           ├── KnowledgeQA.vue   # 知识库问答页（对话式交互）
│           └── ResumeOptimize.vue# 简历优化页（五步分步流程）
├── .claude/                      # Claude Code 配置
│   └── skills/unit_test/
│       └── SKILL.md              # /unit_test 技能定义
├── tests/                        # 单元测试
│   └── conftest.py               # 共享 mock 基础设施
├── scripts/                      # 辅助脚本
│   └── test_runner.py            # 测试执行与 JSON 报告生成器
├── imgs/                         # 演示截图存放目录
│   ├── upload_doc.png
│   ├── chat_rag.png
│   ├── resume_parse.png
│   ├── frontend_upload.png
│   ├── frontend_jd_input.png
│   └── frontend_result.png
├── config/
│   └── tools.yaml                # 大模型/向量库/工具定义统一配置
├── core/
│   ├── agent_scheduler.py        # Agent 调度核心，Function Calling 循环控制
│   └── llm_client.py             # 百炼大模型对话 & Embedding 向量生成封装
├── tools/
│   ├── upload_tool.py            # 文档上传、切片、向量化入库
│   ├── search_tool.py            # 向量语义检索（Top-K 相似文档召回）
│   ├── stat_tool.py              # 知识库文档/向量块统计
│   ├── delete_tool.py            # 按文件名删除向量库全部切片
│   ├── export_tool.py            # 问答记录导出本地 Markdown 文件
│   ├── resume_parse.py           # 简历 PDF 解析，结构化提取教育/技能/项目
│   ├── jd_parse.py               # 招聘 JD 岗位需求结构化解析
│   ├── match_tool.py             # 简历-JD 匹配打分 + 优势短板诊断
│   ├── resume_optimize.py        # 简历措辞优化，STAR 法则量化项目成果
│   └── interview_tool.py         # 岗位针对性面试题 + 参考答案生成
├── main.py                       # FastAPI 服务入口（含 CORS 跨域中间件）
├── .env                          # 环境变量密钥（百炼/DashVector Key）
├── .gitignore
├── requirements.txt              # Python 后端依赖
└── README.md
```

## 环境部署

### 前置条件

- Python 3.10+
- Node.js 18+
- 阿里云百炼 API Key（开通 qwen-max 和 text-embedding-v3 模型权限）
- 本地 Chroma 模式（默认）无需 DashVector 集群实例，仅切回云端模式才需要

### 1. 创建 DashVector 集合

> **说明**：默认 Chroma 本地模式无需此步骤，首次运行会自动在 `./data/vector_db` 创建集合。
> 仅当 `.env` 中 `VECTOR_STORE_TYPE=dashvector`（切回云端）时才需执行以下建集合步骤。

在 DashVector 控制台创建集合，参数如下：

| 参数 | 值 |
|------|-----|
| 集合名称 | `enterprise_kb` |
| 向量维度 | `1024` |
| 数据类型 | `FLOAT` |
| 距离度量 | `cosine`（余弦相似度） |
| 字段定义 | `text`（STRING）、`file_name`（STRING） |

### 2. 配置环境变量

```bash
# .env 文件（位于项目根目录）
VECTOR_STORE_TYPE=chroma    # 向量库类型：chroma（本地默认） / dashvector（云端）
DASHSCOPE_KEY=sk-xxx        # 阿里云百炼 API Key
DASHVECTOR_KEY=sk-xxx       # DashVector 向量库 API Key（仅 dashvector 模式需要）
```

**向量库切换说明**：默认 `chroma` 使用本地 ChromaDB 持久化（数据落盘 `./data/vector_db`，已加入 `.gitignore`，无需云端账号即可开发调试）；改为 `VECTOR_STORE_TYPE=dashvector` 即切回云端 DashVector（需配置 `DASHVECTOR_KEY` 并创建集合）。**修改后需重启后端进程才会生效**，两套向量数据互相独立。

### 3. 后端安装与启动

```shell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境（Windows）
venv\Scripts\activate

# 激活虚拟环境（macOS/Linux）
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动后端服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

> **注意**：Chroma 本地模式底层为 SQLite（单写者），`uvicorn` 禁止使用 `--workers>1`，只能单进程运行（`--reload` 可用）。

后端服务运行在 `http://127.0.0.1:8000`，Swagger 接口文档通过 `http://127.0.0.1:8000/docs` 访问。

### 4. 前端安装与启动

```shell
# 进入前端目录
cd web

# 安装依赖
npm install

# 启动前端开发服务器
npm run dev
```

前端页面运行在 `http://localhost:3000`，Vite 内置代理将 `/api` 请求转发到后端 8000 端口。

### 5. 跨域说明

`main.py` 内置 CORS 跨域中间件，允许前端 `localhost:3000` 跨域访问后端 `127.0.0.1:8000` 接口。无需额外配置。

## 全流程功能演示

### 模块一：企业知识库 RAG 问答

**功能概述**：上传企业文档（PDF/DOCX/TXT）→ 自动文本分块 → Embedding 向量化入库 → 语义检索问答 → 文档统计 / 删除 / 问答导出。

#### 文档上传入库

```shell
# POST /chat_with_file — 上传文档 + 自然语言指令
curl -X POST http://127.0.0.1:8000/chat_with_file \
  -F "file=@业务操作手册.pdf" \
  -F "query=请将这份文档存入知识库，后续我将基于此文档进行问答"
```

**执行流程**：文档解析 → 文本分块（500 字符/块，80 字符重叠） → Embedding 向量化 → 批量写入 DashVector

<img src="./imgs/upload.png" width="850" alt="Swagger文档上传接口">

#### 知识库语义问答

```shell
# POST /chat — 纯文本提问
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=公司的新员工入职流程是什么？"
```

**执行流程**：问题向量化 → DashVector Top-5 语义检索 → 召回文档片段作为上下文 → 大模型生成回答

<img src="./imgs/chat_rag.png" width="850" alt="私有文档问答返回效果">

#### 知识库管理

| 操作 | 示例指令 |
|------|---------|
| 文档统计 | "知识库里现在有多少文档？" |
| 文档删除 | "删除《旧版操作手册》的向量数据" |
| 问答导出 | "把刚才的问答记录导出为 Markdown" |

### 模块二：简历智能招聘 Agent

**功能概述**：前端分步式页面引导用户完成「上传简历 → 填写 JD → 匹配分析 → 简历优化 → 面试题生成」全流程，后端通过 Function Calling 自动调度各工具。

#### 步骤 1：上传简历 PDF / （上传Word文档实例）

前端拖拽/点击上传简历 PDF 文件，点击「解析简历」按钮，后端自动提取教育背景、技术栈、项目经历。

<img src="./imgs/frontend0_upload.png" width="850" alt="前端简历上传页面">
<img src="./imgs/frontend1_upload.png" width="850" alt="前端文档上传页面">
<img src="./imgs/frontend2_upload.png" width="850" alt="前端文档上传页面">

#### 步骤 2：填写岗位 JD

在文本框中粘贴目标岗位 JD，支持自由格式输入。

<img src="./imgs/frontend1_jd_input.png" width="850" alt="前端JD输入分步界面">
<img src="./imgs/frontend2_jd_input.png" width="850" alt="前端JD输入分步界面">

#### 步骤 3-5：匹配分析 / 简历优化 / 面试题生成

分步操作按钮切换功能：人岗匹配打分 → 简历 STAR 法则优化 → 五大维度面试题生成（技术基础 / 项目深挖 / 系统设计 / 行为面试 / 短板验证），结果实时流式展示。

<img src="./imgs/frontend1_result.png" width="850" alt="前端分析结果展示页面">
<img src="./imgs/frontend2_result.png" width="850" alt="前端分析结果展示页面">

#### 后端简历解析接口

```shell
# POST /chat_with_file — 上传简历 PDF + 解析指令
curl -X POST http://127.0.0.1:8000/chat_with_file \
  -F "file=@张三_前端开发.pdf" \
  -F "query=请解析这份简历，提取教育背景、技术栈、项目经历"
```

<img src="./imgs/resume_parse.png" width="850" alt="后端简历结构化解析返回">

#### 简历-JD 匹配诊断

```shell
# POST /chat — 传入简历信息 + JD 进行匹配分析
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=对比简历和以下JD，计算匹配度，输出技能清单、优势短板、提升建议。
  JD：【岗位】高级前端工程师 【要求】精通React/Vue，3年以上经验..."
```

**输出**：匹配度总分 / 技能重合与缺失清单 / 经验匹配等级 / 优势短板分析 / 提升建议

#### 简历措辞优化

基于匹配诊断结果，大模型使用 STAR 法则重写项目描述，对齐 JD 关键词提高 ATS 通过率。

#### 岗位针对性面试题生成

生成五大维度面试题（技术基础 / 项目深挖 / 系统设计 / 行为面试 / 短板验证），附带参考答案和评分标准。

## Claude Code 单元测试技能 (`/unit_test`)

项目内置了 Claude Code 自定义技能 `/unit_test`，可**一句话**为任意 Python 模块自动生成单元测试、执行测试并输出结构化报告。

### 功能说明

| 步骤 | 说明 |
|------|------|
| 1. 代码分析 | 自动读取目标 Python 文件，识别函数签名、类方法、异步函数、外部依赖 |
| 2. 测试生成 | 使用 pytest 框架生成 `tests/test_<模块>.py`，覆盖正常路径、边界条件、异常处理 |
| 3. 执行测试 | 自动安装 pytest / pytest-asyncio，在项目根目录执行测试 |
| 4. 输出报告 | 结构化展示通过率、各测试明细、代码覆盖情况、优化建议 |

### 使用方式

在 Claude Code 对话框中输入：

```bash
/unit_test core/agent_scheduler.py    # 单个文件
/unit_test tools/                      # 整个目录
/unit_test                              # 不传参 = 当前 IDE 打开的文件
```

### 技能文件结构

```
.claude/skills/unit_test/
└── SKILL.md              # 技能定义（YAML 元数据 + 5 步执行指令）

tests/
└── conftest.py           # 共享 mock 基础设施（阻止 OpenAI/DashVector 真实初始化）

scripts/
└── test_runner.py        # 测试执行与 JSON 报告生成器
```

### 测试基础设施

项目预置了 `tests/conftest.py`，在 `sys.modules` 层面 mock 了以下外部依赖，确保测试不需要真实 API 即可运行：

| Mock 模块 | 说明 |
|-----------|------|
| `core.llm_client` | 百炼大模型客户端（避免 API Key 校验） |
| `dashvector` | DashVector 向量数据库（避免网络连接） |
| `PyPDF2` / `docx` | 文档解析库（避免文件依赖） |
| `fastapi` / `uvicorn` | Web 框架（避免启动服务器） |

同时提供共享 fixtures：`mock_llm_chat`、`mock_embedding`、`sample_resume_text`、`sample_jd_text`。

### 验证示例

```bash
# 对核心调度模块生成并运行测试
/unit_test core/agent_scheduler.py

# 输出示例：
# ✅ 通过: 19 个  ❌ 失败: 0 个  📈 通过率: 100%
```

### 扩展

如需在 CI/CD 中运行测试，可直接使用：

```bash
# 运行全部测试
python -m pytest tests/ -v --tb=short

# 或调用辅助脚本获取结构化 JSON 报告
python scripts/test_runner.py tests/
```

## 适用场景

| 场景 | 说明 |
|------|------|
| 企业新人培训 | 业务手册 / SOP 文档入库，新人对话式快速熟悉流程 |
| 售后客服 | 产品手册智能检索，客服快速获取准确答案 |
| 技术文档助手 | 技术文档库问答，研发团队知识检索 |
| 人事招聘 | 简历自动筛选、JD 匹配打分、面试题库生成 |
| 应届生求职 | 简历优化、岗位匹配分析、模拟面试题自测 |

## 拓展优化方向

- [x] Claude Code `/unit_test` 单元测试技能（一键生成 + 执行 + 报告）
- [ ] Vue 3 页面增加对话历史记录面板，支持多轮问答回溯
- [ ] 全局异常捕获中间件，统一格式化错误响应
- [ ] 支持批量多文件上传，并发处理入库
- [ ] 问答日志持久化存储（JSON / 数据库），支持历史回溯
- [ ] 向量库数据分页查询，支持大规模文档检索
- [ ] 用户认证 & 多租户隔离，支持企业级部署
- [ ] Docker 容器化部署，前后端一键启动
- [ ] 移动端响应式适配
- [ ] 引入 Qdrant/Milvus 等向量库，支持稠密向量+稀疏（BM25）混合检索提升召回

## License

MIT License
