"""角色管理模块，负责加载和筛选角色配置。"""

from __future__ import annotations

import json
import os
import random
from typing import Dict, List, Optional

from logger import setup_logger
from models.character import CharacterRole

logger = setup_logger(__name__)


class RoleManager:
    """角色管理器。"""

    def __init__(self, characters_dir: str = "data/characters") -> None:
        self.characters_dir = characters_dir
        self._cache: Dict[str, CharacterRole] = {}
        self._loaded = False

    def _walk_character_files(self) -> List[str]:
        files = []
        for root, _, filenames in os.walk(self.characters_dir):
            for name in filenames:
                if name.endswith(".json"):
                    files.append(os.path.join(root, name))
        return files

    def _load_all(self) -> None:
        if self._loaded:
            return

        files = self._walk_character_files()
        if not files:
            logger.warning("角色目录 %s 为空，请添加角色配置文件", self.characters_dir)

        for path in files:
            try:
                with open(path, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                character = CharacterRole.from_dict(data)
                self._cache[character.character_id] = character
            except Exception as exc:  # pylint: disable=broad-except
                logger.error("加载角色失败 %s: %s", path, exc)
        self._loaded = True

    def load_character(self, character_id: str) -> CharacterRole:
        """按ID加载角色。"""
        self._load_all()
        if character_id not in self._cache:
            raise KeyError(f"未找到角色 {character_id}")
        return self._cache[character_id]

    def list_characters(self) -> List[CharacterRole]:
        """返回全部角色列表。"""
        self._load_all()
        return list(self._cache.values())

    def get_random_character(self, difficulty: Optional[str], category: Optional[str]) -> CharacterRole:
        """根据难度和类别随机选择角色。"""
        self._load_all()
        candidates = list(self._cache.values())

        if category and category.lower() != "random":
            filtered = [c for c in candidates if c.category.lower() == category.lower()]
            if filtered:
                candidates = filtered

        if difficulty and difficulty.lower() != "random":
            filtered = [c for c in candidates if c.difficulty_level.lower() == difficulty.lower()]
            if filtered:
                candidates = filtered

        if not candidates:
            raise ValueError("没有可用的角色，请检查角色配置")

        return random.choice(candidates)

    def validate_character_data(self, data: Dict[str, object]) -> bool:
        """验证角色数据结构是否有效。"""
        try:
            CharacterRole.from_dict(data)
        except ValueError as exc:
            logger.error("角色数据验证失败: %s", exc)
            return False
        return True
