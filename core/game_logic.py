"""游戏逻辑模块。"""

from __future__ import annotations

import os
import re
import shutil
import uuid
from datetime import datetime
from typing import Dict, Optional, Tuple

from logger import setup_logger
from models import CharacterRole, GameHistory, GameHistoryStore, GameSession

from .response_generator import ResponseGenerator
from .role_manager import RoleManager

logger = setup_logger(__name__)


class GameLogic:
    """游戏逻辑处理器。"""

    MAX_QUESTIONS = 15
    HINT_THRESHOLD = 10

    def __init__(
        self,
        role_manager: RoleManager,
        responder: ResponseGenerator,
        session_dir: str = "sessions/active",
        history_dir: str = "sessions/history",
    ) -> None:
        self.role_manager = role_manager
        self.responder = responder
        self.session_dir = session_dir
        self.history_dir = history_dir
        self.history_store = GameHistoryStore(self.history_dir)
        self.sessions: Dict[str, GameSession] = {}
        os.makedirs(self.session_dir, exist_ok=True)

    # ------------------------------------------------------------------#
    # 会话生命周期
    # ------------------------------------------------------------------#
    def start_game(self, difficulty: Optional[str], category: Optional[str]) -> GameSession:
        """创建并返回新的游戏会话。"""
        character = self.role_manager.get_random_character(difficulty, category)
        session = GameSession(
            session_id=str(uuid.uuid4()),
            character=character,
            difficulty=difficulty or character.difficulty_level,
            category=category or character.category,
        )
        self.sessions[session.session_id] = session
        self.save_session(session)
        logger.info("创建新会话 %s，角色 %s", session.session_id, character.name)
        return session

    def load_session(self, session_id: str) -> GameSession:
        """加载会话，优先使用内存缓存。"""
        if session_id in self.sessions:
            return self.sessions[session_id]

        path = os.path.join(self.session_dir, f"session_{session_id}.json")
        if not os.path.exists(path):
            archive_path = os.path.join(self.history_dir, f"session_{session_id}.json")
            if os.path.exists(archive_path):
                path = archive_path
            else:
                raise KeyError(f"会话 {session_id} 不存在")

        session = GameSession.load_from_file(path)
        self.sessions[session_id] = session
        return session

    def save_session(self, session: GameSession) -> None:
        """持久化会话信息。"""
        session.save_to_file(self.session_dir)
        self.sessions[session.session_id] = session

    # ------------------------------------------------------------------#
    # 游戏流程
    # ------------------------------------------------------------------#
    def process_question(self, session_id: str, question: str) -> Dict[str, object]:
        """处理玩家提问并生成回答。"""
        session = self.load_session(session_id)

        if session.status != "playing":
            logger.info("会话 %s 已结束，返回终止信息", session_id)
            return self._build_game_over_payload(session, message="本局游戏已经结束。")

        guess_attempt = self._extract_guess_attempt(question, session.character.name)
        if guess_attempt:
            return self._handle_inline_guess(session, question, guess_attempt)

        if session.question_count >= self.MAX_QUESTIONS:
            logger.info("会话 %s 已达到提问上限", session_id)
            return self._handle_question_limit(session)

        answer = self.responder.generate_character_response(
            character=session.character,
            question=question,
            question_history=session.questions,
            question_count=session.question_count,
        )

        session.record_question(question, answer)
        self.save_session(session)

        hint_available, next_hint_at = self._compute_hint_status(session)

        payload: Dict[str, object] = {
            "answer": answer,
            "question_count": session.question_count,
            "hint_available": hint_available,
            "next_hint_at": next_hint_at,
        }
        payload["success"] = False

        if session.question_count >= self.MAX_QUESTIONS:
            payload.update(self._handle_question_limit(session))

        return payload

    def provide_hint(self, session_id: str) -> Dict[str, object]:
        """提供提示信息。"""
        session = self.load_session(session_id)

        if session.status != "playing":
            return self._build_game_over_payload(session, message="本局游戏已经结束。")

        available_hint = self._next_available_hint(session)
        if not available_hint:
            raise ValueError("暂时没有可用的提示")

        hint_text = available_hint["text"]
        hint_id = available_hint.get("id", hint_text)
        session.append_hint(hint_id)
        self.save_session(session)

        hint_available, next_hint_at = self._compute_hint_status(session)

        return {
            "hint": hint_text,
            "remaining_hints": max(0, len(session.character.hints) - len(session.hints_used)),
            "question_count": session.question_count,
            "hint_available": hint_available,
            "next_hint_at": next_hint_at,
        }

    def check_answer(self, session_id: str, guess: str) -> Dict[str, object]:
        """检查玩家的最终猜测。"""
        session = self.load_session(session_id)
        if session.status != "playing":
            return self._build_game_over_payload(session, message="本局已经结束，请查看最终结果。")

        if session.final_guess is not None:
            raise ValueError("你已经进行过最终猜测，无法再次提交。")

        is_correct, similarity = self._evaluate_guess(session.character, guess)
        session.mark_ended(is_correct=is_correct, end_reason="correct" if is_correct else "wrong_answer", final_guess=guess)
        self.save_session(session)
        self._archive_session(session, similarity_score=similarity)

        payload = self._build_game_over_payload(
            session,
            message="恭喜你，猜对了！" if is_correct else "答案不正确，本局游戏结束。",
        )
        payload["proximity"] = similarity
        payload["success"] = is_correct
        return payload

    def surrender(self, session_id: str) -> Dict[str, object]:
        """处理投降逻辑。"""
        session = self.load_session(session_id)
        if session.status != "playing":
            return self._build_game_over_payload(session, message="本局已经结束，请查看最终结果。")

        session.mark_ended(is_correct=False, end_reason="surrender", final_guess="__surrender__")
        self.save_session(session)
        self._archive_session(session, similarity_score=0.0)

        payload = self._build_game_over_payload(
            session,
            message="你选择了投降，正确答案已经揭晓。",
        )
        payload["answer"] = "既然你选择放弃，我只能告诉你真实的身份了。"
        return payload

    def get_result(self, session_id: str) -> Dict[str, object]:
        """获取游戏结果详情。"""
        session = self.load_session(session_id)
        return self._build_game_over_payload(session, include_conversation=True)

    # ------------------------------------------------------------------#
    # 辅助函数
    # ------------------------------------------------------------------#
    def _compute_hint_status(self, session: GameSession) -> Tuple[bool, Optional[int]]:
        next_hint = self._next_available_hint(session)
        if not next_hint:
            return False, None
        unlock_after = next_hint.get("unlock_after", self.HINT_THRESHOLD)
        if session.question_count >= int(unlock_after):
            return True, None
        return False, int(unlock_after)

    def _next_available_hint(self, session: GameSession) -> Optional[Dict[str, object]]:
        used_set = set(session.hints_used)
        for hint in session.character.hints:
            hint_id = hint.get("id") or hint.get("text")
            if hint_id in used_set:
                continue
            unlock_after = int(hint.get("unlock_after", self.HINT_THRESHOLD))
            if session.question_count >= unlock_after:
                return hint
        return None

    def _handle_question_limit(self, session: GameSession) -> Dict[str, object]:
        if session.status == "playing":
            session.mark_ended(is_correct=False, end_reason="question_limit")
            self.save_session(session)
            self._archive_session(session, similarity_score=0.0)

        payload = self._build_game_over_payload(
            session,
            message="已经达到提问次数上限，正确答案将在结果页展示。",
        )
        payload["reveal_message"] = "问题数量已经达到上限，请移步结果页查看答案。"
        return payload

    def _evaluate_guess(self, character: CharacterRole, guess: str) -> Tuple[bool, float]:
        answer = character.name.lower().strip()
        cleaned_guess = guess.lower().strip()
        is_correct = cleaned_guess == answer
        normalized_answer = self._normalize_text(character.name)
        normalized_guess = self._normalize_text(guess)

        if not is_correct:
            if normalized_guess == normalized_answer:
                is_correct = True
            elif normalized_guess and normalized_guess in normalized_answer:
                is_correct = True
            elif normalized_answer and normalized_answer in normalized_guess:
                is_correct = True

        proximity = self.responder.detect_answer_proximity(guess, character.name)
        if not is_correct and proximity >= 0.85:
            is_correct = True

        return is_correct, proximity

    def _build_game_over_payload(
        self,
        session: GameSession,
        message: Optional[str] = None,
        include_conversation: bool = False,
    ) -> Dict[str, object]:
        character_payload = {
            "name": session.character.name,
            "category": session.character.category,
            "time_period": session.character.time_period,
            "difficulty": session.character.difficulty_level,
            "key_features": session.character.key_features,
            "achievements": session.character.achievements,
            "knowledge_areas": session.character.knowledge_areas,
            "background": session.character.background_info,
        }

        summary = self._build_summary(session)

        payload: Dict[str, object] = {
            "session_id": session.session_id,
            "game_over": True,
            "is_correct": bool(session.is_correct),
            "success": bool(session.is_correct),
            "final_guess": session.final_guess,
            "end_reason": session.end_reason or ("correct" if session.is_correct else "wrong_answer"),
            "character_info": character_payload,
            "game_summary": summary,
            "message": message,
        }

        if include_conversation:
            payload["conversation"] = session.questions

        return payload

    def _build_summary(self, session: GameSession) -> Dict[str, object]:
        start_time = self._parse_iso(session.start_time)
        end_time = self._parse_iso(session.end_time) if session.end_time else datetime.utcnow()
        duration = max(0, int((end_time - start_time).total_seconds()))
        return {
            "total_questions": session.question_count,
            "hints_used": len(session.hints_used),
            "duration": duration,
            "difficulty": session.difficulty,
        }

    def _archive_session(self, session: GameSession, similarity_score: float) -> None:
        history = GameHistory(
            session_id=session.session_id,
            character_name=session.character.name,
            result="胜利" if session.is_correct else "失败",
            difficulty=session.difficulty,
            question_count=session.question_count,
            hints_used=len(session.hints_used),
            duration_seconds=self._build_summary(session)["duration"],
            end_reason=session.end_reason or "",
        )
        self.history_store.save(history)
        active_path = os.path.join(self.session_dir, f"session_{session.session_id}.json")
        archive_path = os.path.join(self.history_dir, f"session_{session.session_id}.json")
        try:
            shutil.move(active_path, archive_path)
        except FileNotFoundError:
            logger.debug("会话文件 %s 不存在，可能已移动。", active_path)
        except shutil.Error as exc:
            logger.warning("移动会话文件失败: %s", exc)
        logger.info(
            "会话 %s 结束，正确性=%s，相似度=%.2f",
            session.session_id,
            session.is_correct,
            similarity_score,
        )

    @staticmethod
    def _parse_iso(value: Optional[str]) -> datetime:
        if not value:
            return datetime.utcnow()
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return datetime.utcnow()

    def _handle_inline_guess(self, session: GameSession, question: str, guess: str) -> Dict[str, object]:
        """处理在对话中直接猜测身份的情况。"""
        is_correct, similarity = self._evaluate_guess(session.character, guess)
        if is_correct:
            answer_text = f"🎉 好眼力！我正是{session.character.name}。"
            end_reason = "correct"
            message = "恭喜你，猜对了！"
        else:
            answer_text = f"很遗憾，我并不是{guess}。本局游戏就到这里吧。"
            end_reason = "wrong_answer"
            message = "答案不正确，本局游戏结束。"

        session.record_question(question, answer_text)
        session.mark_ended(is_correct=is_correct, end_reason=end_reason, final_guess=guess)
        self.save_session(session)
        self._archive_session(session, similarity_score=similarity)

        payload = self._build_game_over_payload(session, message=message)
        payload.update(
            {
                "answer": answer_text,
                "question_count": session.question_count,
                "hint_available": False,
                "next_hint_at": None,
                "proximity": similarity,
                "success": is_correct,
            }
        )
        return payload

    @staticmethod
    def _extract_guess_attempt(question: str, character_name: str) -> Optional[str]:
        """尝试从玩家问题中识别猜测。"""
        content = question.strip()
        if len(content) <= 1:
            return None

        lowered = content.lower()
        guess_markers = ["我猜", "猜测", "猜想", "猜到", "猜中", "猜的", "答案", "身份", "名字", "叫"]
        direct_markers = ["你是", "您是", "是不是你", "是不是您"]
        has_keyword = any(marker in lowered for marker in guess_markers)
        has_direct_marker = any(marker in lowered for marker in direct_markers)
        if not has_keyword and not has_direct_marker:
            simplified = re.sub(r"[?？。！!～~、,，\s]+$", "", content)
            simplified = re.sub(r"^[“\"'‘’\s]+", "", simplified)
            simplified = simplified.strip()
            if GameLogic._looks_like_name_guess(simplified):
                return simplified
            return None

        patterns = [
            r"(?:你|您)?是不是(?P<guess>.+)",
            r"(?:你|您)?是(?P<guess>.+?)(?:吗|嘛|么|呢)?$",
            r"^是不是(?P<guess>.+)$",
            r"我猜(?:你|您)?是(?P<guess>.+)",
            r"^(?P<guess>.+?)是不是(?:你|您)",
        ]

        for pattern in patterns:
            match = re.search(pattern, content, flags=re.IGNORECASE)
            if not match:
                continue
            guess = match.group("guess").strip()
            guess = re.sub(r"[?？。！!～~、,，\s]+$", "", guess)
            guess = re.sub(r"^(叫|名为|就是)", "", guess).strip()
            if not guess:
                continue
            if guess in {"谁", "谁呀", "谁啊", "哪位", "什么", "啥"}:
                continue
            if not has_keyword and not GameLogic._looks_like_name_guess(guess):
                continue
            normalized_guess = GameLogic._normalize_text(guess)
            normalized_answer = GameLogic._normalize_text(character_name)
            if normalized_guess == normalized_answer:
                return character_name
            return guess

        return None

    @staticmethod
    def _normalize_text(value: str) -> str:
        """正则化文本用于模糊匹配。"""
        cleaned = re.sub(r"[·•.\-_\s\u3000，。,！!？?\(\)（）“”\"'‘’]", "", value.lower())
        return cleaned

    @staticmethod
    def _looks_like_name_guess(guess: str) -> bool:
        """判断提取出的文本是否更像人名而非属性问题。"""
        normalized = GameLogic._normalize_text(guess)
        if len(normalized) < 2:
            return False
        if len(normalized) > 20:
            return False

        if any(token in guess for token in ["什么", "哪", "几", "多大", "多少", "如何", "怎么"]):
            return False

        attribute_endings = ("人", "家", "者", "师", "国", "洲", "城", "市", "省", "族", "界", "队", "国人", "时代", "朝", "朝代", "国家", "地方", "职业", "角色", "人物", "帝")
        if any(guess.endswith(end) for end in attribute_endings):
            return False

        return True
