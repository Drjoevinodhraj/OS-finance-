# FinLLMOpt Integration Guide

Integration of [peremartra/FinLLMOpt](https://github.com/peremartra/FinLLMOpt) — optimized Financial Large Language Models — into the AI Hedge Fund Orchestrator.

---

## Models Integrated

| Model | Parameters | Purpose | Source |
|-------|-----------|---------|--------|
| **FinChat-XS** | 360M | Financial conversational Q&A | [oopere/FinChat-XS](https://huggingface.co/oopere/FinChat-XS) |
| **Llama-FinSent-S** | ~740M (26% pruned from 1B) | Financial sentiment analysis | [oopere/Llama-FinSent-S](https://huggingface.co/oopere/Llama-FinSent-S) |

## Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────────────┐
│  Workflow Layer                              │
│  finllm-chat / finllm-sentiment /           │
│  finllm-analysis                             │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│  Agent Adapters (src/orchestrator/agents/)   │
│  finchat_agent()  ───→ FinChat-XS           │
│  finsent_agent()  ───→ Llama-FinSent-S      │
│  finllm_analyze_workflow() ───→ both        │
└──────────────┬──────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────┐
│  HuggingFace Transformers                   │
│  torch.float16 / device_map="auto"          │
│  LoRA adapters loaded via PEFT              │
└─────────────────────────────────────────────┘
```

## Files Created

| File | Purpose |
|------|---------|
| `src/orchestrator/agents/finllm.py` | Adapter functions wrapping model inference |
| `src/orchestrator/workflows/finllm.py` | Workflow definitions (3 workflows) |

## Workflows

### `finllm-chat`
Single-step workflow. Takes a financial question and returns a conversational answer.

```bash
curl -X POST http://localhost:8000/api/workflows/finllm-chat/run \
  -H 'Content-Type: application/json' \
  -d '{"extra_data":{"query":"What is the difference between stocks and bonds?"}}'
```

### `finllm-sentiment`
Single-step workflow. Analyzes financial text sentiment (positive/negative/neutral).

```bash
curl -X POST http://localhost:8000/api/workflows/finllm-sentiment/run \
  -H 'Content-Type: application/json' \
  -d '{"extra_data":{"text":"Apple reported record quarterly revenue of $120B, beating analyst estimates."}}'
```

### `finllm-analysis`
Two-step workflow combining chat + sentiment, then consolidating both results.

```bash
curl -X POST http://localhost:8000/api/workflows/finllm-analysis/run \
  -H 'Content-Type: application/json' \
  -d '{"extra_data":{"query":"How do interest rates affect bond prices?"}}'
```

## Adapter Functions

### `finchat_agent(input_data)`

- **Input**: `{"query": "..."}` or `{"question": "..."}`
- **Output**: `{"status", "model", "query", "response", "parameters"}`
- **Model**: FinChat-XS (360M), loaded via `AutoModelForCausalLM` with `torch.float16`
- **Generation**: temperature=0.7, top_p=0.9, max_new_tokens=256, repetition_penalty=1.2

### `finsent_agent(input_data)`

- **Input**: `{"text": "..."}` or `{"query": "..."}`
- **Output**: `{"status", "model", "text", "sentiment", "raw_output", "parameters"}`
- **Model**: Llama-FinSent-S (pruned 1B), loaded via `AutoModelForCausalLM` with `torch.float16`
- **Generation**: temperature=0.3, no sampling, max_new_tokens=32

### `finllm_analyze_workflow(input_data)`

- Combines both models: sentiment on first text + chat on query
- Returns: combined response dictionary

## Dependencies

The following packages were added to the environment:

```
transformers>=4.57.6
accelerate>=1.10.1
bitsandbytes>=0.42.0
peft>=0.17.1
torch>=2.8.0  (already present)
```

Models are downloaded from HuggingFace Hub on first inference (~720MB for FinChat-XS, ~1.5GB for Llama-FinSent-S). Cached in `~/.cache/huggingface/` after first load.

## Web UI

The 3 FinLLM workflows appear automatically in:
- **FastAPI**: `GET /api/workflows` → listed alongside all other workflows
- **Next.js frontend** (`http://localhost:3000`) → rendered as cards in the workflow grid

Run via:
1. Open dashboard → find FinLLM-Chat / FinLLM-Sentiment / FinLLM-Analysis card
2. Click "Run" → enter query/text in the "Extra Data" JSON field
3. Click "Run Workflow" → wait for model inference → view result

## CLI Usage

```bash
# Financial chat
python3 -m src.orchestrator.cli finllm-chat --data '{"query":"What is an ETF?"}'

# Sentiment analysis
python3 -m src.orchestrator.cli finllm-sentiment --data '{"text":"Bearish market outlook for Q3"}'

# Combined
python3 -m src.orchestrator.cli finllm-analysis --data '{"query":"Explain diversification"}'
```

## Performance Notes

- First run downloads model weights from HuggingFace Hub (slow, 30-120s depending on connection)
- Subsequent runs use cached weights (~1-2s inference)
- FinChat-XS runs on CPU/GPU — auto-detected via `device_map="auto"`
- Llama-FinSent-S uses `torch.float16` for memory efficiency

## Source Repository

The full FinLLMOpt source is cloned at `FinLLMOpt/` in the project root, containing:

```
FinLLMOpt/
├── FinChat-XS/
│   ├── 01_Finetuning_FinChat-XS.ipynb
│   ├── Finchat_Gradio_Interface.ipynb
│   └── README.md
├── Llama-FinSent-S/
│   └── ...
├── datasets/
└── README.md
```
