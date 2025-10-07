from flask import Flask, request, render_template, jsonify
import uuid
from datetime import datetime

app = Flask(__name__)

# 模拟会话存储（实际项目中应使用数据库或文件系统）
sessions = {}

# ========================================
# 页面路由
# ========================================

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')

@app.route('/game')
def game():
    """游戏页面"""
    return render_template('game.html')

@app.route('/result')
def result():
    """结果页面"""
    return render_template('result.html')

# ========================================
# API路由 - 游戏相关
# ========================================

@app.route('/api/game/start', methods=['POST'])
def start_game():
    """
    开始新游戏

    Request Body:
    {
        "difficulty": "easy|medium|hard",  // 可选
        "category": "historical|literary|film|fictional"  // 可选
    }

    Response:
    {
        "status": "success",
        "data": {
            "session_id": "uuid",
            "initial_hint": "提示文本",
            "difficulty": "medium",
            "category": "historical"
        }
    }
    """
    try:
        data = request.get_json() or {}
        difficulty = data.get('difficulty', 'medium')
        category = data.get('category', 'historical')

        # 生成会话ID
        session_id = str(uuid.uuid4())

        # 创建会话数据（模拟）
        sessions[session_id] = {
            'session_id': session_id,
            'difficulty': difficulty,
            'category': category,
            'character': {
                'name': '拿破仑·波拿巴',
                'category': '历史人物',
                'time_period': '1769-1821',
                'key_features': ['法国皇帝', '军事天才', '拿破仑法典'],
            },
            'questions': [],
            'question_count': 0,
            'hints_used': 0,
            'start_time': datetime.now().isoformat(),
        }

        return jsonify({
            'status': 'success',
            'data': {
                'session_id': session_id,
                'initial_hint': '我是一个真实存在过的人物，开始向我提问吧！',
                'difficulty': difficulty,
                'category': category,
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/game/question', methods=['POST'])
def ask_question():
    """
    提交问题

    Request Body:
    {
        "session_id": "uuid",
        "question": "问题内容"
    }

    Response:
    {
        "status": "success",
        "data": {
            "answer": "AI回答",
            "question_count": 5,
            "hint_available": false,
            "next_hint_at": 10
        }
    }
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        question = data.get('question')

        if not session_id or session_id not in sessions:
            return jsonify({
                'status': 'error',
                'message': '会话不存在'
            }), 404

        if not question:
            return jsonify({
                'status': 'error',
                'message': '问题不能为空'
            }), 400

        session = sessions[session_id]

        # 模拟AI回答（实际应调用LLM）
        answers = [
            "不，我生活在更早的时代。",
            "是的，我是欧洲人。",
            "我在军事领域有着卓越的成就。",
            "我建立了一个强大的帝国。",
            "我的法典影响了后世的法律体系。",
            "我最终被流放到了一个小岛上。",
        ]

        answer = answers[min(session['question_count'], len(answers) - 1)]

        # 记录问答
        session['questions'].append({
            'question': question,
            'answer': answer,
            'timestamp': datetime.now().isoformat()
        })
        session['question_count'] += 1

        # 判断是否可以获取提示
        hint_threshold = 10
        hint_available = session['question_count'] >= hint_threshold and session['hints_used'] == 0
        next_hint_at = hint_threshold if session['question_count'] < hint_threshold else None

        return jsonify({
            'status': 'success',
            'data': {
                'answer': answer,
                'question_count': session['question_count'],
                'hint_available': hint_available,
                'next_hint_at': next_hint_at
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/game/hint', methods=['GET'])
def get_hint():
    """
    获取提示

    Query Params:
        session_id: 会话ID

    Response:
    {
        "status": "success",
        "data": {
            "hint": "提示内容",
            "remaining_hints": 2,
            "question_count": 10
        }
    }
    """
    try:
        session_id = request.args.get('session_id')

        if not session_id or session_id not in sessions:
            return jsonify({
                'status': 'error',
                'message': '会话不存在'
            }), 404

        session = sessions[session_id]

        # 模拟提示
        hints = [
            '我是欧洲历史上的重要军事领袖',
            '我建立了一个横跨欧洲的帝国',
            '我最终被流放到了圣赫勒拿岛'
        ]

        hint_index = session['hints_used']
        if hint_index >= len(hints):
            return jsonify({
                'status': 'error',
                'message': '没有更多提示了'
            }), 400

        hint = hints[hint_index]
        session['hints_used'] += 1

        return jsonify({
            'status': 'success',
            'data': {
                'hint': hint,
                'remaining_hints': len(hints) - session['hints_used'],
                'question_count': session['question_count']
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/game/guess', methods=['POST'])
def submit_guess():
    """
    提交猜测

    Request Body:
    {
        "session_id": "uuid",
        "guess": "拿破仑"
    }

    Response:
    {
        "status": "success",
        "data": {
            "is_correct": true,
            "correct_answer": "拿破仑·波拿巴",
            "character_info": {...},
            "game_summary": {...}
        }
    }
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        guess = data.get('guess')

        if not session_id or session_id not in sessions:
            return jsonify({
                'status': 'error',
                'message': '会话不存在'
            }), 404

        session = sessions[session_id]
        character = session['character']

        # 判断答案是否正确（简单的字符串包含判断）
        is_correct = guess and ('拿破仑' in guess or 'Napoleon' in guess.lower())

        # 计算游戏时长
        start_time = datetime.fromisoformat(session['start_time'])
        duration = int((datetime.now() - start_time).total_seconds())

        return jsonify({
            'status': 'success',
            'data': {
                'is_correct': is_correct,
                'correct_answer': character['name'],
                'character_info': {
                    'name': character['name'],
                    'category': character['category'],
                    'time_period': character['time_period'],
                    'key_features': character['key_features'],
                    'background': '拿破仑·波拿巴（1769-1821）是法国军事家、政治家，法兰西第一帝国的缔造者。他通过一系列战争击败了多个欧洲国家的联军，建立了庞大的帝国。他颁布的《拿破仑法典》对后世法律体系产生了深远影响。',
                    'achievements': [
                        '建立法兰西第一帝国，成为法国皇帝',
                        '颁布《拿破仑法典》，影响世界法律体系',
                        '指挥奥斯特利茨战役等多场经典战役',
                        '推动欧洲现代化进程'
                    ]
                },
                'game_summary': {
                    'total_questions': session['question_count'],
                    'hints_used': session['hints_used'],
                    'duration': duration,
                    'difficulty': session['difficulty']
                },
                'conversation': session['questions']
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# ========================================
# API路由 - 用户相关
# ========================================

@app.route('/api/user/history', methods=['GET'])
def get_history():
    """
    获取游戏历史

    Response:
    {
        "status": "success",
        "data": {
            "game_list": [...],
            "statistics": {...}
        }
    }
    """
    try:
        # 模拟历史记录
        game_list = [
            {
                'character_name': '拿破仑·波拿巴',
                'result': '✅ 猜对',
                'date': '2024-01-20 14:30'
            },
            {
                'character_name': '夏洛克·福尔摩斯',
                'result': '❌ 猜错',
                'date': '2024-01-19 10:15'
            },
        ]

        return jsonify({
            'status': 'success',
            'data': {
                'game_list': game_list,
                'statistics': {
                    'total_games': len(game_list),
                    'success_rate': 0.5
                }
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/user/stats', methods=['GET'])
def get_stats():
    """
    获取用户统计

    Response:
    {
        "status": "success",
        "data": {
            "success_rate": 0.75,
            "favorite_categories": ["历史人物"],
            "average_questions": 12
        }
    }
    """
    try:
        return jsonify({
            'status': 'success',
            'data': {
                'success_rate': 0.75,
                'favorite_categories': ['历史人物', '文学角色'],
                'average_questions': 12
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# ========================================
# 错误处理
# ========================================

@app.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return jsonify({
        'status': 'error',
        'message': '页面不存在'
    }), 404

@app.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    return jsonify({
        'status': 'error',
        'message': '服务器内部错误'
    }), 500

# ========================================
# 应用启动
# ========================================

if __name__ == '__main__':
    print("=" * 60)
    print("🎭 AI猜猜我是谁 - 游戏服务器")
    print("=" * 60)
    print("📍 访问地址: http://localhost:5000")
    print("🎮 开始游戏: http://localhost:5000/")
    print("=" * 60)

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
