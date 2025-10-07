# AI版猜猜我是谁游戏 - 产品需求文档

## 1. 产品概述

### 1.1 产品定位
基于大语言模型的智能角色扮演猜谜游戏，AI扮演特定角色，玩家通过提问逐步缩小范围，最终猜出正确答案。

### 1.2 核心价值
- **教育娱乐**: 寓教于乐，增长知识面
- **互动体验**: 真实的对话交互，提升游戏沉浸感
- **智能挑战**: AI智能控制信息披露，保持游戏难度平衡

### 1.3 目标用户
- 学生群体：历史、文学、科学知识学习
- 休闲玩家：娱乐放松，锻炼逻辑思维
- 教育工作者：作为教学辅助工具

## 2. 功能需求

### 2.1 核心功能

#### 2.1.1 角色系统
- **历史人物**: 拿破仑、爱因斯坦、诸葛亮等
- **文学角色**: 哈姆雷特、孙悟空、夏洛克·福尔摩斯等
- **影视角色**: 钢铁侠、哈利·波特、蜘蛛侠等
- **虚构职业**: 宇航员、深海探险家、时间旅行者等

#### 2.1.2 游戏流程
1. **角色选择**: 系统随机分配或玩家选择难度等级
2. **问答环节**: 玩家提问，AI根据角色身份回答
3. **提示机制**: 达到一定问题数量后给予提示
4. **次数判断**: 判断是否达到最大回答次数
4. **答案判定**: 玩家猜测，系统判断正误
5. **结果展示**: 显示答案解析和知识扩展

#### 2.1.3 智能问答系统
- **角色一致性**: AI严格按照角色设定回答
- **信息控制**: 智能控制信息披露程度，避免过早暴露答案
- **引导机制**: 当玩家问题方向错误时，给予适当引导
- **知识扩展**: 回答中融入相关历史、文化知识

### 2.2 辅助功能

#### 2.2.1 难度系统
- **简单**: 15个问题内给出明显提示，超出次数判为失败
- **中等**: 10个问题内，提示相对隐晦，超出次数判为失败
- **困难**: 5个问题内，最小化直接提示，超出次数判为失败

#### 2.2.2 提示系统
- **时代背景**: "我生活在18世纪"
- **领域分类**: "我是一位科学家"
- **关键特征**: "我发现了重要的物理定律"

#### 2.2.3 游戏记录
- **历史记录**: 保存玩家游戏历史
- **统计数据**: 成功率、平均问题数、常玩角色类型
- **知识库**: 记录玩家已了解的角色和知识点

## 3. 技术架构

### 3.1 整体架构
继承现有AI批改作文系统的技术栈：
- **后端框架**: Flask
- **AI框架**: LangChain
- **大语言模型**: DeepSeek/OpenAI GPT
- **数据处理**: JSON格式交互

### 3.2 核心模块

#### 3.2.1 角色管理模块 (role_manager.py)
```python
class CharacterRole:
    - character_info: 角色基本信息
    - personality_traits: 性格特征
    - knowledge_scope: 知识范围
    - response_style: 回答风格

class RoleManager:
    - load_character(): 加载角色配置
    - validate_response(): 验证回答一致性
```

#### 3.2.2 游戏逻辑模块 (game_logic.py)
```python
class GameSession:
    - session_id: 会话标识
    - current_character: 当前角色
    - question_count: 问题计数
    - hint_given: 已给提示
    - game_status: 游戏状态

class GameLogic:
    - start_game(): 开始游戏
    - process_question(): 处理玩家提问
    - check_answer(): 检查猜测答案
    - provide_hint(): 提供提示
```

#### 3.2.3 智能回答模块 (smart_response.py)
```python
class ResponseGenerator:
    - generate_character_response(): 生成角色回答
    - control_information_disclosure(): 控制信息披露
    - detect_answer_proximity(): 检测答案接近程度
```

### 3.3 数据结构

#### 3.3.1 角色配置文件
```json
{
  "character_id": "napoleon",
  "name": "拿破仑·波拿巴",
  "category": "历史人物",
  "time_period": "1769-1821",
  "key_features": ["法国皇帝", "军事天才", "拿破仑法典"],
  "personality": ["自信", "野心勃勃", "战略思维"],
  "knowledge_areas": ["军事", "政治", "法律"],
  "difficulty_level": "medium",
  "hints": [
    {"trigger_question_count": 10, "hint": "我是欧洲历史上的重要军事领袖"},
    {"trigger_question_count": 15, "hint": "我建立了一个横跨欧洲的帝国"},
    {"trigger_question_count": 20, "hint": "我最终被流放到了一个小岛上"}
  ]
}
```

#### 3.3.2 游戏会话数据
```json
{
  "session_id": "uuid",
  "player_id": "user123",
  "character": "napoleon",
  "start_time": "2024-01-01T10:00:00Z",
  "questions": [
    {"question": "你是现代人吗？", "answer": "不，我生活在更早的时代", "timestamp": "..."}
  ],
  "hints_used": ["我是欧洲历史上的重要军事领袖"],
  "question_count": 12,
  "status": "playing",
  "final_guess": null,
  "is_correct": null
}
```

## 4. Prompt设计

### 4.1 角色扮演Prompt模板
```
你正在参与"猜猜我是谁"游戏，需要扮演角色：{character_name}

角色信息：
- 基本信息：{character_info}
- 性格特征：{personality_traits}
- 生活时代：{time_period}
- 主要成就：{achievements}

游戏规则：
1. 严格按照角色身份回答问题，不能泄露姓名
2. 回答要符合角色的知识背景和时代特征
3. 控制信息披露程度，避免过早暴露身份
4. 当前问题数：{question_count}，如果超过{hint_threshold}个问题，可以给出适当提示

玩家问题：{player_question}

请以第一人称回答，保持神秘感的同时提供有用信息。回答长度控制在50字以内。
```

### 4.2 信息披露控制Prompt
```
分析以下问答记录，判断是否需要控制信息披露：

角色：{character_name}
问题历史：{question_history}
当前问题：{current_question}
问题数量：{question_count}

评估标准：
1. 当前回答是否会直接暴露身份？
2. 累计信息是否已经足够猜出答案？
3. 是否需要增加误导性但真实的信息？
4. 是否到了给予提示的时机？

输出格式：
{
  "disclosure_level": "low/medium/high",
  "suggested_response": "建议回答内容",
  "need_hint": true/false,
  "risk_assessment": "身份暴露风险评估"
}
```

## 5. 用户界面设计

### 5.1 游戏主界面
- **角色头像区域**: 显示神秘剪影或代表性图标
- **对话区域**: 问答记录，支持滚动查看历史
- **输入框**: 玩家输入问题
- **游戏信息栏**: 问题计数、剩余提示次数、游戏时间
- **功能按钮**: 获取提示、投降、重新开始

### 5.2 结果页面
- **答案揭晓**: 显示正确答案和角色详细信息
- **游戏统计**: 用时、问题数、提示使用情况
- **知识扩展**: 相关历史背景、趣闻轶事
- **分享功能**: 分享游戏结果到社交媒体

## 6. API接口设计

### 6.1 游戏管理接口
```
POST /api/game/start
- 功能：开始新游戏
- 参数：difficulty_level, category (可选)
- 返回：session_id, character_hint

POST /api/game/question
- 功能：提交问题
- 参数：session_id, question
- 返回：answer, question_count, hint_available

POST /api/game/guess
- 功能：提交猜测
- 参数：session_id, guess
- 返回：is_correct, answer_info, game_summary

GET /api/game/hint
- 功能：获取提示
- 参数：session_id
- 返回：hint_text, remaining_hints
```

### 6.2 用户数据接口
```
GET /api/user/history
- 功能：获取游戏历史
- 返回：game_list, statistics

GET /api/user/stats
- 功能：获取用户统计
- 返回：success_rate, favorite_categories, average_questions
```

## 7. 性能与扩展

### 7.1 性能要求
- **响应时间**: AI回答生成 < 3秒
- **并发支持**: 支持100+同时在线用户
- **数据存储**: 支持10万+游戏记录存储

### 7.2 扩展规划
- **多语言支持**: 中英文双语角色和问答
- **语音交互**: 集成语音识别和合成
- **团队模式**: 支持多人协作猜谜
- **自定义角色**: 用户创建个性化角色
- **AI出题**: AI根据用户兴趣推荐角色

## 8. 项目里程碑

### Phase 1: 核心功能 (4周)
- 基础游戏流程实现
- 50个预设角色
- 基本问答功能
- 简单Web界面

### Phase 2: 智能优化 (3周)
- 智能信息披露控制
- 提示系统完善
- 游戏难度调节
- 用户统计功能

### Phase 3: 体验提升 (2周)
- 界面美化
- 知识扩展内容
- 游戏记录系统
- 分享功能

### Phase 4: 高级功能 (3周)
- 多角色类别扩展
- 自适应难度算法
- 用户个性化推荐
- 性能优化

## 9. 风险评估

### 9.1 技术风险
- **AI回答一致性**: 可能出现角色设定冲突
- **信息披露控制**: 过早或过晚暴露身份
- **响应时间**: LLM调用可能存在延迟

### 9.2 产品风险
- **内容质量**: 角色信息准确性需要验证
- **用户留存**: 需要足够的角色多样性
- **教育价值**: 确保知识传递的准确性

### 9.3 解决方案
- 建立角色信息审核机制
- 实现多轮测试验证
- 设置AI回答安全过滤
- 建立用户反馈收集系统

## 10. 成功指标

### 10.1 用户参与度
- 日活跃用户数 > 1000
- 平均游戏时长 > 10分钟
- 用户回访率 > 60%

### 10.2 游戏质量
- 游戏完成率 > 80%
- 用户满意度 > 4.5/5
- AI回答准确率 > 95%

### 10.3 教育效果
- 知识点掌握测试通过率 > 70%
- 用户自主学习时间增长 > 30%
- 推荐给朋友比例 > 50%