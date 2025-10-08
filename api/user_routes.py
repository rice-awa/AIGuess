"""用户与历史相关API路由。"""

from __future__ import annotations

from flask import Blueprint, jsonify

from core.game_logic import GameLogic
from logger import setup_logger

logger = setup_logger(__name__)


def create_user_blueprint(game_logic: GameLogic) -> Blueprint:
    """创建用户数据相关蓝图。"""
    bp = Blueprint("user_api", __name__)

    @bp.route("/user/history", methods=["GET"])
    def list_history() -> tuple:
        try:
            raw_history = game_logic.history_store.list_recent(limit=20)
            game_list = [
                {
                    "session_id": item.get("session_id"),
                    "character_name": item.get("character_name"),
                    "result": item.get("result"),
                    "difficulty": item.get("difficulty"),
                    "question_count": item.get("question_count"),
                    "date": item.get("finished_at"),
                }
                for item in raw_history
            ]
            return jsonify({"status": "success", "data": {"game_list": game_list}}), 200
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("获取历史记录失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    @bp.route("/user/stats", methods=["GET"])
    def user_stats() -> tuple:
        try:
            records = game_logic.history_store.list_recent(limit=200)
            total = len(records)
            win_count = sum(1 for r in records if (r.get("result") or "").strip() == "胜利")
            avg_questions = (
                sum(r.get("question_count", 0) or 0 for r in records) / total if total else 0
            )
            stats = {
                "total_games": total,
                "win_count": win_count,
                "win_rate": round(win_count / total, 2) if total else 0,
                "average_questions": round(avg_questions, 2),
            }
            return jsonify({"status": "success", "data": stats}), 200
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("获取统计信息失败")
            return jsonify({"status": "error", "message": str(exc)}), 500

    return bp
