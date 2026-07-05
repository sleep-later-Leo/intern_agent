import json
import yaml
from core.llm_client import llm_chat

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

OPTIMIZE_PROMPT = """你是一位资深简历优化顾问，请根据人岗匹配诊断结果，优化候选人简历措辞。

优化原则：
1. 针对JD中要求的但简历弱化的技术点，拔高表述
2. 项目经历描述使用STAR法则，突出量化成果
3. 技术栈措辞对齐JD中的关键词，提高ATS通过率
4. 保留真实经历，不做虚假夸大

请以JSON格式返回优化后的简历：
```json
{
    "optimized_summary": "优化后的个人总结",
    "optimized_skills": {
        "highlighted": ["重点突出的技术"],
        "reordered_skill_list": ["重新排序后的完整技术栈"]
    },
    "optimized_projects": [
        {
            "name": "项目名称",
            "original": "原始描述",
            "optimized": "优化后STAR法则描述",
            "highlights": ["该项目的技术亮点"]
        }
    ],
    "keyword_optimizations": [
        {"original": "原始措辞", "optimized": "优化后措辞", "reason": "与JD对齐的原因"}
    ],
    "overall_suggestions": ["整体优化建议1", "建议2"]
}
```

只返回JSON，不要多余文字。
"""


async def run(resume_info: dict, match_result: dict):
    """
    根据人岗匹配诊断结果优化简历措辞
    拔高项目技术亮点，使措辞贴合岗位需求，提高ATS通过率
    """
    # 构建优化输入
    optimize_input = f"""
=== 原始简历信息 ===
{json.dumps(resume_info, ensure_ascii=False, indent=2)}

=== 匹配诊断结果 ===
{json.dumps(match_result, ensure_ascii=False, indent=2)}

请针对诊断中发现的短板和差距，优化简历中相关部分的措辞描述。
"""

    messages = [
        {"role": "system", "content": "你是一位资深简历优化顾问，擅长STAR法则和ATS优化，只输出JSON格式结果。"},
        {"role": "user", "content": OPTIMIZE_PROMPT + optimize_input}
    ]
    resp = llm_chat(messages)

    # 解析大模型返回的JSON
    try:
        raw_content = resp.content.strip()
        if raw_content.startswith("```"):
            raw_content = raw_content.split("\n", 1)[1]
            if raw_content.endswith("```"):
                raw_content = raw_content[:-3]
        optimized = json.loads(raw_content)
    except json.JSONDecodeError:
        # 解析失败时返回兜底结果
        optimized = {
            "optimized_summary": "解析异常，请重试",
            "optimized_skills": {"highlighted": [], "reordered_skill_list": []},
            "optimized_projects": [],
            "keyword_optimizations": [],
            "overall_suggestions": []
        }

    return {
        "tool": "resume_optimize",
        "original_info": resume_info,
        "optimized_result": optimized,
        "optimize_notice": "已完成简历优化，请对比查看优化前后差异"
    }
