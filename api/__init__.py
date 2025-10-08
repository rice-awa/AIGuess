"""API蓝图初始化。"""

from __future__ import annotations

from flask import Flask

from core.game_logic import GameLogic

from .game_routes import create_game_blueprint
from .user_routes import create_user_blueprint


def register_api(app: Flask, game_logic: GameLogic) -> None:
    """注册所有API蓝图。"""
    app.register_blueprint(create_game_blueprint(game_logic), url_prefix="/api")
    app.register_blueprint(create_user_blueprint(game_logic), url_prefix="/api")
