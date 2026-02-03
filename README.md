# RAG Directions — Classification Pipeline Status

## Motivation
We reviewed all 72 RAG papers accepted at ICLR 2026 and used the Semantic Scholar API to collect the titles and abstracts of their referenced papers. We then classified referenced papers from 2023, 2024, and 2025 by **Problem Focus** and **Solution Type** to identify emerging patterns in the recent RAG literature.

## Scope and Status
This repository now includes a multi‑provider classification pipeline that labels referenced papers by **Problem Focus** and **Solution Type** (2–3 words each).

Current status (as of 2026‑02‑03):
- OpenAI run completed (gpt‑4o‑mini).
- Gemini run completed (gemini‑2.5‑flash‑lite via OpenAI‑compatible endpoint).
- Anthropic run in progress (claude‑3‑5‑haiku‑20241022 via OpenAI‑compatible endpoint).
- xAI run in progress (grok‑4‑1‑fast‑reasoning via OpenAI‑compatible endpoint).

## What Has Been Done
- Built a single script to classify referenced papers from `data/search_results_all.yaml` using multiple providers.
- Filters applied:
  - Year in {2023, 2024, 2025}
  - `paper_type: REFERENCED`
  - Non‑empty title/abstract and not the literal string `"null"`
  - Deduped by `paperId`
- Outputs stored as JSONL with fields: `paperId`, `year`, `problem_focus`, `solution_type`.
- Verbose logging enabled to show title, labels, latency, and token usage (where available).
- Added stats mode to report eligible/deduped/processed/remaining counts.

## Key Files
- Script: `scripts/classify_papers_openai.py`
- Input: `data/search_results_all.yaml`
- Outputs (examples):
  - `data/paper_classifications.jsonl` (OpenAI)
  - `data/paper_classifications_gemini-2.5-flash-lite.jsonl`
  - `data/paper_classifications_grok-4-1-fast-reasoning.jsonl`
  - `data/paper_classifications_claude-3-5-haiku-20241022.jsonl`
- Logs (examples):
  - `reports/classify_papers_openai.log`
  - `reports/classify_papers_gemini-2.5-flash-lite.log`
  - `reports/classify_papers_grok-4-1-fast-reasoning.log`
  - `reports/classify_papers_claude-3-5-haiku-20241022.log`

## JSONL Output Example
```
{"paperId":"a38a3460a68c50270548977e66162e92f195334c","year":2025,"problem_focus":"LLM memory","solution_type":"multi-agent system"}
{"paperId":"80a0548be8c857421aaf0602c6d83d3ef934a251","year":2025,"problem_focus":"long context","solution_type":"memory agent"}
{"paperId":"6c5f3dd82ee674d929a8eb4b256ca2045e02ae60","year":2025,"problem_focus":"long-horizon reasoning","solution_type":"memory reasoning"}
```

## How to Run (Reference)
Common flags:
- `--provider`: openai | xai | gemini | anthropic
- `--model`: provider model name
- `--verbose`: log per‑paper classifications
- `--output`: JSONL output path
- `--log-file`: log output path
- `--stats`: show eligible/deduped/processed/remaining counts

Example commands:

OpenAI:
```
export OPENAI_API_KEY=YOUR_KEY
python scripts/classify_papers_openai.py --provider openai --model gpt-4o-mini --verbose \
  --output data/paper_classifications.jsonl \
  --log-file reports/classify_papers_openai.log
```

Gemini (OpenAI‑compatible endpoint):
```
export GEMINI_API_KEY=YOUR_KEY
python scripts/classify_papers_openai.py --provider gemini --model gemini-2.5-flash-lite --verbose \
  --output data/paper_classifications_gemini-2.5-flash-lite.jsonl \
  --log-file reports/classify_papers_gemini-2.5-flash-lite.log
```

xAI:
```
export XAI_API_KEY=YOUR_KEY
python scripts/classify_papers_openai.py --provider xai --model grok-4-1-fast-reasoning --verbose \
  --output data/paper_classifications_grok-4-1-fast-reasoning.jsonl \
  --log-file reports/classify_papers_grok-4-1-fast-reasoning.log
```

Anthropic (OpenAI‑compatible endpoint):
```
export ANTHROPIC_API_KEY=YOUR_KEY
python scripts/classify_papers_openai.py --provider anthropic --model claude-3-5-haiku-20241022 --verbose \
  --output data/paper_classifications_claude-3-5-haiku-20241022.jsonl \
  --log-file reports/classify_papers_claude-3-5-haiku-20241022.log
```

Stats commands (per output file):
```
python scripts/classify_papers_openai.py --stats \
  --output data/paper_classifications.jsonl

python scripts/classify_papers_openai.py --stats \
  --output data/paper_classifications_gemini-2.5-flash-lite.jsonl

python scripts/classify_papers_openai.py --stats \
  --output data/paper_classifications_grok-4-1-fast-reasoning.jsonl

python scripts/classify_papers_openai.py --stats \
  --output data/paper_classifications_claude-3-5-haiku-20241022.jsonl
```

## Next Steps
1) Let the in‑progress Anthropic and xAI runs finish.
2) Use `--stats` to confirm remaining items are zero for each output file.
3) Aggregate or compare labels across providers (agreement metrics). Possible matching rules:
   - Option A: token overlap (case‑folded, punctuation‑stripped) on either label.
   - Option B: fuzzy similarity (e.g., SequenceMatcher ≥ 0.8) on either label.
4) Back up JSONL outputs and logs.
