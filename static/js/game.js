// ========================================
// 全局变量和配置
// ========================================

const API_BASE_URL = '/api';
let currentSessionId = null;
let gameTimer = null;
let gameStartTime = null;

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

    setupChatInput();
    setupSendButton();
    setupActionButtons();
    setupModalListeners();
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

    showLoading('AI正在思考回答...');

    try {
        const data = await apiRequest('/game/question', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                question: question,
            }),
        });

        hideLoading();

        if (data.status === 'success') {
            // 添加AI回答到聊天区域
            addChatMessage(data.data.answer, 'ai');

            // 更新问题计数
            updateQuestionCount(data.data.question_count);

            // 更新提示按钮状态
            updateHintButton(data.data.hint_available, data.data.next_hint_at);
        } else {
            throw new Error(data.message || '发送问题失败');
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
    } finally {
        // 重新启用输入
        input.disabled = false;
        document.getElementById('sendBtn').disabled = false;
        input.focus();
    }
}

/**
 * 添加聊天消息
 */
function addChatMessage(text, type) {
    const chatContainer = document.getElementById('chatContainer');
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
        hintCount.textContent = `(${nextHintAt}个问题后)`;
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

    try {
        const data = await apiRequest('/game/guess', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                guess: guess,
            }),
        });

        hideLoading();

        if (data.status === 'success') {
            // 停止计时器
            stopGameTimer();

            // 跳转到结果页面
            window.location.href = `/result?session_id=${currentSessionId}`;
        } else {
            throw new Error(data.message || '提交答案失败');
        }
    } catch (error) {
        hideLoading();
        showError(error.message);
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

    try {
        // 调用投降API（使用猜测API，传递特殊标记）
        const data = await apiRequest('/game/guess', {
            method: 'POST',
            body: JSON.stringify({
                session_id: currentSessionId,
                guess: '__surrender__',
            }),
        });

        hideLoading();

        // 停止计时器
        stopGameTimer();

        // 跳转到结果页面
        window.location.href = `/result?session_id=${currentSessionId}`;
    } catch (error) {
        hideLoading();
        showError(error.message);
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
        // 这里应该从后端获取游戏结果
        // 暂时使用占位数据
        const data = {
            status: 'success',
            data: {
                is_correct: true,
                character_info: {
                    name: '拿破仑·波拿巴',
                    category: '历史人物',
                    time_period: '1769-1821',
                    key_features: ['法国皇帝', '军事天才', '拿破仑法典'],
                    background: '拿破仑·波拿巴（1769-1821）是法国军事家、政治家...',
                    achievements: [
                        '建立法兰西第一帝国，成为法国皇帝',
                        '颁布《拿破仑法典》，影响世界法律体系',
                        '指挥奥斯特利茨战役等多场经典战役',
                        '推动欧洲现代化进程',
                    ],
                },
                game_summary: {
                    total_questions: 12,
                    hints_used: 1,
                    duration: 512,
                    difficulty: 'medium',
                },
                conversation: [
                    // 对话历史
                ],
            },
        };

        hideLoading();

        // 更新页面内容
        updateResultStatus(data.data.is_correct);
        updateCharacterInfo(data.data.character_info);
        updateGameSummary(data.data.game_summary);
        updateConversationReview(data.data.conversation);

    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

/**
 * 更新结果状态
 */
function updateResultStatus(isCorrect) {
    const statusDiv = document.getElementById('resultStatus');
    if (!statusDiv) return;

    if (isCorrect) {
        statusDiv.innerHTML = `
            <div class="status-icon success">🎉</div>
            <h1 class="status-title">恭喜你，猜对了！</h1>
            <p class="status-subtitle">太厉害了，你真是推理高手！</p>
        `;
    } else {
        statusDiv.innerHTML = `
            <div class="status-icon">😢</div>
            <h1 class="status-title">很遗憾，答案不对</h1>
            <p class="status-subtitle">没关系，再接再厉！</p>
        `;
    }
}

/**
 * 更新角色信息
 */
function updateCharacterInfo(info) {
    // 更新角色名称
    const nameElement = document.getElementById('characterName');
    if (nameElement) {
        nameElement.textContent = info.name;
    }

    // 更新类别和时期
    const categoryElement = document.getElementById('characterCategory');
    if (categoryElement) {
        categoryElement.textContent = info.category;
    }

    const periodElement = document.getElementById('characterPeriod');
    if (periodElement) {
        periodElement.textContent = info.time_period;
    }

    // 更新关键特征
    const featuresElement = document.getElementById('keyFeatures');
    if (featuresElement && info.key_features) {
        featuresElement.innerHTML = info.key_features
            .map(feature => `<span class="feature-tag">${feature}</span>`)
            .join('');
    }

    // 更新背景知识
    const backgroundElement = document.getElementById('backgroundInfo');
    if (backgroundElement) {
        backgroundElement.innerHTML = `<p>${info.background}</p>`;
    }

    // 更新成就列表
    const achievementsElement = document.getElementById('achievements');
    if (achievementsElement && info.achievements) {
        achievementsElement.innerHTML = `
            <ul class="achievement-list">
                ${info.achievements.map(achievement => `<li>${achievement}</li>`).join('')}
            </ul>
        `;
    }
}

/**
 * 更新游戏统计
 */
function updateGameSummary(summary) {
    const totalQuestionsElement = document.getElementById('totalQuestions');
    if (totalQuestionsElement) {
        totalQuestionsElement.textContent = summary.total_questions;
    }

    const hintsUsedElement = document.getElementById('hintsUsed');
    if (hintsUsedElement) {
        hintsUsedElement.textContent = summary.hints_used;
    }

    const durationElement = document.getElementById('gameDuration');
    if (durationElement) {
        durationElement.textContent = formatDuration(summary.duration);
    }

    const difficultyElement = document.getElementById('gameDifficulty');
    if (difficultyElement) {
        const difficultyMap = {
            easy: '简单',
            medium: '中等',
            hard: '困难',
        };
        difficultyElement.textContent = difficultyMap[summary.difficulty] || summary.difficulty;
    }
}

/**
 * 更新对话回顾
 */
function updateConversationReview(conversation) {
    const reviewContainer = document.getElementById('conversationReview');
    if (!reviewContainer || !conversation || conversation.length === 0) return;

    reviewContainer.innerHTML = conversation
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
