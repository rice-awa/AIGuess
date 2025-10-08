"""游戏相关API路由。"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from core.game_logic import GameLogic
from logger import setup_logger

logger = setup_logger(__name__)


def create_game_blueprint(game_logic: GameLogic) -> Blueprint:
    """创建游戏相关蓝图。"""
    bp = Blueprint("game_api", __name__)

    @bp.route("/game/start", methods=["POST"])
    def start_game() -> tuple:
        payload = request.get_json(silent=True) or {}
        difficulty = payload.get("difficulty") or None
        category = payload.get("category") or None

        try:
            session = game_logic.start_game(difficulty, category)
            initial_hint = session.character.intro_hint or "我是一个神秘角色，开始向我提问吧！"
            return (
                jsonify(
                    {
                        "status": "success",
                        "data": {
                            "session_id": session.session_id,
                            "initial_hint": initial_hint,
                            "difficulty": session.difficulty,
                            "category": session.category,
                        },
                    }
                ),
                200,
            )
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("创建游戏会话失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    @bp.route("/game/question", methods=["POST"])
    def ask_question() -> tuple:
        payload = request.get_json(silent=True) or {}
        session_id = payload.get("session_id")
        question = (payload.get("question") or "").strip()

        if not session_id:
            return jsonify({"status": "error", "message": "缺少session_id"}), 400
        if not question:
            return jsonify({"status": "error", "message": "问题不能为空"}), 400

        try:
            response = game_logic.process_question(session_id, question)
            return jsonify({"status": "success", "data": response}), 200
        except KeyError:
            return jsonify({"status": "error", "message": "会话不存在"}), 404
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("处理问题失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    @bp.route("/game/guess", methods=["POST"])
    def submit_guess() -> tuple:
        payload = request.get_json(silent=True) or {}
        session_id = payload.get("session_id")
        guess = (payload.get("guess") or "").strip()

        if not session_id:
            return jsonify({"status": "error", "message": "缺少session_id"}), 400
        if not guess:
            return jsonify({"status": "error", "message": "答案不能为空"}), 400

        try:
            if guess == "__surrender__":
                result = game_logic.surrender(session_id)
            else:
                result = game_logic.check_answer(session_id, guess)
            return jsonify({"status": "success", "data": result}), 200
        except KeyError:
            return jsonify({"status": "error", "message": "会话不存在"}), 404
        except ValueError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("提交答案失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    @bp.route("/game/hint", methods=["GET"])
    def get_hint() -> tuple:
        session_id = request.args.get("session_id")
        if not session_id:
            return jsonify({"status": "error", "message": "缺少session_id"}), 400

        try:
            result = game_logic.provide_hint(session_id)
            return jsonify({"status": "success", "data": result}), 200
        except KeyError:
            return jsonify({"status": "error", "message": "会话不存在"}), 404
        except ValueError as exc:
            return jsonify({"status": "error", "message": str(exc)}), 400
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("获取提示失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    @bp.route("/game/result", methods=["GET"])
    def get_result() -> tuple:
        session_id = request.args.get("session_id")
        if not session_id:
            return jsonify({"status": "error", "message": "缺少session_id"}), 400
        try:
            result = game_logic.get_result(session_id)
            return jsonify({"status": "success", "data": result}), 200
        except KeyError:
            return jsonify({"status": "error", "message": "会话不存在"}), 404
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("获取结果失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    return bp
