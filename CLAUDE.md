# AI猜猜我是谁 - 项目开发指南

## 项目概述

基于大语言模型的智能角色扮演猜谜游戏，AI扮演特定角色（历史人物、文学角色、影视角色等），玩家通过提问逐步缩小范围，最终猜出正确答案。

## 技术架构

### 核心技术栈
- **后端框架**: Flask
- **AI框架**: LangChain
- **大语言模型**: DeepSeek/OpenAI GPT（可配置）
- **数据格式**: JSON
- **日志系统**: Python logging

### 项目结构规划

```
AI猜猜我是谁/
├── app.py                      # Flask应用主入口
├── config.json                 # 配置文件（不提交到git）
├── config.example.json         # 配置文件示例
├── .env                        # 环境变量（不提交到git）
├── logger.py                   # 日志模块（复用现有）
├── requirements.txt            # 依赖包列表
│
├── core/                       # 核心模块
│   ├── __init__.py
│   ├── model_config.py         # 模型配置类（从main_old.py提取）
│   ├── role_manager.py         # 角色管理模块
│   ├── game_logic.py           # 游戏逻辑模块
│   └── response_generator.py  # 智能回答生成模块
│
├── data/                       # 数据文件
│   ├── characters/             # 角色配置文件
│   │   ├── historical/         # 历史人物
│   │   ├── literary/           # 文学角色
│   │   ├── film/               # 影视角色
│   │   └── fictional/          # 虚构职业
│   └── prompts/                # Prompt模板
│       ├── character_prompts.py    # 角色扮演prompt
│       └── game_prompts.py         # 游戏相关prompt
│
├── models/                     # 数据模型
│   ├── __init__.py
│   ├── character.py            # 角色数据模型
│   ├── game_session.py         # 游戏会话模型
│   └── game_history.py         # 游戏历史模型
│
├── api/                        # API路由
│   ├── __init__.py
│   ├── game_routes.py          # 游戏相关API
│   └── user_routes.py          # 用户相关API
│
├── templates/                  # HTML模板
│   ├── index.html              # 游戏主界面
│   ├── game.html               # 游戏进行界面
│   └── result.html             # 结果展示界面
│
├── static/                     # 静态资源
│   ├── css/
│   ├── js/
│   └── images/
│
├── logs/                       # 日志文件（不提交到git）
├── sessions/                   # 游戏会话存储（不提交到git）
└── tests/                      # 测试文件
    ├── test_role_manager.py
    ├── test_game_logic.py
    └── test_response_generator.py
```

## 开发阶段规划

### Phase 1: 核心功能开发（Week 1-4）

#### 任务1: 项目基础搭建
- [ ] 创建项目目录结构
- [ ] 配置开发环境和依赖
- [ ] 复用现有模型配置类（ModelConfig）
- [ ] 实现基础日志系统

#### 任务2: 角色管理系统
- [ ] 设计角色数据模型 (Character, CharacterRole)
- [ ] 实现角色配置加载功能
- [ ] 创建至少10个预设角色（不同类别各2个）
- [ ] 实现角色随机选择和难度筛选

#### 任务3: 游戏逻辑核心
- [ ] 实现游戏会话管理 (GameSession)
- [ ] 实现问答流程控制
- [ ] 实现问题计数和提示触发机制
- [ ] 实现答案判定逻辑

#### 任务4: AI回答生成
- [ ] 设计角色扮演Prompt模板
- [ ] 实现智能回答生成器 (ResponseGenerator)
- [ ] 实现信息披露控制逻辑
- [ ] 测试AI回答一致性

#### 任务5: Web界面基础
- [ ] 实现Flask路由框架
- [ ] 创建游戏开始API (/api/game/start)
- [ ] 创建问答API (/api/game/question)
- [ ] 创建答案提交API (/api/game/guess)
- [ ] 创建简单前端界面

### Phase 2: 功能优化（Week 5-7）

#### 任务6: 智能提示系统
- [ ] 实现分级提示机制
- [ ] 实现提示触发条件判断
- [ ] 创建提示获取API (/api/game/hint)

#### 任务7: 难度系统
- [ ] 实现难度等级定义（简单/中等/困难）
- [ ] 根据难度调整信息披露策略
- [ ] 根据难度调整提示频率

#### 任务8: 游戏记录系统
- [ ] 实现游戏历史保存
- [ ] 实现用户统计功能
- [ ] 创建历史查询API (/api/user/history)
- [ ] 创建统计查询API (/api/user/stats)

#### 任务9: 角色库扩展
- [ ] 补充角色至50个
- [ ] 完善角色配置信息
- [ ] 添加知识扩展内容

### Phase 3: 体验优化（Week 8-9）

#### 任务10: 前端界面优化
- [ ] 优化游戏主界面UI
- [ ] 实现对话历史滚动展示
- [ ] 添加游戏进度可视化
- [ ] 实现结果页面知识扩展展示

#### 任务11: 交互体验提升
- [ ] 添加打字机效果
- [ ] 添加加载动画
- [ ] 优化移动端适配
- [ ] 添加音效（可选）

### Phase 4: 高级功能（Week 10-12）

#### 任务12: 智能优化
- [ ] 实现自适应难度算法
- [ ] 优化信息披露控制
- [ ] 添加答案接近度检测
- [ ] 实现智能引导机制

#### 任务13: 性能优化
- [ ] 实现会话缓存机制
- [ ] 优化LLM调用性能
- [ ] 添加请求限流
- [ ] 实现并发控制

## 开发规范

### 代码风格
- 遵循PEP 8编码规范
- 使用类型注解（Type Hints）
- 函数和类必须有完整的文档字符串
- 复杂逻辑需要添加注释说明

### 命名规范
- 类名：大驼峰命名法 (PascalCase)，如 `GameSession`
- 函数名：小写下划线命名法 (snake_case)，如 `start_game()`
- 变量名：小写下划线命名法，如 `question_count`
- 常量名：大写下划线命名法，如 `MAX_QUESTIONS`

### 错误处理
- 所有API接口必须有try-except异常捕获
- 记录详细错误日志，包含堆栈信息
- 返回友好的错误提示给前端
- 区分客户端错误(4xx)和服务器错误(5xx)

### 日志记录
- 复用现有logger.py模块
- 关键操作必须记录日志（开始游戏、提交答案等）
- LLM调用必须记录请求和响应
- 错误信息必须记录完整堆栈

### 配置管理
- 敏感信息（API Key）存放在.env文件
- 模型配置、服务器配置存放在config.json
- 提供config.example.json作为配置模板
- 环境变量优先级高于配置文件

### 数据持久化
- 游戏会话数据保存为JSON文件
- 文件名格式：`session_{session_id}.json`
- 游戏结束后移动到历史记录目录
- 定期清理过期会话文件（超过7天）

## 核心模块设计细节

### 1. 角色管理模块 (role_manager.py)

```python
class CharacterRole:
    """角色数据类"""
    character_id: str           # 角色ID
    name: str                   # 角色名称
    category: str               # 类别（历史人物/文学角色等）
    time_period: str            # 时代背景
    key_features: List[str]     # 关键特征
    personality: List[str]      # 性格特征
    knowledge_areas: List[str]  # 知识领域
    difficulty_level: str       # 难度等级
    hints: List[Dict]           # 提示列表
    background_info: str        # 背景信息（知识扩展）

class RoleManager:
    """角色管理器"""
    def load_character(character_id: str) -> CharacterRole
    def get_random_character(difficulty: str, category: str) -> CharacterRole
    def validate_character_data(data: Dict) -> bool
```

### 2. 游戏逻辑模块 (game_logic.py)

```python
class GameSession:
    """游戏会话类"""
    session_id: str             # 会话ID
    player_id: str              # 玩家ID（可选）
    character: CharacterRole    # 当前角色
    start_time: datetime        # 开始时间
    questions: List[Dict]       # 问答历史
    hints_used: List[str]       # 已使用的提示
    question_count: int         # 问题计数
    status: str                 # 游戏状态（playing/won/lost/abandoned）
    final_guess: Optional[str]  # 最终猜测
    is_correct: Optional[bool]  # 是否正确

class GameLogic:
    """游戏逻辑处理器"""
    def start_game(difficulty: str, category: str) -> GameSession
    def process_question(session_id: str, question: str) -> Dict
    def check_answer(session_id: str, guess: str) -> Dict
    def provide_hint(session_id: str) -> str
    def save_session(session: GameSession) -> bool
    def load_session(session_id: str) -> GameSession
```

### 3. 智能回答模块 (response_generator.py)

```python
class ResponseGenerator:
    """AI回答生成器"""
    def __init__(self, model: BaseChatModel)

    def generate_character_response(
        character: CharacterRole,
        question: str,
        question_history: List[Dict],
        question_count: int
    ) -> str

    def control_information_disclosure(
        character: CharacterRole,
        proposed_answer: str,
        question_count: int
    ) -> str

    def detect_answer_proximity(
        guess: str,
        correct_answer: str
    ) -> float  # 返回相似度分数
```

## Prompt设计模板

### 角色扮演Prompt
```python
CHARACTER_ROLE_PROMPT = """
你正在参与"猜猜我是谁"游戏，需要扮演角色：{character_name}

【角色信息】
- 基本信息：{character_info}
- 性格特征：{personality_traits}
- 生活时代：{time_period}
- 主要成就：{achievements}
- 知识领域：{knowledge_areas}

【游戏规则】
1. 严格按照角色身份回答问题，绝对不能直接泄露姓名或过于明显的身份特征
2. 回答要符合角色的知识背景和时代特征，保持角色一致性
3. 控制信息披露程度，避免过早暴露身份
4. 当前问题数：{question_count}/{hint_threshold}
5. 如果问题数超过{hint_threshold}，可以给出相对明确的提示

【问答历史】
{question_history}

【当前问题】
{player_question}

【回答要求】
- 使用第一人称回答
- 保持神秘感的同时提供有用信息
- 回答长度控制在50-80字
- 语气符合角色性格特征
- 可以适当设置悬念或误导（但必须基于真实信息）
"""

DISCLOSURE_CONTROL_PROMPT = """
分析以下问答场景，判断回答是否会过早暴露角色身份：

【角色】{character_name}
【问题历史】{question_history}
【当前问题】{current_question}
【建议回答】{proposed_answer}
【问题数量】{question_count}

【评估标准】
1. 当前回答是否会直接暴露身份？
2. 累计信息是否已经足够让玩家猜出答案？
3. 是否需要增加真实但不明显的信息？
4. 是否到了给予明确提示的时机？

请输出JSON格式：
{
  "disclosure_level": "low/medium/high",
  "risk_assessment": "风险评估说明",
  "suggested_modifications": "修改建议",
  "final_answer": "最终建议的回答"
}
"""
```

## API接口规范

### 1. 开始游戏
```
POST /api/game/start
Content-Type: application/json

Request:
{
  "difficulty": "easy|medium|hard",  // 可选，默认medium
  "category": "historical|literary|film|fictional"  // 可选，默认随机
}

Response:
{
  "status": "success",
  "data": {
    "session_id": "uuid",
    "initial_hint": "我是一个真实存在过的人",
    "difficulty": "medium",
    "category": "historical"
  }
}
```

### 2. 提交问题
```
POST /api/game/question
Content-Type: application/json

Request:
{
  "session_id": "uuid",
  "question": "你是现代人吗？"
}

Response:
{
  "status": "success",
  "data": {
    "answer": "不，我生活在更早的时代...",
    "question_count": 5,
    "hint_available": false,
    "next_hint_at": 10
  }
}
```

### 3. 提交答案
```
POST /api/game/guess
Content-Type: application/json

Request:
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
    "character_info": {
      "name": "拿破仑·波拿巴",
      "time_period": "1769-1821",
      "achievements": ["法国皇帝", "军事天才", "拿破仑法典"],
      "background": "详细的背景知识..."
    },
    "game_summary": {
      "total_questions": 12,
      "hints_used": 1,
      "duration": "8分32秒",
      "difficulty": "medium"
    }
  }
}
```

### 4. 获取提示
```
GET /api/game/hint?session_id=uuid

Response:
{
  "status": "success",
  "data": {
    "hint": "我是欧洲历史上的重要军事领袖",
    "remaining_hints": 2,
    "question_count": 10
  }
}
```

## 测试策略

### 单元测试
- 角色加载和验证
- 游戏会话创建和管理
- 答案判定逻辑
- 提示触发机制

### 集成测试
- 完整游戏流程测试
- API接口测试
- LLM调用测试

### 性能测试
- 并发会话处理能力
- API响应时间
- LLM调用延迟

## 部署说明

### 环境要求
- Python 3.8+
- 足够的API配额（DeepSeek/OpenAI）

### 启动步骤
1. 安装依赖：`pip install -r requirements.txt`
2. 配置环境变量：复制`.env.example`为`.env`，填写API Key
3. 配置应用：复制`config.example.json`为`config.json`，调整配置
4. 启动应用：`python app.py`

### 生产环境建议
- 使用Gunicorn或uWSGI作为WSGI服务器
- 使用Nginx作为反向代理
- 配置SSL证书
- 启用请求限流
- 配置日志轮转

## 注意事项

### 安全性
- 不要在代码中硬编码API密钥
- 验证所有用户输入，防止注入攻击
- 限制会话文件大小，防止存储溢出
- 实现请求频率限制

### 性能优化
- 缓存常用角色数据
- 使用连接池管理LLM调用
- 定期清理过期会话
- 考虑使用Redis存储会话（Phase 4）

### 用户体验
- 提供清晰的错误提示
- 保证AI回答时间<3秒
- 移动端适配
- 支持游戏暂停和恢复

### AI质量控制
- 定期审核角色配置准确性
- 测试AI回答一致性
- 收集用户反馈优化Prompt
- 监控AI回答质量

## 文档要求

### 代码文档
- 所有公共函数必须有docstring
- 复杂逻辑添加行内注释
- 类和模块添加说明文档

### 项目文档
- 保持README.md更新
- 记录重要决策和变更
- 维护API文档

### 任务总结
- 完成重要功能后创建总结文档
- 文档存放在`claude_md/`目录
- 根据任务类型使用对应后缀：
  - 普通任务：`*_SUMMARY.md`
  - 修复任务：`*_FIX.md`
  - 优化任务：`*_OPTIMIZATION.md`
  - 分析报告：`*_REPORT.md`

## 扩展功能规划（未来）

### 多语言支持
- 中英文双语角色
- 多语言界面

### 语音交互
- 语音输入问题
- 语音播报答案

### 团队模式
- 多人协作猜谜
- 竞速模式

### 自定义角色
- 用户上传角色
- AI自动生成角色配置

### 社交功能
- 分享游戏结果
- 好友对战
- 排行榜系统
