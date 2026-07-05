import json
import yaml
from core.llm_client import llm_chat

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

MATCH_PROMPT = """你是一位资深技术面试官，请对比以下简历信息和岗位JD信息，输出人岗匹配诊断结果。

要求以JSON格式返回：
```json
{
    "overall_score": 75,
    "skill_match": {
        "matched": ["双方都有的技术"],
        "missing": ["JD要求但简历缺失的技术"],
        "match_rate": "70%"
    },
    "experience_match": {
        "level": "匹配/部分匹配/不匹配",
        "detail": "详细分析说明"
    },
    "advantages": ["候选人优势点1", "优势点2"],
    "gaps": ["候选人与岗位差距1", "差距2"],
    "suggestions": ["提升建议1", "面试重点考察方向"]
}
```

只返回JSON，不要多余文字。
"""


async def run(resume_info: dict, jd_info: dict):
    """
    人岗匹配诊断：对比简历与JD，计算匹配度，输出短板与优势
    """
    # 构建对比提示
    compare_text = f"""
=== 简历信息 ===
{json.dumps(resume_info, ensure_ascii=False, indent=2)}

=== 岗位JD信息 ===
{json.dumps(jd_info, ensure_ascii=False, indent=2)}
"""

    messages = [
        {"role": "system", "content": "你是一位资深技术面试官，擅长人岗匹配诊断，只输出JSON格式结果。"},
        {"role": "user", "content": MATCH_PROMPT + compare_text}
    ]
    resp = llm_chat(messages)

    # 解析大模型返回的JSON
    try:
        raw_content = resp.content.strip()
        if raw_content.startswith("```"):
            raw_content = raw_content.split("\n", 1)[1]
            if raw_content.endswith("```"):
                raw_content = raw_content[:-3]
        match_result = json.loads(raw_content)
    except json.JSONDecodeError:
        # 解析失败时返回兜底结果
        match_result = {
            "overall_score": 0,
            "skill_match": {"matched": [], "missing": [], "match_rate": "0%"},
            "experience_match": {"level": "无法判断", "detail": "解析异常"},
            "advantages": [],
            "gaps": [],
            "suggestions": []
        }

    return {
        "tool": "resume_match",
        "overall_score": match_result.get("overall_score", 0),
        "match_detail": match_result,
        "diagnose_notice": "已完成人岗匹配诊断，请查看详细匹配报告"
    }
