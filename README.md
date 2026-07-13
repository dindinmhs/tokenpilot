# 🚀 TokenPilot — Smart AI Agent Router

> **AMD Hackathon — Track 1: General-Purpose AI Agent**
> Maximize accuracy, minimize API tokens.

TokenPilot is a hybrid AI routing system that intelligently dispatches tasks between **local models** (Ollama Qwen 2.5 3B) and **cloud APIs** (Fireworks AI) to achieve maximum accuracy with minimum token usage.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     TokenPilot Agent                         │
│                                                             │
│  ┌──────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │  Input    │───▶│   Router     │───▶│    Solvers       │  │
│  │  Parser   │    │  (Classify)  │    │                  │  │
│  └──────────┘    └──────┬───────┘    │  ┌────────────┐  │  │
│                         │            │  │ Deterministic│  │  │
│                    ┌────┴────┐       │  │ (Math)      │  │  │
│                    │         │       │  └────────────┘  │  │
│                    ▼         ▼       │  ┌────────────┐  │  │
│              ┌─────────┐ ┌──────┐   │  │ Local LLM  │  │  │
│              │  Local   │ │ API  │   │  │ (Qwen 3B)  │  │  │
│              │  (0 tok) │ │      │   │  └────────────┘  │  │
│              └─────────┘ └──────┘   │  ┌────────────┐  │  │
│                                     │  │ Fireworks   │  │  │
│                                     │  │ API         │  │  │
│                                     │  └────────────┘  │  │
│                                     └──────────────────┘  │
│                                                             │
│  ┌──────────┐                                               │
│  │  Output   │◀── results.json                              │
│  │  Writer   │                                               │
│  └──────────┘                                               │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Strategy

### Three-Tier Routing

| Tier | Engine | Token Cost | Used For |
|------|--------|-----------|----------|
| ⚡ **Deterministic** | Python compute | 0 | Math problems (arithmetic, discount/tax, pipes, investments) |
| 🏠 **Local** | Ollama Qwen 2.5 3B | 0 | Sentiment, NER, factual (easy), logic (easy), summaries, code debug (easy) |
| ☁️ **API** | Fireworks AI | Varies | Code generation, hard logic, hard code debugging |

### Category Routing Table

| Category | Easy → | Hard → |
|----------|--------|--------|
| 🔢 Math Reasoning | ⚡ Deterministic | ⚡ Deterministic |
| 😊 Sentiment | 🏠 Local | 🏠 Local |
| 🏷️ NER | 🏠 Local | 🏠 Local |
| 📚 Factual Knowledge | 🏠 Local | 🏠 Local |
| 📝 Summarization | 🏠 Local | 🏠 Local |
| 🧩 Logical Reasoning | 🏠 Local | ☁️ API (minimax-m3) |
| 🐛 Code Debugging | 🏠 Local | ☁️ API (kimi-k2p7-code) |
| 💻 Code Generation | ☁️ API (kimi-k2p7-code) | ☁️ API (kimi-k2p7-code) |

### Token Optimization Techniques

1. **Deterministic Math** — Parse math problems and compute with Python (zero tokens)
2. **Minimal System Prompts** — Under 50 tokens per prompt
3. **Constrained Output** — Category-specific `max_tokens` limits
4. **Local-First Routing** — Only escalate to API when necessary
5. **Concurrent Processing** — API calls run in parallel while local runs sequentially

---

## 🚀 Quick Start

### Local Development

```bash
# 1. Clone and enter the project
cd tokenpilot

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env with your API key

# 4. Start Ollama (optional, for local inference)
ollama serve &
ollama pull qwen2.5:3b

# 5. Create input
mkdir -p input output
cp queries_raw.json input/tasks.json

# 6. Run the agent
python main.py
# Results → output/results.json
```

### Docker Build & Run

```bash
# Build for linux/amd64 (required for submission)
docker build --platform linux/amd64 -t tokenpilot .

# Run with environment variables
docker run --rm \
  -v $(pwd)/input:/input \
  -v $(pwd)/output:/output \
  -e FIREWORKS_API_KEY="your-key-here" \
  -e FIREWORKS_BASE_URL="https://api.fireworks.ai/inference/v1" \
  -e ALLOWED_MODELS="accounts/fireworks/models/minimax-m3,accounts/fireworks/models/kimi-k2p7-code" \
  tokenpilot
```

### Demo UI

```bash
# Start the demo server
cd demo
python server.py

# Open http://localhost:5000 in your browser
```

---

## 📁 Project Structure

```
tokenpilot/
├── main.py           # Entry point — reads tasks, orchestrates, writes results
├── router.py         # Task classifier — detects category + difficulty
├── models.py         # Model clients — Ollama (local) + Fireworks (API)
├── solvers.py        # Category solvers — deterministic math, LLM dispatch
├── prompts.py        # Optimized system prompts per category
├── requirements.txt  # Python dependencies
├── Dockerfile        # Multi-stage build with Ollama + Qwen 2.5 3B
├── entrypoint.sh     # Docker entrypoint script
├── .env.example      # Example environment variables
├── queries_raw.json  # Sample evaluation data
├── demo/
│   ├── index.html    # Demo UI — glassmorphism dark theme
│   ├── style.css     # Premium styles with animations
│   ├── app.js        # Frontend logic + client-side classification
│   └── server.py     # Flask backend for live processing
└── README.md         # This file
```

---

## 📊 Input/Output Format

### Input (`/input/tasks.json`)
```json
[
  { "task_id": "t1", "prompt": "What is the capital of France?" },
  { "task_id": "t2", "prompt": "What is 42 + 58?" }
]
```

### Output (`/output/results.json`)
```json
[
  { "task_id": "t1", "answer": "The capital of France is Paris..." },
  { "task_id": "t2", "answer": "100" }
]
```

---

## ⚙️ Environment Variables

| Variable | Description |
|----------|-------------|
| `FIREWORKS_API_KEY` | API key (injected by harness) |
| `FIREWORKS_BASE_URL` | Base URL for API calls (injected by harness) |
| `ALLOWED_MODELS` | Comma-separated model IDs (injected by harness) |
| `OLLAMA_MODEL` | Local model name (default: `qwen2.5:3b`) |
| `OLLAMA_BASE_URL` | Ollama server URL (default: `http://localhost:11434`) |

---

## 🏆 Scoring Strategy

1. **Accuracy Gate** — Pass the LLM-Judge accuracy threshold by using strong models for hard tasks and deterministic computation for math
2. **Token Efficiency** — Minimize API tokens by routing ~70% of tasks to local/deterministic solvers
3. **Reliability** — Fallback chains ensure every task gets answered even if primary solver fails

---

## 📄 License

Built for AMD Hackathon — Track 1: General-Purpose AI Agent
