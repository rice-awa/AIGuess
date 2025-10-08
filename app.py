"""Flask 应用入口。"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from flask import Flask, render_template

from api import register_api
from core import GameLogic, ModelConfig, ResponseGenerator, RoleManager
from logger import setup_logger

logger = setup_logger(__name__)


def create_app(config_path: str = "config.json") -> Flask:
    """创建并配置Flask应用。"""
    load_dotenv()
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["JSON_AS_ASCII"] = False

    role_manager = RoleManager()
    model = _try_load_model(config_path)
    responder = ResponseGenerator(model=model, hint_threshold=GameLogic.HINT_THRESHOLD)
    game_logic = GameLogic(role_manager=role_manager, responder=responder)

    register_api(app, game_logic)
    _register_page_routes(app)

    # 暴露给测试用例
    app.game_logic = game_logic  # type: ignore[attr-defined]
    return app


def _try_load_model(config_path: str) -> Optional[Any]:
    """尝试加载LLM模型，不成功则使用规则回退。"""
    config: Optional[ModelConfig] = None
    try:
        config = ModelConfig.from_config(config_path)
    except FileNotFoundError:
        logger.warning("未找到配置文件 %s，尝试从环境变量加载模型配置。", config_path)
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("读取配置文件失败，将尝试环境变量: %s", exc)

    if config is None:
        try:
            config = ModelConfig.from_env()
        except Exception as exc:  # pylint: disable=broad-except
            logger.warning("无法根据环境变量创建模型配置，将使用回退回答: %s", exc)
            return None

    try:
        return config.create_model()
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("模型初始化失败，将使用回退回答: %s", exc)
        return None


def _register_page_routes(app: Flask) -> None:
    """注册页面路由。"""

    @app.route("/")
    def index() -> str:
        return render_template("index.html")

    @app.route("/game")
    def game() -> str:
        return render_template("game.html")

    @app.route("/result")
    def result() -> str:
        return render_template("result.html")


def _load_server_config(path: str) -> Dict[str, Any]:
    """加载服务器运行配置。"""
    if not os.path.exists(path):
        return {"host": "0.0.0.0", "port": 5000, "debug": True}

    try:
        with open(path, "r", encoding="utf-8") as fp:
            config = json.load(fp)
        server_config = config.get("server", {})
        return {
            "host": server_config.get("host", "0.0.0.0"),
            "port": server_config.get("port", 5000),
            "debug": server_config.get("debug", True),
        }
    except Exception as exc:  # pylint: disable=broad-except
        logger.warning("读取服务器配置失败，将使用默认值: %s", exc)
        return {"host": "0.0.0.0", "port": 5000, "debug": True}


if __name__ == "__main__":
    server_cfg = _load_server_config("config.json")
    app = create_app("config.json")

    logger.info(
        "启动 AI猜猜我是谁 服务，地址 http://%s:%s (debug=%s)",
        server_cfg["host"],
        server_cfg["port"],
        server_cfg["debug"],
    )
    app.run(host=server_cfg["host"], port=server_cfg["port"], debug=server_cfg["debug"])
