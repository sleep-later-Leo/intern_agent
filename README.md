# AI 智能 RAG 知识库 + 简历招聘一体化 Agent 系统

基于 **阿里云百炼 DashScope 大模型** + **DashVector 云端向量数据库** + **Function Calling 工具调度** 的双功能智能 Agent 系统。融合企业私有知识库 RAG 问答与简历智能招聘两大业务模块，通过大模型自主工具调用实现零前端全流程闭环。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Python 3.10 / FastAPI / Uvicorn |
| 大模型 | 阿里云百炼 DashScope（qwen-max，兼容 OpenAI SDK） |
| 向量嵌入 | 阿里云百炼 text-embedding-v3（1024 维） |
| 向量数据库 | 阿里云 DashVector（云端集群，Cosine 相似度） |
| 工具调度 | Function Calling 自动路由，模型自主决策工具调用 |
| 文档解析 | PyPDF2（PDF）/ python-docx（DOCX）/ 原生 TXT |

## 项目亮点

1. **Function Calling 自动调度**：大模型根据用户意图自主判断调用向量检索 / 简历解析 / 匹配打分等工具，无需人工指定执行路径
2. **DashVector 多版本兼容适配**：自动适配 v1.x SDK API 差异（`get()` / `topk` / `output_fields` / `Doc` 对象），解决版本升级导致的兼容性报错
3. **全异步 IO 架构**：全部 10 个工具函数均为 `async` 实现，配合 FastAPI 异步路由，适配多并发请求场景
4. **文档自动分段算法**：500 字符固定窗口 + 80 字符重叠，保障语义完整性，避免上下文断裂
5. **Swagger 可视化接口**：FastAPI 自带 `/docs` 页面，零前端即可完成文档上传、RAG 问答、简历处理全流程测试
6. **环境密钥隔离**：`.env` 文件统一管理 API Key，配置与代码解耦，安全性高

## 目录结构

```
ai-intern-agent/
├── config/
│   └── tools.yaml              # 大模型、向量库、工具定义统一配置
├── core/
│   ├── agent_scheduler.py      # Agent 调度核心，Function Calling 循环控制
│   └── llm_client.py           # 百炼大模型对话 & Embedding 向量生成封装
├── tools/
│   ├── upload_tool.py          # 文档上传、切片、向量化入库
│   ├── search_tool.py          # 向量语义检索（Top-K 相似文档召回）
│   ├── stat_tool.py            # 知识库文档 / 向量块统计
│   ├── delete_tool.py          # 按文件名删除向量库全部切片
│   ├── export_tool.py          # 问答记录导出本地 Markdown 文件
│   ├── resume_parse.py         # 简历 PDF 解析，结构化提取教育 / 技能 / 项目
│   ├── jd_parse.py             # 招聘 JD 岗位需求结构化解析
│   ├── match_tool.py           # 简历-JD 匹配打分 + 优势短板诊断
│   ├── resume_optimize.py      # 简历措辞优化，STAR 法则量化项目成果
│   └── interview_tool.py       # 岗位针对性面试题 + 参考答案生成
├── main.py                     # FastAPI 服务入口，/chat 和 /chat_with_file 接口
├── requirements.txt            # Python 依赖清单
├── .env                        # 环境变量密钥（不入库）
└── README.md
```

## 环境部署

### 前置条件

- Python 3.10+
- 阿里云百炼 API Key（开通 qwen-max 和 text-embedding-v3 模型权限）
- 阿里云 DashVector 集群实例

### 1. 创建 DashVector 集合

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
# .env 文件
DASHSCOPE_KEY=sk-xxx        # 阿里云百炼 API Key
DASHVECTOR_KEY=sk-xxx       # DashVector 向量库 API Key
```

### 3. 安装依赖并启动

```shell
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境（Windows）
venv\Scripts\activate

# 激活虚拟环境（macOS/Linux）
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. 访问接口文档

浏览器打开 `http://127.0.0.1:8000/docs`，进入 Swagger 可视化接口页面。

## 功能使用

### 模块一：企业知识库 RAG 问答

#### 文档上传入库

```shell
# POST /chat_with_file
# 上传 PDF/DOCX/TXT 文档 + 自然语言指令
curl -X POST http://127.0.0.1:8000/chat_with_file \
  -F "file=@业务操作手册.pdf" \
  -F "query=请将这份文档存入知识库，后续我将基于此文档进行问答"
```

**执行流程**：文档解析 → 文本分块（500字符/块，80字符重叠） → Embedding 向量化 → 批量写入 DashVector

> **【此处插入Swagger上传文档接口截图】**
![上传docx文档接口](./imgs/upload.png)
#### 知识库问答

```shell
# POST /chat
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=公司的新员工入职流程是什么？"
```

**执行流程**：问题向量化 → DashVector Top-5 语义检索 → 召回文档片段作为上下文 → 大模型生成回答

> **【此处插入知识库问答返回截图】**
![基于私有文档问答](./imgs/chat_rag.png)
#### 知识库管理

| 操作 | 示例指令 |
|------|---------|
| 文档统计 | "知识库里现在有多少文档？" |
| 文档删除 | "删除《旧版操作手册》的向量数据" |
| 问答导出 | "把刚才的问答记录导出为 Markdown" |

### 模块二：简历智能招聘 Agent

#### 简历解析

```shell
# 上传简历 PDF + 解析指令
curl -X POST http://127.0.0.1:8000/chat_with_file \
  -F "file=@张三_前端开发.pdf" \
  -F "query=请解析这份简历，提取教育背景、技术栈、项目经历"
```

> **【此处插入简历解析返回结果截图】**
![简历解析返回结构化信息](./imgs/resume_parse.png)
#### JD 匹配诊断

```shell
# POST /chat
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=对比刚才解析的简历和以下JD：
  【岗位】高级前端工程师
  【要求】精通React/Vue，3年以上经验，有大型项目架构经验，
  熟悉TypeScript和Node.js，有性能优化经验优先"
```

**输出**：匹配度总分、技能重合/缺失清单、经验匹配等级、优势短板分析、提升建议

#### 简历优化

```shell
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=根据刚才的匹配诊断结果，帮我优化简历措辞"
```

**输出**：STAR 法则重写项目描述、关键词 ATS 对齐、技术栈重新排序

#### 面试题生成

```shell
curl -X POST http://127.0.0.1:8000/chat \
  -F "query=根据这个岗位JD和我的简历，生成一份面试题"
```

**输出**：五大维度（技术基础 / 项目深挖 / 系统设计 / 行为面试 / 短板验证）面试题 + 参考答案 + 评分标准

## 演示流程

> 面试现场可操作演示，全程通过 Swagger 页面完成

1. 启动服务，浏览器打开 `http://127.0.0.1:8000/docs`
2. **知识库演示**：上传《业务操作手册.docx》→ 文档统计 → 提问业务问题 → 导出问答记录
3. **简历处理演示**：上传简历 PDF → 粘贴目标岗位 JD → 查看匹配报告 → 简历优化 → 面试题生成
4. 全程展示 Function Calling 自动调度日志，体现大模型自主决策能力

## 适用场景

| 场景 | 说明 |
|------|------|
| 企业新人培训 | 业务手册 / SOP 文档入库，新人对话式快速熟悉流程 |
| 售后客服 | 产品手册智能检索，客服快速获取准确答案 |
| 技术文档助手 | 技术文档库问答，研发团队知识检索 |
| 人事招聘 | 简历自动筛选、JD 匹配打分、面试题库生成 |
| 应届生求职 | 简历优化、岗位匹配分析、模拟面试题自测 |

## 拓展优化方向

- [ ] Vue 3 / React 前端页面，对接后端接口实现可视化交互
- [ ] 全局异常捕获中间件，统一格式化错误响应
- [ ] 支持批量多文件上传，并发处理入库
- [ ] 问答日志持久化存储（JSON / 数据库），支持历史回溯
- [ ] 向量库数据分页查询，支持大规模文档检索
- [ ] 用户认证 & 多租户隔离，支持企业级部署
- [ ] Docker 容器化部署，一键启动

## License

MIT License
