# Scripted Workflow Prompt — ICLR 2026 RAG Metadata (Script Only)

You are an agent tasked to **write the Semantic Scholar API query script only** (no execution) to build paper metadata from a CSV in `data/`.

## Objective
Parse the CSV file in `data/` (first row is a header containing the string `Title`). For each subsequent row, treat the `Title` column as the paper title. For each title, search Semantic Scholar and collect **authors, abstract, and references**. Produce two outputs in the repo root.

## Required Outputs (Produced by the Script)
1) `ICLR-2026-RAG-accepted-paper-references.json`
   - One entry per input title, in input order.
   - Each entry must include:
     - `title` (string, original title)
     - `found` (boolean)
     - `paperId` or `doi` or `url` (whichever you used to resolve the paper)
     - `authors` (array of strings)
     - `abstract` (string)
     - `references` (array of objects with at least `title` and `paperId`/`doi` if available)
   - If not found: `found=false`, `authors=[]`, `abstract=""`, `references=[]`.

2) `ICLR-2026-RAG-accepted-paper-references.csv`
   - Two columns: `Title`, `Found`.
   - `Title` is copied verbatim from the CSV row.
   - `Found` is `YES` if found, otherwise `NO`.

## Script Requirements
Write a script (Python preferred) that:
- Reads the CSV in `data/`.
- Skips the header row (the row containing `Title`).
- Skips empty titles.
- For each title:
  - Queries Semantic Scholar’s API by title.
  - Chooses the best match by **exact title match** first; otherwise best similarity.
  - Fetches full metadata including authors, abstract, and references.
- Writes the JSON and CSV outputs exactly as specified.

## Execution Rules
- Do **not** execute the script.
- Do **not** do manual, one‑off lookups.
- The output must be fully reproducible from the script.
- Preserve input ordering.

## Matching Rules
- Prefer exact title matches (case‑insensitive).
- If multiple close matches exist, choose the best by title similarity; use venue/year if available.
- If no reliable match, mark as not found.

## Notes
- If API rate‑limits occur, implement retries with backoff.
- Keep logging minimal but sufficient to debug failures.
- The script should be placed in the repo (e.g., `scripts/`), but you decide the exact path.
