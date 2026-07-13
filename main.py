#!/usr/bin/env python3
"""
TokenPilot — Main entry point.
Reads tasks from /input/tasks.json, routes them through the hybrid AI engine,
and writes results to /output/results.json.
"""

import os
import sys
import json
import time
import logging
import concurrent.futures

from models import OllamaModel, FireworksModel
from router import classify_task, get_routing_info
from solvers import solve_task

# ── Logging setup ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("tokenpilot")


def load_tasks(input_path):
    """Load tasks from JSON file."""
    logger.info(f"Loading tasks from {input_path}")
    with open(input_path, "r", encoding="utf-8") as f:
        tasks = json.load(f)
    logger.info(f"Loaded {len(tasks)} tasks")
    return tasks


def save_results(results, output_path):
    """Save results to JSON file."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved {len(results)} results to {output_path}")


def process_single_task(task, ollama, fireworks):
    """
    Process a single task: classify, route, solve.

    Returns:
        Dict with task_id, answer, and routing metadata.
    """
    # Get task ID (handle both spec format and sample data format)
    task_id = task.get("task_id") or task.get("id", "unknown")
    prompt = task.get("prompt", "")

    if not prompt:
        return {"task_id": task_id, "answer": "", "_route": "empty"}

    # Classify the task
    category, difficulty, model_target = classify_task(prompt)
    route_info = get_routing_info(category, difficulty, model_target)

    logger.info(
        f"Task {task_id}: {route_info['category_label']} "
        f"({difficulty}) → {route_info['model_name']}"
    )

    # Solve the task
    start = time.time()
    answer = solve_task(prompt, category, difficulty, ollama, fireworks)
    elapsed = time.time() - start

    logger.info(f"Task {task_id} solved in {elapsed:.1f}s")

    return {
        "task_id": task_id,
        "answer": answer,
        "_category": category,
        "_difficulty": difficulty,
        "_model_target": model_target,
        "_elapsed": round(elapsed, 2),
    }


def process_all_tasks(tasks, ollama, fireworks):
    """
    Process all tasks with concurrent API calls + sequential local inference.

    Strategy:
    1. Deterministic tasks first (instant, no model needed)
    2. API tasks submitted to thread pool (I/O bound, concurrent)
    3. Local tasks processed sequentially (CPU bound)
    """
    results = []
    classified = []

    # Phase 0: Classify all tasks
    for task in tasks:
        task_id = task.get("task_id") or task.get("id", "unknown")
        prompt = task.get("prompt", "")
        category, difficulty, model_target = classify_task(prompt)
        classified.append((task, category, difficulty, model_target))

    # Separate by routing target
    deterministic = [(t, c, d) for t, c, d, m in classified if m == "deterministic"]
    local_tasks = [(t, c, d) for t, c, d, m in classified if m == "local"]
    api_tasks = [(t, c, d) for t, c, d, m in classified if m == "api"]

    # If ollama is not available, move local tasks to API
    if not (ollama and ollama.available):
        logger.warning("Ollama not available — routing all local tasks to API")
        api_tasks.extend(local_tasks)
        local_tasks = []

    stats = {
        "deterministic": len(deterministic),
        "local": len(local_tasks),
        "api": len(api_tasks),
        "total": len(tasks),
    }
    logger.info(f"Routing breakdown: {stats}")

    # Phase 1: Deterministic tasks (instant)
    for task, cat, diff in deterministic:
        result = process_single_task(task, ollama, fireworks)
        results.append(result)

    # Phase 2: API + Local tasks concurrently
    api_results = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        # Submit all API tasks to thread pool
        api_futures = {}
        for task, cat, diff in api_tasks:
            task_id = task.get("task_id") or task.get("id", "unknown")
            future = executor.submit(process_single_task, task, ollama, fireworks)
            api_futures[future] = task_id

        # Process local tasks sequentially on main thread
        for task, cat, diff in local_tasks:
            result = process_single_task(task, ollama, fireworks)
            results.append(result)

        # Collect API results
        for future in concurrent.futures.as_completed(api_futures):
            task_id = api_futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                logger.error(f"API task {task_id} failed: {e}")
                results.append({"task_id": task_id, "answer": f"Error: {str(e)}"})

    return results


def main():
    """Main entry point for the TokenPilot agent."""
    start_time = time.time()

    logger.info("=" * 60)
    logger.info("  TokenPilot — Smart AI Agent Router")
    logger.info("=" * 60)

    # ── Determine I/O paths ───────────────────────────────────────────
    # Docker environment: /input/tasks.json → /output/results.json
    # Local dev: ./input/tasks.json → ./output/results.json
    input_path = "/input/tasks.json"
    output_path = "/output/results.json"

    # Fallback for local development
    if not os.path.exists(input_path):
        local_input = os.path.join(os.path.dirname(__file__), "input", "tasks.json")
        if os.path.exists(local_input):
            input_path = local_input
            output_path = os.path.join(os.path.dirname(__file__), "output", "results.json")
        else:
            # Try queries_raw.json as sample data
            sample_path = os.path.join(os.path.dirname(__file__), "queries_raw.json")
            if os.path.exists(sample_path):
                input_path = sample_path
                output_path = os.path.join(os.path.dirname(__file__), "output", "results.json")
            else:
                logger.error("No input file found!")
                sys.exit(1)

    # ── Initialize models ─────────────────────────────────────────────
    logger.info("Initializing models...")

    ollama = OllamaModel()
    fireworks = FireworksModel()

    if not ollama.available:
        logger.warning("Ollama not available — all tasks will use Fireworks API")

    if not fireworks.api_key:
        logger.warning("No FIREWORKS_API_KEY set — API calls will fail")

    # ── Load and process tasks ────────────────────────────────────────
    try:
        tasks = load_tasks(input_path)
    except Exception as e:
        logger.error(f"Failed to load tasks: {e}")
        sys.exit(1)

    results = process_all_tasks(tasks, ollama, fireworks)

    # ── Format output (array of objects as specified by rules) ───
    output = []
    for r in results:
        output.append({
            "task_id": r["task_id"],
            "answer": r["answer"],
        })

    # ── Save results ──────────────────────────────────────────────────
    try:
        save_results(output, output_path)
    except Exception as e:
        logger.error(f"Failed to save results: {e}")
        sys.exit(1)

    # ── Summary ───────────────────────────────────────────────────────
    elapsed = time.time() - start_time
    api_tokens = fireworks.total_tokens_used

    logger.info("=" * 60)
    logger.info(f"  Completed {len(output)} tasks in {elapsed:.1f}s")
    logger.info(f"  Total Fireworks API tokens: {api_tokens}")
    logger.info(f"  Output: {output_path}")
    logger.info("=" * 60)

    sys.exit(0)


if __name__ == "__main__":
    main()
