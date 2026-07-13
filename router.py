"""
TokenPilot — Task classifier and routing engine.
Classifies prompts into categories and difficulty levels using pattern matching.
Determines whether to route to local model, API, or deterministic solver.
"""

import re
import logging

logger = logging.getLogger("tokenpilot.router")


def classify_task(prompt):
    """
    Classify a task prompt into category and difficulty.

    Args:
        prompt: The task prompt text.

    Returns:
        Tuple of (category, difficulty, model_target) where:
        - category: One of the 8 task categories
        - difficulty: "easy" or "hard"
        - model_target: "deterministic", "local", or "api"
    """
    p = prompt.strip()
    pl = p.lower()

    # ── Code Generation ───────────────────────────────────────────────
    # "Write a Python function ..."
    if re.search(r'write\s+(?:a\s+)?(?:python\s+)?function', pl):
        logger.info("Classified: code_generation / hard / api")
        return "code_generation", "hard", "api"

    # ── Code Debugging ────────────────────────────────────────────────
    # Contains code block + debugging keywords
    if '```' in p:
        is_hard = bool(re.search(
            r'(propose\s+a\s+fix|what\s+does.*evaluate|what\s+happens|what\s+do\s|'
            r'lambda|generator|closure|default\s+argument|class.level|shared)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        target = "api" if is_hard else "local"
        logger.info(f"Classified: code_debugging / {difficulty} / {target}")
        return "code_debugging", difficulty, target

    # ── Sentiment Classification ──────────────────────────────────────
    if re.search(r'(classify|determine|identify|analyze|analyse)\s+(?:the\s+)?sentiment', pl):
        is_hard = bool(re.search(
            r'(sarcasm|sarcastic|irony|ironic|hedge|wouldn.t|at\s+least|backhanded|'
            r'wouldn.t\s+say|wouldn.t\s+rush)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        logger.info(f"Classified: sentiment_classification / {difficulty} / local")
        return "sentiment_classification", difficulty, "local"

    # ── Named Entity Recognition ──────────────────────────────────────
    if re.search(r'extract\s+(?:all\s+)?named\s+entit', pl):
        is_hard = bool(re.search(
            r'(labeling\s+each|label\w*\s+each|noting\s+that|ambiguous|plausibly|'
            r'more\s+than\s+one\s+type)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        logger.info(f"Classified: named_entity_recognition / {difficulty} / local")
        return "named_entity_recognition", difficulty, "local"

    # ── Text Summarization ────────────────────────────────────────────
    if re.search(r'summar(ize|ise|y)\b', pl):
        is_hard = bool(re.search(
            r'(exactly\s+\d+|bullet\s+point|under\s+\d+\s+words|'
            r'each\s+under|making\s+sure|must\s+appear|must\s+mention)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        target = "local"  # Try local for all, API quality is only marginally better
        logger.info(f"Classified: text_summarization / {difficulty} / {target}")
        return "text_summarization", difficulty, target

    # ── Mathematical Reasoning ────────────────────────────────────────
    # Simple arithmetic
    if re.search(r'what\s+is\s+\d+(?:\.\d+)?\s*[\+\-×x\*÷/−–]\s*\d+', pl):
        logger.info("Classified: math_reasoning / easy / deterministic")
        return "math_reasoning", "easy", "deterministic"

    # Word problems with math keywords
    if re.search(
        r'(discount|sales\s*tax|percent|liters?\s+per|pipe\s+\w+\s+can\s+fill|'
        r'invest\s+\$|price\s+(?:is|was)\s+(?:increased|decreased)|'
        r'items?\b.*(?:sells?|remain)|tank\s+starts?|grows?\s+by\s+\d+%|'
        r'shrinks?\s+by\s+\d+%|how\s+many\s+items\s+remain|'
        r'increased\s+by\s+\d+%.*decreased\s+by\s+\d+%|'
        r'costs?\s+\$\d+)',
        pl
    ):
        logger.info("Classified: math_reasoning / hard / deterministic")
        return "math_reasoning", "hard", "deterministic"

    # ── Logical / Deductive Reasoning ─────────────────────────────────
    if re.search(
        r'(who\s+owns|who\s+sits|finishing\s+order|seating\s+order|'
        r'what\s+did.*score|which\s+(?:box|department|house|color)|'
        r'how\s+many\s+marbles|what\s+is\s+the\s+weight|what\s+color|'
        r'lighter\s+than|heavier\s+than|immediately\s+(?:left|right|after|before)|'
        r'different\s+pet|different\s+department|different\s+color|'
        r'sit\s+in\s+(?:a\s+)?row|painted\s+different|'
        r'each\s+(?:own|scored|work)|constraint)',
        pl
    ):
        # Count entities/people mentioned to gauge complexity
        # Hard: 4+ entities, multiple constraint types
        people_patterns = re.findall(r'(?:five|four|5|4)\s+(?:\w+\s+)?(?:friends|runners|boxes|houses|colleagues|seats)', pl)
        is_hard = bool(people_patterns) or bool(re.search(
            r'(five|painted\s+different|numbered\s+1\s+to\s+5|'
            r'different\s+numbers?\s+of\s+marbles|different\s+department)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        target = "api" if is_hard else "local"
        logger.info(f"Classified: logical_reasoning / {difficulty} / {target}")
        return "logical_reasoning", difficulty, target

    # ── Factual Knowledge ─────────────────────────────────────────────
    if re.search(r'(explain|what\s+is\s+(?:a\s+)?(?!the\s+(?:final|total|result)))', pl):
        is_hard = bool(re.search(
            r'(under\s+\d+\s+words|in\s+under\s+\d+\s+words|'
            r'give\s+(?:one|an?)\s+(?:concrete|specific)\s+(?:real.world\s+)?example|'
            r'difference\s+between)',
            pl
        ))
        difficulty = "hard" if is_hard else "easy"
        target = "local"  # Try local for all factual
        logger.info(f"Classified: factual_knowledge / {difficulty} / {target}")
        return "factual_knowledge", difficulty, target

    # ── Default: treat as factual knowledge ───────────────────────────
    logger.info("Classified: factual_knowledge / easy / local (default)")
    return "factual_knowledge", "easy", "local"


def get_routing_info(category, difficulty, model_target):
    """
    Get human-readable routing info for display.

    Returns:
        Dict with routing details for the demo UI.
    """
    model_names = {
        "deterministic": "Python Compute (0 tokens)",
        "local": "Ollama Qwen 2.5 3B (0 tokens)",
        "api": "Fireworks API",
    }

    category_labels = {
        "math_reasoning": "🔢 Math Reasoning",
        "sentiment_classification": "😊 Sentiment Classification",
        "named_entity_recognition": "🏷️ Named Entity Recognition",
        "factual_knowledge": "📚 Factual Knowledge",
        "text_summarization": "📝 Text Summarization",
        "logical_reasoning": "🧩 Logical Reasoning",
        "code_debugging": "🐛 Code Debugging",
        "code_generation": "💻 Code Generation",
    }

    return {
        "category": category,
        "category_label": category_labels.get(category, category),
        "difficulty": difficulty,
        "model_target": model_target,
        "model_name": model_names.get(model_target, model_target),
        "uses_api": model_target == "api",
        "tokens_cost": "0" if model_target != "api" else "varies",
    }
