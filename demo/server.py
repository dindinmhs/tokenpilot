"""
TokenPilot — Demo Backend Server
Flask API that connects the demo UI to the TokenPilot routing engine.
"""

import os
import sys
import json
import logging
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Add parent directory to path so we can import the agent modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import OllamaModel, FireworksModel
from router import classify_task, get_routing_info
from solvers import solve_task

# ── Flask app setup ───────────────────────────────────────────────
app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("tokenpilot.demo")


# ── Static file serving ──────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('.', 'index.html')


@app.route('/health')
def health():
    return jsonify({"status": "ok", "service": "tokenpilot-demo"})


# ── Task processing endpoint ─────────────────────────────────────
@app.route('/process', methods=['POST'])
def process_tasks():
    """Process a batch of tasks through the TokenPilot engine."""
    data = request.get_json()

    if not data or 'tasks' not in data:
        return jsonify({"error": "Missing 'tasks' field"}), 400

    tasks = data['tasks']
    config = data.get('config', {})

    # Apply config overrides
    if config.get('api_key'):
        os.environ['FIREWORKS_API_KEY'] = config['api_key']
    if config.get('base_url'):
        os.environ['FIREWORKS_BASE_URL'] = config['base_url']
    if config.get('allowed_models'):
        os.environ['ALLOWED_MODELS'] = config['allowed_models']

    # Initialize models
    ollama = OllamaModel()
    fireworks = FireworksModel()

    results = []
    for task in tasks:
        task_id = task.get('task_id') or task.get('id', 'unknown')
        prompt = task.get('prompt', '')

        if not prompt:
            results.append({"task_id": task_id, "answer": ""})
            continue

        try:
            # Classify and route
            category, difficulty, model_target = classify_task(prompt)
            route_info = get_routing_info(category, difficulty, model_target)

            # Solve
            import time
            start = time.time()
            answer = solve_task(prompt, category, difficulty, ollama, fireworks)
            elapsed = round(time.time() - start, 2)

            results.append({
                "task_id": task_id,
                "answer": answer,
                "_category": category,
                "_difficulty": difficulty,
                "_model_target": model_target,
                "_model_name": route_info['model_name'],
                "_elapsed": elapsed,
            })

            logger.info(f"Task {task_id}: {category}/{difficulty} → {model_target} ({elapsed}s)")

        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            results.append({
                "task_id": task_id,
                "answer": f"Error: {str(e)}",
                "_error": True,
            })

    return jsonify({
        "results": results,
        "total": len(results),
        "api_tokens": fireworks.total_tokens_used,
    })


# ── Classify endpoint (for real-time UI updates) ─────────────────
@app.route('/classify', methods=['POST'])
def classify():
    """Classify a single task without solving it."""
    data = request.get_json()
    prompt = data.get('prompt', '')

    if not prompt:
        return jsonify({"error": "Missing 'prompt' field"}), 400

    category, difficulty, model_target = classify_task(prompt)
    route_info = get_routing_info(category, difficulty, model_target)

    return jsonify(route_info)


# ── Run server ────────────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.environ.get('DEMO_PORT', 5000))
    logger.info(f"Starting TokenPilot Demo Server on port {port}")
    logger.info(f"Open http://localhost:{port} in your browser")
    app.run(host='0.0.0.0', port=port, debug=True)
