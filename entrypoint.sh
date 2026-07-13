#!/bin/bash
set -e

echo "╔══════════════════════════════════════════════════╗"
echo "║         TokenPilot — Starting Agent              ║"
echo "╚══════════════════════════════════════════════════╝"

# ── Start Ollama server in background ─────────────────────────────
echo "[*] Starting Ollama server..."
ollama serve &
OLLAMA_PID=$!

# ── Wait for Ollama to be ready ───────────────────────────────────
echo "[*] Waiting for Ollama to be ready..."
MAX_WAIT=30
WAITED=0
until curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; do
    sleep 1
    WAITED=$((WAITED + 1))
    if [ $WAITED -ge $MAX_WAIT ]; then
        echo "[!] Ollama did not start within ${MAX_WAIT}s, continuing without it..."
        break
    fi
done

if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "[✓] Ollama is ready"
    
    # Check if model is available
    if ollama list 2>/dev/null | grep -q "qwen2.5:3b"; then
        echo "[✓] Model qwen2.5:3b is loaded"
    else
        echo "[*] Model not found, pulling qwen2.5:3b..."
        ollama pull qwen2.5:3b 2>/dev/null || echo "[!] Failed to pull model"
    fi
else
    echo "[!] Ollama not available, running in API-only mode"
fi

# ── Run the main agent ────────────────────────────────────────────
echo "[*] Running TokenPilot agent..."
python3 /app/main.py
EXIT_CODE=$?

# ── Cleanup ───────────────────────────────────────────────────────
echo "[*] Shutting down Ollama..."
kill $OLLAMA_PID 2>/dev/null || true

echo "[*] TokenPilot finished with exit code: $EXIT_CODE"
exit $EXIT_CODE
