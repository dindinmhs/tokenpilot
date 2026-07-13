/**
 * TokenPilot — Demo UI Application Logic
 * Handles task loading, processing via backend API, and result display.
 */

// ═══════════════════════════════════════════════════════════════════
//  STATE
// ═══════════════════════════════════════════════════════════════════

const state = {
    tasks: [],
    results: [],
    processing: false,
    processedCount: 0,
};

// Category metadata
const CATEGORIES = {
    math_reasoning:           { icon: '🔢', label: 'Math Reasoning',     color: '#10b981' },
    sentiment_classification: { icon: '😊', label: 'Sentiment',          color: '#8b5cf6' },
    named_entity_recognition: { icon: '🏷️', label: 'NER',               color: '#3b82f6' },
    factual_knowledge:        { icon: '📚', label: 'Factual Knowledge',  color: '#06b6d4' },
    text_summarization:       { icon: '📝', label: 'Summarization',      color: '#f59e0b' },
    logical_reasoning:        { icon: '🧩', label: 'Logical Reasoning',  color: '#f43f5e' },
    code_debugging:           { icon: '🐛', label: 'Code Debugging',     color: '#ef4444' },
    code_generation:          { icon: '💻', label: 'Code Generation',    color: '#a855f7' },
};

// Sample tasks for demo
const SAMPLE_TASKS = [
    { task_id: "demo-01", prompt: "What is 424 + 686?" },
    { task_id: "demo-02", prompt: "An item costs $71. It has a 30% discount applied, then 8% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?" },
    { task_id: "demo-03", prompt: "Classify the sentiment of this review and justify it in one sentence: \"This laptop's battery easily lasts a full workday, and the screen is gorgeous.\"" },
    { task_id: "demo-04", prompt: "Summarize this in one sentence: Researchers found that a new coating reduces bacterial growth on hospital door handles by 90%, and the material costs about the same as standard paint to apply." },
    { task_id: "demo-05", prompt: "Extract all named entities (person, organization, location, date) from this sentence: \"Noor met with representatives from Solace Health in Seoul on March 18, 2025 to finalize the merger.\"" },
    { task_id: "demo-06", prompt: "Find and explain the bug in this Python function:\n```python\ndef is_even(n):\n    if n % 2 == 1:\n        return True\n    return False\n```" },
    { task_id: "demo-07", prompt: "Three friends, Ana, Ben, and Cleo, each own a different pet: a cat, a dog, or a fish. Ana does not own the dog. Ben does not own the fish. Cleo owns the cat. Who owns the dog?" },
    { task_id: "demo-08", prompt: "Write a Python function `is_palindrome(s)` that returns True if the string s reads the same forwards and backwards (ignore case), else False." },
    { task_id: "demo-09", prompt: "What is photosynthesis? Explain in one or two sentences." },
    { task_id: "demo-10", prompt: "Pipe A can fill a pool in 6 hours. Pipe B can fill the same pool in 4 hours. If both pipes are opened together, how many hours will it take to fill the pool? Answer as a decimal rounded to 1 decimal place." },
];

// ═══════════════════════════════════════════════════════════════════
//  TASK CLASSIFICATION (client-side mirror of router.py)
// ═══════════════════════════════════════════════════════════════════

function classifyTask(prompt) {
    const pl = prompt.toLowerCase();

    if (/write\s+(?:a\s+)?(?:python\s+)?function/i.test(pl)) {
        return { category: 'code_generation', difficulty: 'hard', target: 'api' };
    }

    if (prompt.includes('```')) {
        const isHard = /propose\s+a\s+fix|what\s+does.*evaluate|what\s+happens|lambda|generator|closure|default\s+argument/.test(pl);
        return { category: 'code_debugging', difficulty: isHard ? 'hard' : 'easy', target: isHard ? 'api' : 'local' };
    }

    if (/(classify|determine|identify|analyze)\s+(?:the\s+)?sentiment/.test(pl)) {
        const isHard = /sarcasm|irony|wouldn.t|at\s+least/.test(pl);
        return { category: 'sentiment_classification', difficulty: isHard ? 'hard' : 'easy', target: 'local' };
    }

    if (/extract\s+(?:all\s+)?named\s+entit/.test(pl)) {
        const isHard = /labeling\s+each|noting\s+that|ambiguous|plausibly/.test(pl);
        return { category: 'named_entity_recognition', difficulty: isHard ? 'hard' : 'easy', target: 'local' };
    }

    if (/summar(ize|ise|y)\b/.test(pl)) {
        const isHard = /exactly\s+\d+|bullet\s+point|under\s+\d+\s+words|each\s+under|must\s+appear/.test(pl);
        return { category: 'text_summarization', difficulty: isHard ? 'hard' : 'easy', target: 'local' };
    }

    if (/what\s+is\s+\d+(?:\.\d+)?\s*[\+\-×x\*÷\/]\s*\d+/.test(pl)) {
        return { category: 'math_reasoning', difficulty: 'easy', target: 'deterministic' };
    }

    if (/(discount|sales\s*tax|percent|liters?\s+per|pipe\s+\w+\s+can\s+fill|invest\s+\$|costs?\s+\$\d+|grows?\s+by|shrinks?\s+by|increased\s+by|decreased\s+by|items?\b.*(?:sells?|remain))/.test(pl)) {
        return { category: 'math_reasoning', difficulty: 'hard', target: 'deterministic' };
    }

    if (/(who\s+owns|who\s+sits|finishing\s+order|seating\s+order|what\s+did.*score|which\s+(?:box|department|house)|how\s+many\s+marbles|what\s+is\s+the\s+weight|lighter\s+than|heavier\s+than|immediately\s+(?:left|right|after|before)|different\s+pet|each\s+(?:own|scored|work))/.test(pl)) {
        const isHard = /(five|four|painted\s+different|numbered\s+1\s+to\s+5|different\s+department)/.test(pl);
        return { category: 'logical_reasoning', difficulty: isHard ? 'hard' : 'easy', target: isHard ? 'api' : 'local' };
    }

    if (/(explain|what\s+is\s+(?:a\s+)?)/.test(pl)) {
        const isHard = /under\s+\d+\s+words|give\s+(?:one|an?)\s+(?:concrete|specific)\s+example|difference\s+between/.test(pl);
        return { category: 'factual_knowledge', difficulty: isHard ? 'hard' : 'easy', target: 'local' };
    }

    return { category: 'factual_knowledge', difficulty: 'easy', target: 'local' };
}

// ═══════════════════════════════════════════════════════════════════
//  UI FUNCTIONS
// ═══════════════════════════════════════════════════════════════════

function showToast(message, icon = '✅') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.innerHTML = `<span>${icon}</span> ${message}`;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 4000);
}

function updateStats(tasks, results) {
    const classifications = tasks.map(t => classifyTask(t.prompt || ''));
    const det = classifications.filter(c => c.target === 'deterministic').length;
    const local = classifications.filter(c => c.target === 'local').length;
    const api = classifications.filter(c => c.target === 'api').length;
    const total = tasks.length;

    document.getElementById('statTotal').textContent = total;
    document.getElementById('statLocal').textContent = det + local;
    document.getElementById('statAPI').textContent = api;

    const savings = total > 0 ? Math.round(((det + local) / total) * 100) : 0;
    document.getElementById('statSavings').textContent = savings + '%';

    // Update routing visualization
    document.getElementById('routingSection').style.display = total > 0 ? '' : 'none';
    if (total > 0) {
        document.getElementById('routeDetBar').style.width = (det / total * 100) + '%';
        document.getElementById('routeDetBar').textContent = det > 0 ? `${det} det.` : '';
        document.getElementById('routeLocalBar').style.width = (local / total * 100) + '%';
        document.getElementById('routeLocalBar').textContent = local > 0 ? `${local} local` : '';
        document.getElementById('routeApiBar').style.width = (api / total * 100) + '%';
        document.getElementById('routeApiBar').textContent = api > 0 ? `${api} API` : '';
        document.getElementById('routeDetCount').textContent = det;
        document.getElementById('routeLocalCount').textContent = local;
        document.getElementById('routeApiCount').textContent = api;
    }

    // Update category breakdown
    updateCategoryBreakdown(classifications, total);
}

function updateCategoryBreakdown(classifications, total) {
    const section = document.getElementById('breakdownSection');
    const grid = document.getElementById('breakdownGrid');

    if (total === 0) {
        section.style.display = 'none';
        return;
    }

    section.style.display = '';
    const counts = {};
    for (const c of classifications) {
        counts[c.category] = (counts[c.category] || 0) + 1;
    }

    grid.innerHTML = '';
    const maxCount = Math.max(...Object.values(counts), 1);

    for (const [cat, info] of Object.entries(CATEGORIES)) {
        const count = counts[cat] || 0;
        if (count === 0) continue;

        const card = document.createElement('div');
        card.className = 'breakdown-card';
        card.innerHTML = `
            <div class="breakdown-card__icon">${info.icon}</div>
            <div class="breakdown-card__info">
                <div class="breakdown-card__name">${info.label}</div>
                <div class="breakdown-card__bar">
                    <div class="breakdown-card__fill" style="width:${(count/maxCount)*100}%;background:${info.color}"></div>
                </div>
            </div>
            <div class="breakdown-card__count">${count}</div>
        `;
        grid.appendChild(card);
    }
}

function renderTaskCard(task, result, classification) {
    const card = document.createElement('div');
    card.className = 'task-card';
    const taskId = task.task_id || task.id || 'unknown';
    const catInfo = CATEGORIES[classification.category] || { icon: '❓', label: classification.category };

    const targetClass = classification.target === 'deterministic' ? 'deterministic' :
                        classification.target === 'local' ? 'local' : 'api';
    const targetLabel = classification.target === 'deterministic' ? '⚡ Python' :
                        classification.target === 'local' ? '🏠 Local' : '☁️ API';

    card.innerHTML = `
        <div class="task-card__header">
            <span class="task-card__id">${taskId}</span>
            <div class="task-card__badges">
                <span class="badge badge--category">${catInfo.icon} ${catInfo.label}</span>
                <span class="badge badge--${classification.difficulty}">${classification.difficulty}</span>
                <span class="badge badge--${targetClass}">${targetLabel}</span>
            </div>
        </div>
        <div class="task-card__prompt">${escapeHtml(task.prompt || '').substring(0, 250)}${(task.prompt || '').length > 250 ? '...' : ''}</div>
        ${result ? `<div class="task-card__answer">${escapeHtml(result.answer || '')}</div>` : '<div class="loading-spinner"></div>'}
        ${result && result._elapsed ? `<div class="task-card__meta"><span>⏱️ ${result._elapsed}s</span></div>` : ''}
    `;
    return card;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ═══════════════════════════════════════════════════════════════════
//  TASK LOADING
// ═══════════════════════════════════════════════════════════════════

function loadSampleTasks() {
    state.tasks = SAMPLE_TASKS;
    document.getElementById('inputArea').value = JSON.stringify(SAMPLE_TASKS, null, 2);
    document.getElementById('btnProcess').disabled = false;
    updateStats(state.tasks, []);
    showToast(`Loaded ${SAMPLE_TASKS.length} sample tasks`, '📋');
}

function loadFromFile(event) {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (e) => {
        try {
            const data = JSON.parse(e.target.result);
            const tasks = Array.isArray(data) ? data : [data];
            state.tasks = tasks;
            document.getElementById('inputArea').value = JSON.stringify(tasks, null, 2);
            document.getElementById('btnProcess').disabled = false;
            updateStats(state.tasks, []);
            showToast(`Loaded ${tasks.length} tasks from file`, '📂');
        } catch (err) {
            showToast('Invalid JSON file: ' + err.message, '❌');
        }
    };
    reader.readAsText(file);
    event.target.value = '';
}

function clearAll() {
    state.tasks = [];
    state.results = [];
    state.processedCount = 0;
    document.getElementById('inputArea').value = '';
    document.getElementById('btnProcess').disabled = true;
    document.getElementById('progressBar').style.display = 'none';
    document.getElementById('routingSection').style.display = 'none';
    document.getElementById('breakdownSection').style.display = 'none';
    document.getElementById('resultsCount').textContent = '';
    document.getElementById('taskList').innerHTML = `
        <div class="empty-state">
            <div class="empty-state__icon">🎯</div>
            <div class="empty-state__text">
                Load tasks and click "Process Tasks" to see results.<br>
                Tasks are intelligently routed to minimize API token usage.
            </div>
        </div>
    `;
    updateStats([], []);
    showToast('Cleared all data', '🗑️');
}

// ═══════════════════════════════════════════════════════════════════
//  TASK PROCESSING
// ═══════════════════════════════════════════════════════════════════

async function processAllTasks() {
    // Parse tasks from textarea if state is empty
    if (state.tasks.length === 0) {
        try {
            const text = document.getElementById('inputArea').value.trim();
            if (!text) {
                showToast('No tasks to process', '⚠️');
                return;
            }
            state.tasks = JSON.parse(text);
        } catch (err) {
            showToast('Invalid JSON: ' + err.message, '❌');
            return;
        }
    }

    state.processing = true;
    state.results = [];
    state.processedCount = 0;

    const btnProcess = document.getElementById('btnProcess');
    btnProcess.disabled = true;
    btnProcess.innerHTML = '<span class="loading-spinner"></span> Processing...';

    const progressBar = document.getElementById('progressBar');
    const progressFill = document.getElementById('progressFill');
    progressBar.style.display = '';
    progressFill.style.width = '0%';

    const taskList = document.getElementById('taskList');
    taskList.innerHTML = '';

    const backendUrl = document.getElementById('configBackend').value.trim();

    // Try backend first, fall back to demo mode
    let useBackend = true;
    try {
        const healthResp = await fetch(`${backendUrl}/health`, { signal: AbortSignal.timeout(3000) });
        if (!healthResp.ok) useBackend = false;
    } catch {
        useBackend = false;
    }

    if (useBackend) {
        showToast('Processing via backend server...', '🔄');
        await processViaBackend(backendUrl, taskList, progressFill);
    } else {
        showToast('Backend not available — running in demo mode', '🎮');
        await processDemo(taskList, progressFill);
    }

    btnProcess.innerHTML = '▶ Process Tasks';
    btnProcess.disabled = false;
    state.processing = false;

    document.getElementById('resultsCount').textContent = `(${state.results.length} results)`;
    showToast(`Processed ${state.results.length} tasks!`, '✅');
}

async function processViaBackend(backendUrl, taskList, progressFill) {
    try {
        const config = {
            api_key: document.getElementById('configApiKey').value.trim(),
            base_url: document.getElementById('configBaseUrl').value.trim(),
            allowed_models: document.getElementById('configModels').value.trim(),
        };

        const response = await fetch(`${backendUrl}/process`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ tasks: state.tasks, config }),
        });

        if (!response.ok) throw new Error(`Server error: ${response.status}`);

        const data = await response.json();
        state.results = data.results || [];

        // Render all results
        for (let i = 0; i < state.tasks.length; i++) {
            const task = state.tasks[i];
            const result = state.results.find(r => r.task_id === (task.task_id || task.id));
            const classification = classifyTask(task.prompt || '');
            taskList.appendChild(renderTaskCard(task, result, classification));

            const pct = ((i + 1) / state.tasks.length) * 100;
            progressFill.style.width = pct + '%';
        }
    } catch (err) {
        showToast('Backend error: ' + err.message, '❌');
    }
}

async function processDemo(taskList, progressFill) {
    // Simulated processing with client-side classification
    for (let i = 0; i < state.tasks.length; i++) {
        const task = state.tasks[i];
        const classification = classifyTask(task.prompt || '');

        // Simulate processing delay
        const delay = classification.target === 'deterministic' ? 100 :
                      classification.target === 'local' ? 500 : 800;
        await new Promise(resolve => setTimeout(resolve, delay));

        // Generate demo answer
        const answer = generateDemoAnswer(task, classification);
        const result = {
            task_id: task.task_id || task.id,
            answer: answer,
            _elapsed: (delay / 1000).toFixed(2),
            _category: classification.category,
            _target: classification.target,
        };

        state.results.push(result);
        taskList.appendChild(renderTaskCard(task, result, classification));

        const pct = ((i + 1) / state.tasks.length) * 100;
        progressFill.style.width = pct + '%';
    }
}

function generateDemoAnswer(task, classification) {
    const prompt = task.prompt || '';
    const pl = prompt.toLowerCase();

    // Try deterministic math
    if (classification.category === 'math_reasoning') {
        // Simple addition
        const addMatch = pl.match(/what\s+is\s+(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)/);
        if (addMatch) return String(parseFloat(addMatch[1]) + parseFloat(addMatch[2]));

        // Discount + tax
        const costMatch = prompt.match(/\$(\d+(?:\.\d+)?)/);
        const discountMatch = pl.match(/(\d+(?:\.\d+)?)%\s*discount/);
        const taxMatch = pl.match(/(\d+(?:\.\d+)?)%\s*(?:sales\s+)?tax/);
        if (costMatch && discountMatch && taxMatch) {
            const cost = parseFloat(costMatch[1]);
            const disc = parseFloat(discountMatch[1]);
            const tax = parseFloat(taxMatch[1]);
            const result = cost * (1 - disc/100) * (1 + tax/100);
            return result.toFixed(2);
        }

        // Pipe problem
        const pipeMatches = pl.match(/in\s+(\d+(?:\.\d+)?)\s*hours?/g);
        if (pipeMatches && pipeMatches.length >= 2) {
            const hours = pipeMatches.map(m => parseFloat(m.match(/(\d+(?:\.\d+)?)/)[1]));
            const rate = hours.reduce((sum, h) => sum + 1/h, 0);
            return (1/rate).toFixed(1);
        }

        return "[Demo mode — connect backend for real answers]";
    }

    // Demo answers for other categories
    const demoAnswers = {
        sentiment_classification: "Positive. The review expresses strong satisfaction with the product's features.",
        named_entity_recognition: "[Demo] Entities extracted: person, org, location, date as labeled.",
        factual_knowledge: "[Demo] Concise factual answer would appear here.",
        text_summarization: "[Demo] Summary of the provided text.",
        logical_reasoning: "[Demo] Step-by-step logical deduction leading to the answer.",
        code_debugging: "[Demo] Bug identified: the condition is inverted, causing incorrect behavior.",
        code_generation: "def is_palindrome(s):\n    return s.lower() == s.lower()[::-1]",
    };

    return demoAnswers[classification.category] || "[Demo mode — connect backend for real answers]";
}

// ═══════════════════════════════════════════════════════════════════
//  INPUT VALIDATION
// ═══════════════════════════════════════════════════════════════════

document.getElementById('inputArea').addEventListener('input', function() {
    const text = this.value.trim();
    let valid = false;
    if (text) {
        try {
            const data = JSON.parse(text);
            valid = Array.isArray(data) && data.length > 0;
            if (valid) {
                state.tasks = data;
                updateStats(state.tasks, []);
            }
        } catch { }
    }
    document.getElementById('btnProcess').disabled = !valid;
});

// ═══════════════════════════════════════════════════════════════════
//  INIT
// ═══════════════════════════════════════════════════════════════════

document.addEventListener('DOMContentLoaded', () => {
    // Animate stat numbers on load
    document.querySelectorAll('.stat-card__value').forEach(el => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(10px)';
        setTimeout(() => {
            el.style.transition = 'all 0.5s ease-out';
            el.style.opacity = '1';
            el.style.transform = 'translateY(0)';
        }, 300);
    });
});
