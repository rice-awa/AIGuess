"""角色数据模型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class CharacterRole:
    """角色数据类。"""

    character_id: str
    name: str
    category: str
    time_period: str
    key_features: List[str]
    personality: List[str]
    knowledge_areas: List[str]
    difficulty_level: str
    hints: List[Dict[str, str]]
    background_info: str
    achievements: List[str] = field(default_factory=list)
    intro_hint: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CharacterRole":
        """从字典创建角色实例，并验证必需字段。"""
        required_fields = [
            "character_id",
            "name",
            "category",
            "time_period",
            "key_features",
            "personality",
            "knowledge_areas",
            "difficulty_level",
            "hints",
            "background_info",
        ]

        missing = [field for field in required_fields if field not in data]
        if missing:
            raise ValueError(f"角色配置缺少必填字段: {', '.join(missing)}")

        return cls(
            character_id=str(data["character_id"]),
            name=str(data["name"]),
            category=str(data["category"]),
            time_period=str(data["time_period"]),
            key_features=list(data["key_features"]),
            personality=list(data["personality"]),
            knowledge_areas=list(data["knowledge_areas"]),
            difficulty_level=str(data["difficulty_level"]),
            hints=list(data["hints"]),
            background_info=str(data["background_info"]),
            achievements=list(data.get("achievements", [])),
            intro_hint=data.get("intro_hint"),
        )

    def to_public_summary(self) -> Dict[str, str]:
        """返回可公开展示的角色摘要信息。"""
        return {
            "name": self.name,
            "category": self.category,
            "time_period": self.time_period,
            "difficulty": self.difficulty_level,
        }
