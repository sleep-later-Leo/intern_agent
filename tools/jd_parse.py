import json
import yaml
from core.llm_client import llm_chat

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

JD_PARSE_PROMPT = """你是一位资深HR，请解析以下岗位JD，提取关键信息并以JSON格式返回：

```json
{
    "position_name": "岗位名称",
    "required_skills": ["技术1", "技术2"],
    "preferred_skills": ["加分技术1", "加分技术2"],
    "education_requirement": "学历要求",
    "experience_years": "经验年限要求",
    "responsibilities": ["职责1", "职责2"],
    "business_domain": "业务领域",
    "soft_skills": ["软技能1", "软技能2"],
    "keywords": ["核心关键词1", "核心关键词2"]
}
```

只返回JSON，不要多余文字。JD内容如下：
"""


async def run(jd_text: str):
    """
    解析岗位JD文本，提取结构化信息
    通过大模型提取岗位名称、技术栈要求、经验要求、职责等关键字段
    """
    # 构造prompt并调用大模型
    messages = [
        {"role": "system", "content": "你是一位专业的HR岗位分析师，只输出JSON格式结果。"},
        {"role": "user", "content": JD_PARSE_PROMPT + jd_text[:4000]}
    ]
    resp = llm_chat(messages)

    # 解析大模型返回的JSON
    try:
        # 清理可能的markdown代码块包裹
        raw_content = resp.content.strip()
        if raw_content.startswith("```"):
            raw_content = raw_content.split("\n", 1)[1]
            if raw_content.endswith("```"):
                raw_content = raw_content[:-3]
        jd_info = json.loads(raw_content)
    except json.JSONDecodeError:
        # 解析失败时返回原始文本兜底
        jd_info = {
            "position_name": "未知",
            "required_skills": [],
            "preferred_skills": [],
            "education_requirement": "未知",
            "experience_years": "未知",
            "responsibilities": [],
            "business_domain": "未知",
            "soft_skills": [],
            "keywords": []
        }

    return {
        "tool": "jd_parse",
        "raw_text": jd_text[:2000],
        "jd_info": jd_info,
        "extract_notice": "已完成JD结构化解析，包含岗位要求、技术栈、经验要求、职责等核心字段"
    }
