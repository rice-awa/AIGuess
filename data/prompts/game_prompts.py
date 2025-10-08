"""游戏流程相关Prompt模板。"""

DISCLOSURE_CONTROL_PROMPT = """
分析以下问答场景，判断回答是否会过早暴露角色身份：

【角色】{character_name}
【问题历史】{question_history}
【当前问题】{current_question}
【建议回答】{proposed_answer}
【问题数量】{question_count}

【评估标准】
1. 当前回答是否会直接暴露身份？
2. 累计信息是否已经足够让玩家猜出答案？
3. 是否需要增加真实但不明显的信息？
4. 是否到了给予明确提示的时机？

请输出JSON格式：
{{
  "disclosure_level": "low/medium/high",
  "risk_assessment": "风险评估说明",
  "suggested_modifications": "修改建议",
  "final_answer": "最终建议的回答"
}}
""".strip()
