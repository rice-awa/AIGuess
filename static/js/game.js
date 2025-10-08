// ========================================
// 全局变量和配置
// ========================================

const API_BASE_URL = '/api';
let currentSessionId = null;
let gameTimer = null;
let gameStartTime = null;
let latestGameOverData = null;
let guessUsed = false;

const GAME_OVER_CONFIG = {
    wrong_answer: {
        icon: '😢',
        title: '很遗憾，回答错误',
        subtitle: '正确答案已经揭晓，回顾线索再战一次吧。',
    },
    surrender: {
        icon: '🏳️',
        title: '你选择了投降',
        subtitle: '本局已提前结束，整理思路再来挑战。',
    },
    question_limit: {
        icon: '⏳',
        title: '达到提问次数上限',
        subtitle: 'AI已经公布答案，看看自己还差哪些线索。',
    },
    default: {
        icon: 'ℹ️',
        title: '本局游戏结束',
        subtitle: '感谢参与本局游戏，期待你的下一次挑战。',
    },
};

const RESULT_STATUS_CONFIG = {
    correct: {
        icon: '🎉',
        title: '恭喜你，猜对了！',
        subtitle: '太厉害了，你真是推理高手！',
    },
    ...GAME_OVER_CONFIG,
};

const GAME_RESULT_STORAGE_KEY = 'ai_guess_who_last_result';

// ========================================
// 工具函数
// ========================================

/**
 * 显示加载动画
 */
function showLoading(text = '加载中...') {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        const loadingText = overlay.querySelector('.loading-text');
        if (loadingText) {
            loadingText.textContent = text;
        }
        overlay.classList.remove('hidden');
    }
}

/**
 * 隐藏加载动画
 */
function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.add('hidden');
    }
}

/**
 * 显示错误提示
 */
function showError(message) {
    alert(`错误: ${message}`);
}

/**
 * 显示成功提示
 */
function showSuccess(message) {
    alert(message);
}

/**
 * 发起API请求
 */
async function apiRequest(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || '请求失败');
        }

        return data;
    } catch (error) {
        console.error('API请求错误:', error);
        throw error;
    }
}

/**
 * 缓存游戏结果
 */
function cacheGameResult(result) {
    if (!result) return;
    const payload = {
        ...result,
        session_id: currentSessionId,
        cached_at: Date.now(),
    };

    try {
        sessionStorage.setItem(GAME_RESULT_STORAGE_KEY, JSON.stringify(payload));
    } catch (error) {
        console.warn('缓存游戏结果失败:', error);
    }
}

/**
 * 读取并清除缓存的游戏结果
 */
function consumeCachedGameResult() {
    try {
        const raw = sessionStorage.getItem(GAME_RESULT_STORAGE_KEY);
        if (!raw) {
            return null;
        }
        const parsed = JSON.parse(raw);
        if (parsed.session_id && parsed.session_id !== currentSessionId) {
            return null;
        }
        sessionStorage.removeItem(GAME_RESULT_STORAGE_KEY);
        return parsed;
    } catch (error) {
        console.warn('读取游戏结果缓存失败:', error);
        return null;
    }
}

/**
 * 格式化时间
 */
function formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * 格式化游戏时长（用于结果页面）
 */
function formatDuration(seconds) {
    const minutes = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${minutes}分${secs}秒`;
}

/**
 * 获取当前时间字符串
 */
function getCurrentTimeString() {
    const now = new Date();
    return now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

// ========================================
// 首页相关函数
// ========================================

/**
 * 初始化首页
 */
function initIndexPage() {
    setupDifficultyButtons();
    setupCategoryButtons();
    setupStartButton();
    loadGameHistory();
}

/**
 * 设置难度按钮
 */
function setupDifficultyButtons() {
    const buttons = document.querySelectorAll('.difficulty-btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', () => {
            buttons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });
}

/**
 * 设置类别按钮
 */
function setupCategoryButtons() {
    const buttons = document.querySelectorAll('.category-btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', () => {
            buttons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });
}

/**
 * 设置开始按钮
 */
function setupStartButton() {
    const startBtn = document.getElementById('startGameBtn');
    if (startBtn) {
        startBtn.addEventListener('click', startNewGame);
    }
}

/**
 * 开始新游戏
 */
async function startNewGame() {
    const difficulty = document.querySelector('.difficulty-btn.active')?.dataset.difficulty || 'medium';
    const category = document.querySelector('.category-btn.active')?.dataset.category || 'random';

    showLoading('正在创建游戏...');

    try {
        const data = await apiRequest('/game/start', {
            method: 'POST',
            body: JSON.stringify({
                difficulty: difficulty === 'random' ? undefined : difficulty,
                category: category === 'random' ? undefined : category,
            }),
        });

        if (data.status === 'success') {
            // 跳转到游戏页面
            window.location.href = `/game?session_id=${data.data.session_id}`;
        } else {
            throw new Error(data.message || '创建游戏失败');
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

/**
 * 加载游戏历史
 */
async function loadGameHistory() {
    const historyList = document.getElementById('historyList');
    if (!historyList) return;

    try {
        const data = await apiRequest('/user/history');

        if (data.status === 'success' && data.data.game_list.length > 0) {
            historyList.innerHTML = data.data.game_list
                .slice(0, 5) // 只显示最近5条
                .map(game => `
                    <div class="history-item">
                        <span>${game.character_name}</span>
                        <span>${game.result}</span>
                        <span>${game.date}</span>
                    </div>
                `)
                .join('');
        }
    } catch (error) {
        console.error('加载历史记录失败:', error);
    }
}

// ========================================
// 游戏页面相关函数
// ========================================

/**
 * 初始化游戏页面
 */
function initGamePage(sessionId) {
    currentSessionId = sessionId;
    document.body.style.overflow = '';
    latestGameOverData = null;
    guessUsed = false;
    const guessBtn = document.getElementById('guessBtn');
    if (guessBtn) {
        guessBtn.disabled = false;
    }

    setupChatInput();
    setupSendButton();
    setupActionButtons();
    setupModalListeners();
    setupGameOverActions();
    startGameTimer();

    // 加载游戏初始提示
    loadInitialHint();
}

/**
 * 加载初始提示
 */
async function loadInitialHint() {
    try {
        // 这里应该从后端获取初始提示
        // 暂时使用占位文本
        const hintElement = document.getElementById('initialHint');
        if (hintElement) {
            hintElement.textContent = '我是一个神秘角色，开始向我提问吧...';
        }
    } catch (error) {
        console.error('加载初始提示失败:', error);
    }
}

/**
 * 设置聊天输入框
 */
function setupChatInput() {
    const input = document.getElementById('questionInput');
    if (input) {
        // 支持Enter发送，Shift+Enter换行
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendQuestion();
            }
        });
    }
}

/**
 * 设置发送按钮
 */
function setupSendButton() {
    const sendBtn = document.getElementById('sendBtn');
    if (sendBtn) {
        sendBtn.addEventListener('click', sendQuestion);
    }
}

/**
 * 发送问题
 */
async function sendQuestion() {
    const input = document.getElementById('questionInput');
    const question = input.value.trim();

    if (!question) {
        showError('请输入问题');
        return;
    }

    // 添加用户消息到聊天区域
    addChatMessage(question, 'user');
    input.value = '';

    // 禁用输入
    input.disabled = true;
    document.getElementById('sendBtn').disabled = true;

    const thinkingMessage = addAiThinkingMessage();
    let gameEnded = false;

    try {
        const data = await apiRequest('/game/question', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                question: question,
            }),
        });

        if (data.status === 'success') {
            const payload = data.data || {};
            const answerText =
                payload.answer ||
                (payload.game_over
                    ? payload.reveal_message || payload.final_message || '本局游戏已结束，正确答案将在下方揭晓。'
                    : payload.fallback_message || 'AI正在组织语言，请继续关注。');

            updateThinkingMessage(thinkingMessage, answerText);

            if (typeof payload.question_count === 'number') {
                updateQuestionCount(payload.question_count);
            }

            if (Object.prototype.hasOwnProperty.call(payload, 'hint_available')) {
                updateHintButton(payload.hint_available, payload.next_hint_at);
            }

            if (payload.game_over) {
                gameEnded = true;
                handleGameOver(payload);
            }
        } else {
            throw new Error(data.message || '发送问题失败');
        }
    } catch (error) {
        if (thinkingMessage && thinkingMessage.parentNode) {
            thinkingMessage.parentNode.removeChild(thinkingMessage);
        }
        showError(error.message);
    } finally {
        // 重新启用输入
        if (!gameEnded) {
            input.disabled = false;
            document.getElementById('sendBtn').disabled = false;
            input.focus();
        }
    }
}

/**
 * 添加聊天消息
 */
function addChatMessage(text, type) {
    const chatContainer = document.getElementById('chatContainer');
    if (!chatContainer) return;
    const messageDiv = document.createElement('div');
    messageDiv.className = `chat-message ${type}`;

    const avatar = type === 'user' ? '👤' : '🤖';
    const time = getCurrentTimeString();

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <div class="message-text">${text}</div>
            <div class="message-time">${time}</div>
        </div>
    `;

    chatContainer.appendChild(messageDiv);

    // 滚动到底部
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

/**
 * 添加AI思考中的占位消息
 */
function addAiThinkingMessage() {
    const chatContainer = document.getElementById('chatContainer');
    if (!chatContainer) return null;

    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-message ai thinking';
    const time = getCurrentTimeString();

    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-text thinking">
                <span class="thinking-label">思考中</span>
                <span class="thinking-dots">...</span>
            </div>
            <div class="message-time">${time}</div>
        </div>
    `;

    chatContainer.appendChild(messageDiv);
    chatContainer.scrollTop = chatContainer.scrollHeight;

    return messageDiv;
}

/**
 * 更新AI占位消息为真实回答
 */
function updateThinkingMessage(messageElement, text) {
    if (!messageElement) return;
    messageElement.classList.remove('thinking');

    const textElement = messageElement.querySelector('.message-text');
    if (textElement) {
        textElement.classList.remove('thinking');
        textElement.innerHTML = text;
    }

    const timeElement = messageElement.querySelector('.message-time');
    if (timeElement) {
        timeElement.textContent = getCurrentTimeString();
    }

    // 确保滚动位置更新
    const chatContainer = document.getElementById('chatContainer');
    if (chatContainer) {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
}

/**
 * 处理游戏结束界面
 */
function handleGameOver(gameData = {}) {
    latestGameOverData = gameData;

    stopGameTimer();
    disableGameInteractions();

    const overlay = document.getElementById('gameOverOverlay');
    if (!overlay) {
        return;
    }

    const reasonKey = normalizeGameOverReason(gameData);
    const config = GAME_OVER_CONFIG[reasonKey] || GAME_OVER_CONFIG.default;
    if (reasonKey === 'wrong_answer') {
        guessUsed = true;
    }

    cacheGameResult({
        ...gameData,
        is_correct: gameData?.is_correct ?? false,
        end_reason: reasonKey,
        game_over: true,
    });

    const iconEl = document.getElementById('gameOverIcon');
    const titleEl = document.getElementById('gameOverTitle');
    const subtitleEl = document.getElementById('gameOverSubtitle');
    const answerNameEl = document.getElementById('gameOverAnswerName');
    const answerMetaEl = document.getElementById('gameOverAnswerMeta');
    const answerBlock = document.getElementById('gameOverAnswerBlock');
    const statsContainer = document.getElementById('gameOverStats');
    const extraEl = document.getElementById('gameOverExtra');

    if (iconEl) {
        iconEl.textContent = gameData.icon_override || config.icon;
    }

    if (titleEl) {
        titleEl.textContent = gameData.title_override || config.title;
    }

    const subtitle = gameData.subtitle_override || gameData.message || config.subtitle;
    if (subtitleEl) {
        subtitleEl.textContent = subtitle;
    }

    const characterInfo = gameData.character_info || {};
    const correctAnswer = characterInfo.name || gameData.correct_answer;

    if (correctAnswer) {
        answerNameEl && (answerNameEl.textContent = correctAnswer);
        const metaParts = [
            characterInfo.category,
            characterInfo.time_period,
            characterInfo.difficulty || characterInfo.difficulty_level || gameData.difficulty,
        ].filter(Boolean);
        if (answerMetaEl) {
            answerMetaEl.textContent = metaParts.length > 0 ? metaParts.join(' · ') : '正确答案已揭晓';
        }
        answerBlock?.classList.remove('hidden');
    } else {
        answerBlock?.classList.add('hidden');
    }

    renderGameOverStats(gameData.game_summary || gameData.summary);

    const extraMessage = gameData.reason_detail || gameData.extra_message;
    if (extraMessage && extraEl) {
        extraEl.textContent = extraMessage;
        extraEl.classList.remove('hidden');
    } else if (extraEl) {
        extraEl.classList.add('hidden');
    }

    overlay.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
}

/**
 * 禁用互动控件
 */
function disableGameInteractions() {
    const idsToDisable = ['questionInput', 'sendBtn', 'hintBtn', 'guessBtn', 'surrenderBtn'];
    idsToDisable.forEach((id) => {
        const element = document.getElementById(id);
        if (!element) return;
        if ('disabled' in element) {
            element.disabled = true;
        }
    });
}

/**
 * 渲染游戏结束统计卡片
 */
function renderGameOverStats(summary) {
    const container = document.getElementById('gameOverStats');
    if (!container) return;

    if (!summary) {
        container.innerHTML = '';
        container.classList.add('hidden');
        return;
    }

    const stats = [];
    const totalQuestions = summary.total_questions ?? summary.question_count;
    const hintsUsed = summary.hints_used ?? summary.hints ?? summary.used_hints;
    const duration = summary.duration ?? summary.elapsed_seconds ?? summary.time_elapsed;
    const difficulty = summary.difficulty ?? summary.difficulty_level;

    if (typeof totalQuestions === 'number') {
        stats.push({ label: '提问次数', value: totalQuestions });
    }

    if (typeof hintsUsed === 'number') {
        stats.push({ label: '使用提示', value: hintsUsed });
    }

    if (typeof duration === 'number') {
        stats.push({ label: '游戏时长', value: formatDuration(Math.max(0, Math.floor(duration))) });
    }

    if (difficulty) {
        const diffKey = typeof difficulty === 'string' ? difficulty.toLowerCase() : difficulty;
        const diffLabelMap = {
            easy: '简单',
            medium: '中等',
            hard: '困难',
        };
        stats.push({ label: '难度', value: diffLabelMap[diffKey] || difficulty });
    }

    if (stats.length === 0) {
        container.innerHTML = '';
        container.classList.add('hidden');
        return;
    }

    container.classList.remove('hidden');
    container.innerHTML = stats
        .map(
            (stat) => `
                <div class="game-over-stat">
                    <span class="game-over-stat-label">${stat.label}</span>
                    <span class="game-over-stat-value">${stat.value}</span>
                </div>
            `
        )
        .join('');
}

/**
 * 标准化游戏结束原因
 */
function normalizeGameOverReason(gameData) {
    const reasonRaw = (gameData?.end_reason || gameData?.reason || gameData?.game_status || '').toString().toLowerCase();
    const reasonMap = {
        surrender: 'surrender',
        giveup: 'surrender',
        give_up: 'surrender',
        concede: 'surrender',
        wrong: 'wrong_answer',
        incorrect: 'wrong_answer',
        failed: 'wrong_answer',
        wrong_answer: 'wrong_answer',
        lose: 'wrong_answer',
        lost: 'wrong_answer',
        max_questions: 'question_limit',
        question_limit: 'question_limit',
        question_limit_reached: 'question_limit',
        max_questions_reached: 'question_limit',
        max_attempts: 'question_limit',
        attempts_exhausted: 'question_limit',
        limit_reached: 'question_limit',
        questions_maxed: 'question_limit',
    };

    return reasonMap[reasonRaw] || (gameData?.is_correct === false ? 'wrong_answer' : 'default');
}

/**
 * 更新问题计数
 */
function updateQuestionCount(count) {
    const countElement = document.getElementById('questionCount');
    if (countElement) {
        countElement.textContent = count;
    }
}

/**
 * 更新提示按钮状态
 */
function updateHintButton(available, nextHintAt) {
    const hintBtn = document.getElementById('hintBtn');
    const hintCount = document.getElementById('nextHintAt');

    if (available) {
        hintBtn.disabled = false;
        hintCount.textContent = '(可用)';
    } else {
        hintBtn.disabled = true;
        const label = nextHintAt !== undefined && nextHintAt !== null ? `${nextHintAt}个问题后` : '暂不可用';
        hintCount.textContent = `(${label})`;
    }
}

/**
 * 设置操作按钮
 */
function setupActionButtons() {
    // 返回按钮
    const backBtn = document.getElementById('backBtn');
    if (backBtn) {
        backBtn.addEventListener('click', () => {
            if (confirm('确定要退出当前游戏吗？进度将不会保存。')) {
                window.location.href = '/';
            }
        });
    }

    // 猜答案按钮
    const guessBtn = document.getElementById('guessBtn');
    if (guessBtn) {
        guessBtn.addEventListener('click', () => {
            if (guessUsed) {
                showError('本局游戏仅有一次猜测机会，请等待下一局再尝试。');
                return;
            }
            showModal('guessModal');
        });
    }

    // 投降按钮
    const surrenderBtn = document.getElementById('surrenderBtn');
    if (surrenderBtn) {
        surrenderBtn.addEventListener('click', () => {
            showModal('surrenderModal');
        });
    }

    // 提示按钮
    const hintBtn = document.getElementById('hintBtn');
    if (hintBtn) {
        hintBtn.addEventListener('click', getHint);
    }
}

/**
 * 获取提示
 */
async function getHint() {
    showLoading('正在获取提示...');

    try {
        const data = await apiRequest(`/game/hint?session_id=${currentSessionId}`);

        hideLoading();

        if (data.status === 'success') {
            // 显示提示消息
            addChatMessage(`💡 提示: ${data.data.hint}`, 'ai');

            // 更新提示按钮状态
            updateHintButton(false, data.data.next_hint_at || '无');
        } else {
            throw new Error(data.message || '获取提示失败');
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

/**
 * 设置模态框监听器
 */
function setupModalListeners() {
    // 猜答案模态框
    setupGuessModal();

    // 投降模态框
    setupSurrenderModal();
}

/**
 * 设置游戏结束界面按钮
 */
function setupGameOverActions() {
    const viewResultBtn = document.getElementById('gameOverViewResultBtn');
    const retryBtn = document.getElementById('gameOverRetryBtn');
    const backBtn = document.getElementById('gameOverBackBtn');

    viewResultBtn?.addEventListener('click', () => {
        document.body.style.overflow = '';
        if (currentSessionId) {
            window.location.href = `/result?session_id=${currentSessionId}`;
        } else {
            window.location.href = '/';
        }
    });

    retryBtn?.addEventListener('click', () => {
        document.body.style.overflow = '';
        window.location.href = '/?play_again=1';
    });

    backBtn?.addEventListener('click', () => {
        document.body.style.overflow = '';
        window.location.href = '/';
    });
}

/**
 * 设置猜答案模态框
 */
function setupGuessModal() {
    const modal = document.getElementById('guessModal');
    const closeBtn = document.getElementById('closeGuessModal');
    const cancelBtn = document.getElementById('cancelGuessBtn');
    const submitBtn = document.getElementById('submitGuessBtn');

    closeBtn?.addEventListener('click', () => hideModal('guessModal'));
    cancelBtn?.addEventListener('click', () => hideModal('guessModal'));
    submitBtn?.addEventListener('click', submitGuess);

    // 支持Enter提交
    const input = document.getElementById('guessInput');
    input?.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            submitGuess();
        }
    });
}

/**
 * 提交猜测
 */
async function submitGuess() {
    const input = document.getElementById('guessInput');
    const guess = input.value.trim();

    if (!guess) {
        showError('请输入你的答案');
        return;
    }

    hideModal('guessModal');
    showLoading('正在验证答案...');
    const guessBtn = document.getElementById('guessBtn');
    if (guessBtn) {
        guessBtn.disabled = true;
    }
    let gameEnded = false;

    try {
        const data = await apiRequest('/game/guess', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                guess: guess,
            }),
        });

        if (data.status === 'success') {
            const payload = data.data || {};

            if (payload.is_correct) {
                stopGameTimer();
                cacheGameResult({
                    ...payload,
                    is_correct: true,
                    end_reason: 'correct',
                    game_over: true,
                });
                window.location.href = `/result?session_id=${currentSessionId}`;
                return;
            }

            if (payload.answer) {
                addChatMessage(payload.answer, 'ai');
            }

            if (payload.game_over) {
                guessUsed = true;
                gameEnded = true;
                handleGameOver({ ...payload, end_reason: payload.end_reason || 'wrong_answer' });
            } else {
                guessUsed = true;
                gameEnded = true;
                handleGameOver({
                    ...payload,
                    game_over: true,
                    end_reason: payload.end_reason || 'wrong_answer',
                    message: payload.message || '答案不正确，本局游戏结束。',
                });
            }
        } else {
            throw new Error(data.message || '提交答案失败');
        }
    } catch (error) {
        showError(error.message);
        if (guessBtn && !guessUsed) {
            guessBtn.disabled = false;
        }
    } finally {
        hideLoading();
        if (gameEnded) {
            document.body.style.overflow = 'hidden';
        } else if (guessBtn && !guessUsed) {
            guessBtn.disabled = false;
        }
    }
}

/**
 * 设置投降模态框
 */
function setupSurrenderModal() {
    const modal = document.getElementById('surrenderModal');
    const closeBtn = document.getElementById('closeSurrenderModal');
    const cancelBtn = document.getElementById('cancelSurrenderBtn');
    const confirmBtn = document.getElementById('confirmSurrenderBtn');

    closeBtn?.addEventListener('click', () => hideModal('surrenderModal'));
    cancelBtn?.addEventListener('click', () => hideModal('surrenderModal'));
    confirmBtn?.addEventListener('click', confirmSurrender);
}

/**
 * 确认投降
 */
async function confirmSurrender() {
    hideModal('surrenderModal');
    showLoading('正在结束游戏...');
    let gameEnded = false;

    try {
        // 调用投降API（使用猜测API，传递特殊标记）
        const data = await apiRequest('/game/guess', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                guess: '__surrender__',
            }),
        });

        const payload = data.data || {};

        if (payload.answer) {
            addChatMessage(payload.answer, 'ai');
        }

        gameEnded = true;
        handleGameOver({ ...payload, game_over: true, end_reason: payload.end_reason || 'surrender' });
    } catch (error) {
        showError(error.message);
    } finally {
        hideLoading();
        if (gameEnded) {
            document.body.style.overflow = 'hidden';
        }
    }
}

/**
 * 显示模态框
 */
function showModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove('hidden');
    }
}

/**
 * 隐藏模态框
 */
function hideModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('hidden');

        // 清空输入框
        const input = modal.querySelector('input, textarea');
        if (input) {
            input.value = '';
        }
    }
}

/**
 * 开始游戏计时器
 */
function startGameTimer() {
    gameStartTime = Date.now();
    let seconds = 0;

    gameTimer = setInterval(() => {
        seconds++;
        const timerElement = document.getElementById('gameTimer');
        if (timerElement) {
            timerElement.textContent = formatTime(seconds);
        }
    }, 1000);
}

/**
 * 停止游戏计时器
 */
function stopGameTimer() {
    if (gameTimer) {
        clearInterval(gameTimer);
        gameTimer = null;
    }
}

// ========================================
// 结果页面相关函数
// ========================================

/**
 * 初始化结果页面
 */
async function initResultPage(sessionId) {
    currentSessionId = sessionId;

    setupResultButtons();
    await loadGameResult();
}

/**
 * 加载游戏结果
 */
async function loadGameResult() {
    showLoading('正在加载结果...');

    try {
        let result = consumeCachedGameResult();

        if (!result) {
            const response = await apiRequest(`/game/result?session_id=${currentSessionId}`);
            if (response.status === 'success') {
                result = response.data;
            } else {
                throw new Error(response.message || '获取结果失败');
            }
        }

        hideLoading();

        if (!result) {
            showError('未找到本局游戏结果');
            window.location.href = '/';
            return;
        }

        updateResultStatus(result);
        updateCharacterInfo(result.character_info);
        updateGameSummary(result.game_summary);
        updateConversationReview(result.conversation);
        updateShareText(result);
    } catch (error) {
        hideLoading();
        showError(error.message || '加载结果失败');
    }
}

/**
 * 更新结果状态
 */
function updateResultStatus(result) {
    const statusDiv = document.getElementById('resultStatus');
    if (!statusDiv) return;

    const reasonKey = result?.is_correct ? 'correct' : normalizeGameOverReason(result);
    const config = RESULT_STATUS_CONFIG[reasonKey] || RESULT_STATUS_CONFIG.default;
    const subtitle = result?.subtitle_override || result?.message || config.subtitle;
    const iconClass = reasonKey === 'correct' ? 'status-icon success' : 'status-icon';

    statusDiv.innerHTML = `
        <div class="${iconClass}">${result?.icon_override || config.icon}</div>
        <h1 class="status-title">${result?.title_override || config.title}</h1>
        <p class="status-subtitle">${subtitle}</p>
    `;
}

/**
 * 更新角色信息
 */
function updateCharacterInfo(info = {}) {
    const nameElement = document.getElementById('characterName');
    if (nameElement) {
        nameElement.textContent = info.name || '神秘角色';
    }

    const categoryElement = document.getElementById('characterCategory');
    if (categoryElement) {
        categoryElement.textContent = info.category || '未知类别';
    }

    const periodElement = document.getElementById('characterPeriod');
    if (periodElement) {
        periodElement.textContent = info.time_period || '时代未提供';
    }

    const featuresElement = document.getElementById('keyFeatures');
    if (featuresElement) {
        const features = Array.isArray(info.key_features) ? info.key_features : [];
        featuresElement.innerHTML = features.length
            ? features.map(feature => `<span class="feature-tag">${feature}</span>`).join('')
            : '<span class="feature-tag">暂无特征信息</span>';
    }

    const backgroundElement = document.getElementById('backgroundInfo');
    if (backgroundElement) {
        backgroundElement.innerHTML = info.background
            ? `<p>${info.background}</p>`
            : '<p>暂未提供详细背景介绍。</p>';
    }

    const achievementsElement = document.getElementById('achievements');
    if (achievementsElement) {
        const achievements = Array.isArray(info.achievements) ? info.achievements : [];
        achievementsElement.innerHTML = achievements.length
            ? `
                <ul class="achievement-list">
                    ${achievements.map(achievement => `<li>${achievement}</li>`).join('')}
                </ul>
              `
            : '<p>暂无成就信息。</p>';
    }
}

/**
 * 更新游戏统计
 */
function updateGameSummary(summary = {}) {
    const totalQuestionsElement = document.getElementById('totalQuestions');
    if (totalQuestionsElement) {
        const total = summary.total_questions ?? summary.question_count;
        totalQuestionsElement.textContent = typeof total === 'number' ? total : '-';
    }

    const hintsUsedElement = document.getElementById('hintsUsed');
    if (hintsUsedElement) {
        const hints = summary.hints_used ?? summary.used_hints ?? summary.hints;
        hintsUsedElement.textContent = typeof hints === 'number' ? hints : '-';
    }

    const durationElement = document.getElementById('gameDuration');
    if (durationElement) {
        const duration = summary.duration ?? summary.elapsed_seconds ?? summary.time_elapsed;
        durationElement.textContent =
            typeof duration === 'number' ? formatDuration(Math.max(0, Math.floor(duration))) : '--:--';
    }

    const difficultyElement = document.getElementById('gameDifficulty');
    if (difficultyElement) {
        const difficultyMap = {
            easy: '简单',
            medium: '中等',
            hard: '困难',
        };
        const difficulty = summary.difficulty ?? summary.difficulty_level;
        difficultyElement.textContent = difficultyMap[difficulty] || difficulty || '未知';
    }
}

/**
 * 更新对话回顾
 */
function updateConversationReview(conversation) {
    const reviewContainer = document.getElementById('conversationReview');
    if (!reviewContainer) return;

    const history = Array.isArray(conversation) ? conversation : [];
    if (history.length === 0) {
        reviewContainer.innerHTML = '<p>本局对话记录暂无可展示内容。</p>';
        return;
    }

    reviewContainer.innerHTML = history
        .map((item, index) => `
            <div class="review-item">
                <div class="review-question">
                    <strong>Q${index + 1}:</strong> ${item.question}
                </div>
                <div class="review-answer">
                    <strong>A:</strong> ${item.answer}
                </div>
            </div>
        `)
        .join('');
}

/**
 * 更新分享文案
 */
function updateShareText(result) {
    const shareTextElement = document.getElementById('shareText');
    if (!shareTextElement) return;

    const summary = result?.game_summary || {};
    const totalQuestions = summary.total_questions ?? summary.question_count;
    const difficultyMap = { easy: '简单', medium: '中等', hard: '困难' };
    const difficulty = summary.difficulty ?? summary.difficulty_level;
    const difficultyLabel = difficultyMap[difficulty] || difficulty || '未知难度';
    const name = result?.character_info?.name || '神秘角色';

    if (result?.is_correct) {
        const questionLabel = typeof totalQuestions === 'number' ? `${totalQuestions}个问题` : '多轮提问';
        shareTextElement.textContent = `我在“AI猜猜我是谁”游戏中，用${questionLabel}成功猜出了“${name}”（${difficultyLabel}）！来和我一起挑战吧~`;
    } else {
        shareTextElement.textContent = `我刚刚在“AI猜猜我是谁”游戏中对战AI，最终揭晓的角色是“${name}”（${difficultyLabel}）。下次一定要猜对！`;
    }
}

/**
 * 设置结果页按钮
 */
function setupResultButtons() {
    // 再玩一局
    const playAgainBtn = document.getElementById('playAgainBtn');
    if (playAgainBtn) {
        playAgainBtn.addEventListener('click', () => {
            window.location.href = '/';
        });
    }

    // 返回首页
    const backHomeBtn = document.getElementById('backHomeBtn');
    if (backHomeBtn) {
        backHomeBtn.addEventListener('click', () => {
            window.location.href = '/';
        });
    }

    // 分享按钮
    const shareBtn = document.getElementById('shareBtn');
    if (shareBtn) {
        shareBtn.addEventListener('click', () => {
            showModal('shareModal');
        });
    }

    // 关闭分享模态框
    const closeShareModal = document.getElementById('closeShareModal');
    if (closeShareModal) {
        closeShareModal.addEventListener('click', () => {
            hideModal('shareModal');
        });
    }

    // 复制分享文本
    const copyShareText = document.getElementById('copyShareText');
    if (copyShareText) {
        copyShareText.addEventListener('click', copyShareTextToClipboard);
    }
}

/**
 * 复制分享文本到剪贴板
 */
function copyShareTextToClipboard() {
    const shareText = document.getElementById('shareText');
    if (!shareText) return;

    const text = shareText.textContent;

    // 使用现代剪贴板API
    if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(() => {
            showSuccess('已复制到剪贴板！');
        }).catch(err => {
            console.error('复制失败:', err);
            showError('复制失败，请手动复制');
        });
    } else {
        // 降级方案
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        try {
            document.execCommand('copy');
            showSuccess('已复制到剪贴板！');
        } catch (err) {
            showError('复制失败，请手动复制');
        }
        document.body.removeChild(textArea);
    }
}

// ========================================
// 页面卸载时清理
// ========================================

window.addEventListener('beforeunload', () => {
    stopGameTimer();
});
