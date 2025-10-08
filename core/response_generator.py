"""AI回答生成模块。"""

from __future__ import annotations

import random
import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional

from langchain_core.messages import AIMessage
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.language_models.chat_models import BaseChatModel

from data.prompts import CHARACTER_ROLE_PROMPT, DISCLOSURE_CONTROL_PROMPT
from logger import setup_logger
from models.character import CharacterRole

logger = setup_logger(__name__)


class ResponseGenerator:
    """AI回答生成器。"""

    def __init__(self, model: Optional[BaseChatModel], hint_threshold: int = 10) -> None:
        self.model = model
        self.hint_threshold = hint_threshold
        self.character_prompt = PromptTemplate.from_template(CHARACTER_ROLE_PROMPT)
        self.control_prompt = PromptTemplate.from_template(DISCLOSURE_CONTROL_PROMPT)
        self.parser = JsonOutputParser()

    def generate_character_response(
        self,
        character: CharacterRole,
        question: str,
        question_history: List[Dict[str, str]],
        question_count: int,
    ) -> str:
        """生成符合角色设定的回答。"""
        context = {
            "character_name": character.name,
            "character_info": "; ".join(character.key_features),
            "personality_traits": "、".join(character.personality),
            "time_period": character.time_period,
            "achievements": "、".join(character.achievements) or "暂未公开",
            "knowledge_areas": "、".join(character.knowledge_areas),
            "question_count": question_count,
            "hint_threshold": self.hint_threshold,
            "question_history": self._format_history(question_history),
            "player_question": question,
        }

        if self.model:
            try:
                prompt = self.character_prompt.format(**context)
                response = self.model.invoke(prompt)
                if isinstance(response, AIMessage):
                    answer = response.content
                else:
                    answer = str(response)
            except Exception as exc:  # pylint: disable=broad-except
                logger.error("调用LLM生成回答失败: %s", exc)
                answer = self._fallback_answer(character, question, question_history)
        else:
            answer = self._fallback_answer(character, question, question_history)

        return self.control_information_disclosure(
            character=character,
            proposed_answer=answer,
            question_count=question_count,
            question_history=question_history,
            current_question=question,
        )

    def control_information_disclosure(
        self,
        character: CharacterRole,
        proposed_answer: str,
        question_count: int,
        question_history: Optional[List[Dict[str, str]]] = None,
        current_question: Optional[str] = None,
    ) -> str:
        """控制信息披露程度，避免过早暴露身份。"""
        history = question_history or []

        if not self.model:
            return self._basic_control(character, proposed_answer, question_count)

        try:
            prompt = self.control_prompt.format(
                character_name=character.name,
                question_history=self._format_history(history),
                current_question=current_question or "",
                proposed_answer=proposed_answer,
                question_count=question_count,
            )
            response = self.model.invoke(prompt)
            content = response.content if isinstance(response, AIMessage) else str(response)
            parsed = self.parser.parse(content)
            final_answer = parsed.get("final_answer") or proposed_answer
            disclosure_level = (parsed.get("disclosure_level") or "medium").lower()
            if disclosure_level == "high" and question_count < self.hint_threshold:
                final_answer = self._basic_control(character, final_answer, question_count)
            return final_answer
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("披露控制调用失败，使用基础策略: %s", exc)
            return self._basic_control(character, proposed_answer, question_count)

    def detect_answer_proximity(self, guess: str, correct_answer: str) -> float:
        """检测玩家猜测与正确答案的接近程度。"""
        guess_norm = re.sub(r"\s+", "", guess.lower())
        answer_norm = re.sub(r"\s+", "", correct_answer.lower())
        if not guess_norm or not answer_norm:
            return 0.0
        return SequenceMatcher(None, guess_norm, answer_norm).ratio()

    def _fallback_answer(
        self,
        character: CharacterRole,
        question: str,
        question_history: List[Dict[str, str]],
    ) -> str:
        """无法调用模型时的简单规则回答。"""
        clues = character.key_features + character.achievements + character.knowledge_areas
        random.shuffle(clues)
        snippet = "，".join(clues[:2]) if clues else "保持神秘"
        tone = character.personality[0] if character.personality else "谨慎"
        if "是谁" in question or "名字" in question:
            return f"我暂时还不能透露姓名，不过你可以从{snippet}这些线索继续推理。"
        return f"以{tone}的性格，我会提示你关注{snippet}，这可能会帮助你更接近答案。"

    def _basic_control(
        self,
        character: CharacterRole,
        answer: str,
        question_count: int,
    ) -> str:
        """基础信息披露控制策略。"""
        sanitized = answer
        name_pattern = re.compile(re.escape(character.name), re.IGNORECASE)
        if question_count < self.hint_threshold:
            sanitized = name_pattern.sub("这个身份", sanitized)
        if question_count < max(self.hint_threshold // 2, 1):
            sanitized = re.sub(r"(我是|我的名字是)[^。！]*", "我暂时还不方便说出身份，但可以多谈经历。", sanitized)
        return sanitized

    def _format_history(self, history: List[Dict[str, str]]) -> str:
        """格式化问答历史用于Prompt。"""
        if not history:
            return "暂无历史"
        lines = []
        for idx, item in enumerate(history[-5:], start=1):
            player = item.get("question", "")
            role = item.get("answer", "")
            lines.append(f"{idx}. 玩家: {player}\n   角色: {role}")
        return "\n".join(lines)
