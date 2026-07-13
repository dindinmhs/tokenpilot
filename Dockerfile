# ═══════════════════════════════════════════════════════════════════
#  TokenPilot — Dockerfile
#  Single-stage build: Ollama official + Python
#  Target platform: linux/amd64
# ═══════════════════════════════════════════════════════════════════

FROM ollama/ollama:latest

# Install Python 3, pip, and curl
RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 python3-pip curl && \
    rm -rf /var/lib/apt/lists/*

# Pre-download the Qwen 2.5 3B model during build
RUN nohup bash -c "ollama serve &" && \
    sleep 5 && \
    ollama pull qwen2.5:3b && \
    sleep 2

# Set up Python environment
WORKDIR /app
COPY requirements.txt /app/
# Use --break-system-packages if needed for Debian based pip installs
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt || pip3 install --no-cache-dir -r requirements.txt

# Copy agent source code
COPY main.py /app/
COPY router.py /app/
COPY models.py /app/
COPY solvers.py /app/
COPY prompts.py /app/

# Copy entrypoint
COPY entrypoint.sh /app/
RUN chmod +x /app/entrypoint.sh

# Create I/O directories
RUN mkdir -p /input /output

# Environment defaults (overridden by harness at runtime)
ENV OLLAMA_MODEL=qwen2.5:3b
ENV OLLAMA_BASE_URL=http://localhost:11434

ENTRYPOINT ["/app/entrypoint.sh"]
