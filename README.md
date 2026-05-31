# AI PR Review

AI-powered Pull Request code review tool with Vue.js frontend + FastAPI backend.

## Features

- Input GitHub PR URL, auto-fetch changes and analyze
- Multi-skill review: Security Audit / Performance / General Review / Code Optimize
- Multi-provider: OpenAI / DeepSeek / GLM / Anthropic / Ollama
- SSE streaming real-time analysis progress
- Optimized code suggestions with before/after diff view
- Static rule engine for fast deterministic checks

## Quick Start

```bash
# Install deps (once)
python -m venv .venv
.venv\Scripts\pip install -r backend\requirements.txt
cd frontend && npm install

# Launch
.\start.ps1
```

Open http://localhost:3000

## Architecture

```
backend/  → FastAPI  + SSE streaming pipeline + Skills plugin system (YAML)
frontend/ → Vue 3    + Vite + SSE EventSource
```
