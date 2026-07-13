"""
TokenPilot — Optimized system prompts for each task category.
Designed to minimize input tokens while maximizing answer accuracy.
"""

SYSTEM_PROMPTS = {
    # ── Sentiment Classification ──────────────────────────────────────
    "sentiment": (
        "Classify the sentiment as positive, negative, or mixed. "
        "Watch for sarcasm, irony, hedged language, and backhanded compliments. "
        "State the classification first, then justify in one sentence."
    ),

    # ── Named Entity Recognition ──────────────────────────────────────
    "ner_easy": (
        "Extract all named entities from the text. "
        "Format: person=Name; org=Organization; location=Place; date=Date. "
        "Only include entity types present in the text."
    ),
    "ner_hard": (
        "Extract and label ALL named entities by type (person, organization, location, date). "
        "Handle ambiguous names by context (e.g., 'Amazon' as org vs location, 'Jordan' as person vs country). "
        "Format: person=Name1,Name2; org=Org1,Org2; location=Place1,Place2; date=Date1. "
        "Separate multiple entities of the same type with commas."
    ),

    # ── Factual Knowledge ─────────────────────────────────────────────
    "factual_easy": "Answer concisely and accurately in one or two sentences.",
    "factual_hard": (
        "Answer concisely within the word limit specified in the question. "
        "Include a concrete, real-world example as requested."
    ),

    # ── Text Summarization ────────────────────────────────────────────
    "summary_easy": "Summarize as instructed. Be concise and capture the key information.",
    "summary_hard": (
        "Follow ALL formatting constraints EXACTLY: sentence count, word limits per item, "
        "bullet point count, and any specific numbers/facts that must appear. "
        "Count your words carefully."
    ),

    # ── Logical Reasoning ─────────────────────────────────────────────
    "logic_easy": (
        "Solve the logic puzzle step by step. "
        "State the final answer clearly on the last line."
    ),
    "logic_hard": (
        "Solve this constraint puzzle carefully and systematically. "
        "List all constraints, then work through them one by one. "
        "Verify your answer satisfies ALL constraints before responding. "
        "State the final answer clearly on the last line."
    ),

    # ── Code Debugging ────────────────────────────────────────────────
    "code_debug_easy": (
        "Identify the bug in the code. Explain what's wrong in one concise sentence."
    ),
    "code_debug_hard": (
        "Identify the bug, explain what goes wrong and WHY (including the underlying mechanism), "
        "and propose a fix if asked. Be concise but thorough."
    ),

    # ── Code Generation ───────────────────────────────────────────────
    "code_gen": (
        "Write a correct, clean Python function. "
        "Output ONLY the function code. No explanations, no examples, no markdown formatting, no test cases."
    ),

    # ── Math (fallback when deterministic fails) ──────────────────────
    "math": (
        "Solve this math problem step by step. "
        "Give ONLY the final numerical answer on the last line, nothing else."
    ),
}
