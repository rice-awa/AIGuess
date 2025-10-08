"""游戏历史记录模型。"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Dict, List


def _now_iso() -> str:
    return datetime.utcnow().isoformat()


@dataclass
class GameHistory:
    """单局历史记录。"""

    session_id: str
    character_name: str
    result: str
    difficulty: str
    question_count: int
    hints_used: int
    duration_seconds: int
    end_reason: str
    finished_at: str = field(default_factory=_now_iso)

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


class GameHistoryStore:
    """文件形式的历史记录存储。"""

    def __init__(self, history_dir: str) -> None:
        self.history_dir = history_dir
        os.makedirs(self.history_dir, exist_ok=True)

    def _file_path(self, session_id: str) -> str:
        return os.path.join(self.history_dir, f"{session_id}.json")

    def save(self, history: GameHistory) -> None:
        path = self._file_path(history.session_id)
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(history.to_dict(), fp, ensure_ascii=False, indent=2)

    def list_recent(self, limit: int = 20) -> List[Dict[str, object]]:
        entries = []
        for name in sorted(os.listdir(self.history_dir), reverse=True):
            if not name.endswith(".json"):
                continue
            path = os.path.join(self.history_dir, name)
            try:
                with open(path, "r", encoding="utf-8") as fp:
                    entries.append(json.load(fp))
            except json.JSONDecodeError:
                continue
            if len(entries) >= limit:
                break
        return entries
