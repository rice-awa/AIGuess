"""游戏会话数据模型。"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from models.character import CharacterRole


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


@dataclass
class GameSession:
    """游戏会话类。"""

    session_id: str
    character: CharacterRole
    difficulty: str
    category: str
    start_time: str = field(default_factory=_now_iso)
    player_id: Optional[str] = None
    questions: List[Dict[str, str]] = field(default_factory=list)
    hints_used: List[str] = field(default_factory=list)
    question_count: int = 0
    status: str = "playing"
    final_guess: Optional[str] = None
    is_correct: Optional[bool] = None
    end_reason: Optional[str] = None
    end_time: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "GameSession":
        """从字典恢复会话。"""
        character_data = data.get("character")
        if not isinstance(character_data, dict):
            raise ValueError("会话数据缺少角色信息")

        character = CharacterRole.from_dict(character_data)
        return cls(
            session_id=str(data["session_id"]),
            character=character,
            difficulty=str(data.get("difficulty", character.difficulty_level)),
            category=str(data.get("category", character.category)),
            start_time=str(data.get("start_time", _now_iso())),
            player_id=data.get("player_id"),
            questions=list(data.get("questions", [])),
            hints_used=list(data.get("hints_used", [])),
            question_count=int(data.get("question_count", 0)),
            status=str(data.get("status", "playing")),
            final_guess=data.get("final_guess"),
            is_correct=data.get("is_correct"),
            end_reason=data.get("end_reason"),
            end_time=data.get("end_time"),
        )

    def record_question(self, question: str, answer: str) -> None:
        """记录一次问答。"""
        self.questions.append(
            {
                "question": question,
                "answer": answer,
                "timestamp": _now_iso(),
            }
        )
        self.question_count = len(self.questions)

    def mark_ended(self, is_correct: bool, end_reason: str, final_guess: Optional[str] = None) -> None:
        """标记会话结束。"""
        self.status = "won" if is_correct else "lost"
        self.is_correct = is_correct
        self.end_reason = end_reason
        self.final_guess = final_guess
        self.end_time = _now_iso()

    def append_hint(self, hint: str) -> None:
        """记录使用的提示。"""
        self.hints_used.append(hint)

    def to_dict(self) -> Dict[str, object]:
        """转换为可序列化字典。"""
        payload = asdict(self)
        payload["character"] = asdict(self.character)
        return payload

    def save_to_file(self, base_dir: str) -> str:
        """保存到JSON文件。"""
        os.makedirs(base_dir, exist_ok=True)
        path = os.path.join(base_dir, f"session_{self.session_id}.json")
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(self.to_dict(), fp, ensure_ascii=False, indent=2)
        return path

    @classmethod
    def load_from_file(cls, path: str) -> "GameSession":
        """从JSON文件加载会话。"""
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return cls.from_dict(data)
