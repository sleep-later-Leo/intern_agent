import json
import yaml
from core.llm_client import llm_chat

with open("config/tools.yaml", "r", encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

INTERVIEW_PROMPT = """你是一位资深技术面试官，请根据岗位JD和候选人简历，生成针对性的面试题目及参考答案。

要求覆盖以下维度：
1. **技术基础**：JD要求核心技术栈的基础知识考察
2. **项目深挖**：针对简历项目的技术选型、难点攻克、架构设计提问
3. **系统设计**：与岗位相关的场景设计题
4. **行为面试**：团队协作、冲突处理、项目推进相关问题
5. **短板验证**：针对匹配诊断中发现的技能短板，设计验证性问题

请以JSON格式返回（5道题，每个维度1道）：
```json
{
    "interview_title": "XXX岗位面试题",
    "total_questions": 5,
    "estimated_duration": "25分钟",
    "questions": [
        {
            "id": 1,
            "category": "技术基础",
            "question": "面试题目",
            "reference_answer": "参考答案要点"
        }
    ],
    "interview_tips": ["面试官注意事项"]
}
```

只返回JSON，不要多余文字。
"""


async def run(jd_info: dict, resume_info: dict):
    """
    根据JD和候选人简历，生成岗位针对性面试题及参考答案
    覆盖技术基础、项目深挖、系统设计、行为面试、短板验证五个维度
    """
    # 构建面试题生成输入
    interview_input = f"""
=== 岗位JD信息 ===
{json.dumps(jd_info, ensure_ascii=False, indent=2)}

=== 候选人简历信息 ===
{json.dumps(resume_info, ensure_ascii=False, indent=2)}

请基于以上信息生成针对性面试题，重点考察JD要求但简历中体现不足的技能点。
"""

    messages = [
        {"role": "system", "content": "你是一位资深技术面试官，擅长设计高质量的面试题，只输出JSON格式结果。"},
        {"role": "user", "content": INTERVIEW_PROMPT + interview_input}
    ]
    resp = llm_chat(messages)

    # 解析大模型返回的JSON
    try:
        raw_content = resp.content.strip()
        # 安全移除 markdown code fence
        if raw_content.startswith("```"):
            # 去掉首行 ``` 或 ```json
            lines = raw_content.split("\n")
            if len(lines) > 1:
                raw_content = "\n".join(lines[1:])  # 去掉首行 fence
            else:
                raw_content = raw_content[3:]  # 单行 fence 直接去掉前缀
            if raw_content.endswith("```"):
                raw_content = raw_content[:-3]
        question_set = json.loads(raw_content.strip())
    except (json.JSONDecodeError, IndexError):
        # 解析失败时返回兜底结果
        question_set = {
            "interview_title": "面试题生成",
            "total_questions": 0,
            "estimated_duration": "未知",
            "questions": [],
            "interview_tips": ["生成异常，请重试"]
        }

    # 统计各维度题目分布
    category_dist = {}
    for q in question_set.get("questions", []):
        cat = q.get("category", "未分类")
        category_dist[cat] = category_dist.get(cat, 0) + 1

    return {
        "tool": "generate_interview_question",
        "jd_position": jd_info.get("position_name", "未知岗位"),
        "question_set": question_set,
        "category_distribution": category_dist,
        "generate_notice": f"已生成 {question_set.get('total_questions', 0)} 道面试题，覆盖技术基础、项目深挖、系统设计、行为面试、短板验证五大维度"
    }
