"""
TokenPilot — Category-specific solvers.
Each solver handles one task category with optimized prompts and routing.
Includes a deterministic math solver that uses zero tokens.
"""

import re
import logging
from prompts import SYSTEM_PROMPTS

logger = logging.getLogger("tokenpilot.solvers")


# ═══════════════════════════════════════════════════════════════════════
#  MATH SOLVER — Deterministic Python computation (zero tokens!)
# ═══════════════════════════════════════════════════════════════════════

def solve_math(prompt, difficulty, ollama, fireworks):
    """Solve math problems. Tries deterministic first, then LLM fallback."""
    # Try deterministic computation
    result = _math_deterministic(prompt)
    if result is not None:
        logger.info(f"Math solved deterministically: {result}")
        return result

    # Fallback: ask LLM to solve, prefer local
    logger.info("Math deterministic failed, falling back to LLM")
    system = SYSTEM_PROMPTS["math"]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if ollama and ollama.available:
        try:
            response = ollama.chat(messages, max_tokens=200, temperature=0.0)
            # Extract the last number from the response
            answer = _extract_final_answer(response)
            if answer:
                return answer
            return response.strip()
        except Exception as e:
            logger.warning(f"Local math fallback failed: {e}")

    # API fallback
    response = fireworks.chat(messages, model_type="general", max_tokens=200, temperature=0.0)
    answer = _extract_final_answer(response)
    return answer if answer else response.strip()


def _math_deterministic(prompt):
    """Try to solve math deterministically. Returns answer string or None."""
    p = prompt.strip()
    pl = p.lower()

    # ── Pattern 1: Simple arithmetic ──────────────────────────────────
    m = re.search(r'[Ww]hat\s+is\s+(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)', p)
    if m:
        return _fmt(float(m.group(1)) + float(m.group(2)))

    m = re.search(r'[Ww]hat\s+is\s+(\d+(?:\.\d+)?)\s*[\-−–]\s*(\d+(?:\.\d+)?)', p)
    if m:
        return _fmt(float(m.group(1)) - float(m.group(2)))

    m = re.search(r'[Ww]hat\s+is\s+(\d+(?:\.\d+)?)\s*[×x\*]\s*(\d+(?:\.\d+)?)', p)
    if m:
        return _fmt(float(m.group(1)) * float(m.group(2)))

    m = re.search(r'[Ww]hat\s+is\s+(\d+(?:\.\d+)?)\s*[÷/]\s*(\d+(?:\.\d+)?)', p)
    if m and float(m.group(2)) != 0:
        return _fmt(float(m.group(1)) / float(m.group(2)))

    # ── Pattern 2: Discount + Tax ─────────────────────────────────────
    cost_m = re.search(r'costs?\s+\$(\d+(?:\.\d+)?)', p, re.I)
    discount_m = re.search(r'(\d+(?:\.\d+)?)%\s*discount', pl)
    tax_m = re.search(r'(\d+(?:\.\d+)?)%\s*(?:sales\s+)?tax', pl)
    if cost_m and discount_m and tax_m:
        cost = float(cost_m.group(1))
        discount = float(discount_m.group(1))
        tax = float(tax_m.group(1))
        final = cost * (1 - discount / 100) * (1 + tax / 100)
        return _fmt_decimal(final, pl)

    # ── Pattern 3: Store / inventory items ────────────────────────────
    items_m = re.search(r'(?:has|with|starts?\s+with)\s+(\d+)\s*items', pl)
    sells_pct_m = re.search(r'sells?\s+(\d+(?:\.\d+)?)%', pl)
    if items_m and sells_pct_m:
        total = float(items_m.group(1))
        pct = float(sells_pct_m.group(1))
        remaining = total - total * pct / 100
        # Additional items sold (e.g., "60 more on Tuesday")
        extras = re.findall(r'(\d+)\s+more', pl)
        for e in extras:
            remaining -= float(e)
        return _fmt(remaining)

    # ── Pattern 4: Tank / container drain-fill ────────────────────────
    tank_m = re.search(r'starts?\s+with\s+(\d+(?:\.\d+)?)\s*(?:liters?|gallons?|L\b)', pl)
    if tank_m:
        volume = float(tank_m.group(1))
        # Allow extra words between verb and rate (e.g., "drains again at 5 liters")
        ops = re.findall(
            r'(drain\w*|refill\w*|fill\w*)(?:\s+\w+)*?\s+(?:at\s+)?(\d+(?:\.\d+)?)\s*'
            r'(?:liters?|gallons?|L)\s*per\s*minute\s*for\s*(\d+(?:\.\d+)?)\s*minutes?',
            pl
        )
        if ops:
            for op, rate, dur in ops:
                r, d = float(rate), float(dur)
                volume = volume - r * d if 'drain' in op else volume + r * d
            return _fmt(volume)

    # ── Pattern 5: Pipe / work-rate problem ───────────────────────────
    pipe_m = re.findall(
        r'(?:pipe\s+\w+|one\s+pipe|first\s+pipe|second\s+pipe)\s+can\s+fill.*?'
        r'in\s+(\d+(?:\.\d+)?)\s*hours?',
        pl
    )
    if len(pipe_m) >= 2:
        combined_rate = sum(1 / float(h) for h in pipe_m)
        time_needed = 1 / combined_rate
        return _fmt_decimal(time_needed, pl)

    # ── Pattern 6: Sequential percentage price changes ────────────────
    price_m = re.search(r'(?:original\s+)?price\s+(?:was|is)\s+\$(\d+(?:\.\d+)?)', pl)
    if price_m:
        price = float(price_m.group(1))
        changes = re.findall(r'(increase[ds]*|decrease[ds]*)\s+by\s+(\d+(?:\.\d+)?)%', pl)
        if changes:
            for direction, pct in changes:
                p_val = float(pct)
                if 'increase' in direction:
                    price *= (1 + p_val / 100)
                else:
                    price *= (1 - p_val / 100)
            return f"${price:.2f}"

    # ── Pattern 7: Investment / compound growth ───────────────────────
    invest_m = re.search(r'invest\s+\$(\d+(?:\.\d+)?)', pl)
    if invest_m:
        amount = float(invest_m.group(1))
        # Parse year-by-year changes, handling elided keywords like
        # "year 1 it grows by 5%, in year 2 by 8%, in year 3 it shrinks by 3%"
        # Strategy: find all "grows/shrinks by X%" first, then find orphan "by X%"
        # and assign them the direction of the previous explicit keyword.
        
        # Find all percentage mentions with optional direction keyword
        all_pcts = re.findall(
            r'(grow\w*|shrink\w*|increase\w*|decrease\w*|gain\w*|los[es]\w*)?'
            r'\s*(?:by\s+)(\d+(?:\.\d+)?)%',
            pl
        )
        if all_pcts:
            last_direction = 'grow'  # default to growth
            for direction, pct in all_pcts:
                p_val = float(pct)
                if direction:  # explicit keyword found
                    last_direction = direction
                if any(w in last_direction for w in ['grow', 'increase', 'gain']):
                    amount *= (1 + p_val / 100)
                else:
                    amount *= (1 - p_val / 100)
            return f"${amount:.2f}"

    # ── Pattern 8: General percentage calculation ─────────────────────
    # "X% of Y" type questions
    pct_of_m = re.search(r'(\d+(?:\.\d+)?)%\s+of\s+(\d+(?:\.\d+)?)', pl)
    if pct_of_m:
        pct = float(pct_of_m.group(1))
        base = float(pct_of_m.group(2))
        return _fmt(base * pct / 100)

    return None


def _fmt(n):
    """Format a number: integers as int, floats with 2 decimals."""
    if isinstance(n, float) and n == int(n):
        return str(int(n))
    if isinstance(n, float):
        # Remove trailing zeros but keep at least one decimal if needed
        formatted = f"{n:.2f}"
        return formatted
    return str(n)


def _fmt_decimal(n, prompt_lower):
    """Format with specific decimal places based on prompt instructions."""
    if 'rounded to 1 decimal' in prompt_lower or 'round to 1 decimal' in prompt_lower:
        return f"{n:.1f}"
    if 'rounded to 2 decimal' in prompt_lower or 'round to 2 decimal' in prompt_lower:
        return f"{n:.2f}"
    return _fmt(n)


def _extract_final_answer(text):
    """Extract the last number or short answer from LLM response."""
    lines = text.strip().split('\n')
    for line in reversed(lines):
        line = line.strip()
        # Try to find a number (possibly with $ prefix)
        m = re.search(r'\$?([\d,]+(?:\.\d+)?)', line)
        if m:
            return line.strip()
    return None


# ═══════════════════════════════════════════════════════════════════════
#  SENTIMENT SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_sentiment(prompt, difficulty, ollama, fireworks):
    """Classify sentiment. Local model handles all difficulties."""
    system = SYSTEM_PROMPTS["sentiment"]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    # Try local first (all difficulties)
    if ollama and ollama.available:
        try:
            return ollama.chat(messages, max_tokens=100, temperature=0.0)
        except Exception as e:
            logger.warning(f"Local sentiment failed: {e}")

    # Fallback to API
    return fireworks.chat(messages, model_type="general", max_tokens=100, temperature=0.0)


# ═══════════════════════════════════════════════════════════════════════
#  NER SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_ner(prompt, difficulty, ollama, fireworks):
    """Extract named entities. Local model for all difficulties."""
    key = "ner_hard" if difficulty == "hard" else "ner_easy"
    system = SYSTEM_PROMPTS[key]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if ollama and ollama.available:
        try:
            return ollama.chat(messages, max_tokens=200, temperature=0.0)
        except Exception as e:
            logger.warning(f"Local NER failed: {e}")

    return fireworks.chat(messages, model_type="general", max_tokens=200, temperature=0.0)


# ═══════════════════════════════════════════════════════════════════════
#  FACTUAL KNOWLEDGE SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_factual(prompt, difficulty, ollama, fireworks):
    """Answer factual questions. Local for easy, API for hard."""
    key = "factual_hard" if difficulty == "hard" else "factual_easy"
    system = SYSTEM_PROMPTS[key]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if difficulty == "easy":
        # Try local first
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=120, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local factual failed: {e}")
        # Fallback to API
        return fireworks.chat(messages, model_type="general", max_tokens=120, temperature=0.0)
    else:
        # Hard: use API for better quality
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=200, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local factual hard failed: {e}")
        return fireworks.chat(messages, model_type="general", max_tokens=200, temperature=0.0)


# ═══════════════════════════════════════════════════════════════════════
#  TEXT SUMMARIZATION SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_summary(prompt, difficulty, ollama, fireworks):
    """Summarize text. Local for easy, API for hard format constraints."""
    key = "summary_hard" if difficulty == "hard" else "summary_easy"
    system = SYSTEM_PROMPTS[key]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if difficulty == "easy":
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=120, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local summary failed: {e}")
        return fireworks.chat(messages, model_type="general", max_tokens=120, temperature=0.0)
    else:
        # Hard: strict format constraints → use API for reliability
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=250, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local summary hard failed: {e}")
        return fireworks.chat(messages, model_type="general", max_tokens=250, temperature=0.0)


# ═══════════════════════════════════════════════════════════════════════
#  LOGICAL REASONING SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_logic(prompt, difficulty, ollama, fireworks):
    """Solve logic puzzles. Local for easy, API for hard multi-constraint."""
    key = "logic_hard" if difficulty == "hard" else "logic_easy"
    system = SYSTEM_PROMPTS[key]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if difficulty == "easy":
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=150, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local logic failed: {e}")
        return fireworks.chat(messages, model_type="general", max_tokens=150, temperature=0.0)
    else:
        # Hard: complex constraints → API with strong reasoning
        return fireworks.chat(
            messages, model_type="general", max_tokens=300,
            temperature=0.0
        )


# ═══════════════════════════════════════════════════════════════════════
#  CODE DEBUGGING SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_code_debug(prompt, difficulty, ollama, fireworks):
    """Find bugs in code. Local for easy, kimi-k2p7-code for hard."""
    key = "code_debug_hard" if difficulty == "hard" else "code_debug_easy"
    system = SYSTEM_PROMPTS[key]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    if difficulty == "easy":
        if ollama and ollama.available:
            try:
                return ollama.chat(messages, max_tokens=200, temperature=0.0)
            except Exception as e:
                logger.warning(f"Local code debug failed: {e}")
        return fireworks.chat(
            messages, model_type="code", max_tokens=200,
            temperature=0.0, reasoning_effort="low"
        )
    else:
        # Hard bugs: use specialized code model
        return fireworks.chat(
            messages, model_type="code", max_tokens=400,
            temperature=0.0, reasoning_effort="low"
        )


# ═══════════════════════════════════════════════════════════════════════
#  CODE GENERATION SOLVER
# ═══════════════════════════════════════════════════════════════════════

def solve_code_gen(prompt, difficulty, ollama, fireworks):
    """Generate code. Always uses kimi-k2p7-code for correctness."""
    system = SYSTEM_PROMPTS["code_gen"]
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": prompt},
    ]

    response = fireworks.chat(
        messages, model_type="code", max_tokens=800,
        temperature=0.0, reasoning_effort="medium"
    )

    # Post-process: strip markdown formatting if present
    response = response.strip()
    if response.startswith("```python"):
        response = response[len("```python"):].strip()
    if response.startswith("```"):
        response = response[3:].strip()
    if response.endswith("```"):
        response = response[:-3].strip()

    return response


# ═══════════════════════════════════════════════════════════════════════
#  SOLVER DISPATCHER
# ═══════════════════════════════════════════════════════════════════════

# Maps category → solver function
SOLVER_MAP = {
    "math_reasoning": solve_math,
    "sentiment_classification": solve_sentiment,
    "named_entity_recognition": solve_ner,
    "factual_knowledge": solve_factual,
    "text_summarization": solve_summary,
    "logical_reasoning": solve_logic,
    "code_debugging": solve_code_debug,
    "code_generation": solve_code_gen,
}


def solve_task(prompt, category, difficulty, ollama, fireworks):
    """
    Dispatch a task to the appropriate solver.

    Args:
        prompt: The task prompt text.
        category: Detected category string.
        difficulty: "easy" or "hard".
        ollama: OllamaModel instance (can be None).
        fireworks: FireworksModel instance.

    Returns:
        The answer string.
    """
    solver = SOLVER_MAP.get(category)
    if solver is None:
        logger.warning(f"Unknown category '{category}', defaulting to factual")
        solver = solve_factual

    try:
        answer = solver(prompt, difficulty, ollama, fireworks)
        return answer.strip() if answer else ""
    except Exception as e:
        logger.error(f"Solver error for {category}/{difficulty}: {e}")
        # Emergency fallback: try API with generic prompt
        try:
            messages = [
                {"role": "system", "content": "Answer concisely and accurately."},
                {"role": "user", "content": prompt},
            ]
            return fireworks.chat(messages, model_type="general", max_tokens=300).strip()
        except Exception as e2:
            logger.error(f"Emergency fallback also failed: {e2}")
            return f"Unable to process: {str(e)}"
