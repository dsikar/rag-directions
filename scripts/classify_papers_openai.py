import argparse
import json
import os
import sys
import time
from typing import Any, Dict, Iterable, List, Optional

import yaml
from openai import OpenAI


PROMPT = """You are classifying research papers into two short labels.

Task:
Given a paper title and abstract, return a JSON object with:
- problem_focus: 2-3 words max (ideally 2)
- solution_type: 2-3 words max (ideally 2)

Constraints:
- Use concise noun phrases.
- Do not include punctuation beyond spaces.
- Do not include quotes.
- Output ONLY valid JSON with exactly two keys: problem_focus and solution_type.
"""


def iter_records(data: Any) -> Iterable[Dict[str, Any]]:
    if data is None:
        return []
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if "results" in data and isinstance(data["results"], list):
            return data["results"]
        if "iclr_2026_papers" in data and isinstance(data["iclr_2026_papers"], list):
            records = []
            for paper in data["iclr_2026_papers"]:
                if isinstance(paper, dict):
                    refs = paper.get("references")
                    if isinstance(refs, list):
                        records.extend(refs)
            if records:
                return records
        return [data]
    return []


def load_yaml_records(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for doc in yaml.safe_load_all(f):
            records.extend(iter_records(doc))
    return records


def normalize_label(label: str) -> str:
    words = label.strip().split()
    return " ".join(words[:3])


def call_openai(client: OpenAI, model: str, title: str, abstract: str) -> Dict[str, str]:
    user_content = f"Title: {title}\nAbstract: {abstract}"
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
    )
    content = resp.choices[0].message.content or ""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        cleaned = content.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].startswith("```"):
                cleaned = "\n".join(lines[1:-1]).strip()
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e2:
            raise ValueError(f"Model returned non-JSON: {content}") from e2

    problem_focus = normalize_label(str(data.get("problem_focus", "")).strip())
    solution_type = normalize_label(str(data.get("solution_type", "")).strip())
    usage = getattr(resp, "usage", None)
    return {
        "problem_focus": problem_focus,
        "solution_type": solution_type,
        "usage": usage.model_dump() if usage else {},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="data/search_results_all.yaml",
        help="YAML input file",
    )
    parser.add_argument(
        "--output",
        default="data/paper_classifications.jsonl",
        help="JSONL output file",
    )
    parser.add_argument(
        "--provider",
        default="openai",
        choices=["openai", "xai", "gemini", "anthropic"],
        help="Model provider to use",
    )
    parser.add_argument("--model", default=None)
    parser.add_argument("--sleep", type=float, default=0.2)
    parser.add_argument("--max", type=int, default=0, help="Max records to process (0=all)")
    parser.add_argument("--verbose", action="store_true", help="Log each classification")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not call the API or write outputs; just print selected items",
    )
    parser.add_argument("--stats", action="store_true", help="Print filter stats and exit")
    parser.add_argument(
        "--log-file",
        default="reports/classify_papers_openai.log",
        help="Log file for verbose output",
    )
    args = parser.parse_args()

    records = load_yaml_records(args.input)

    years = {2023, 2024, 2025}
    existing = set()
    if os.path.exists(args.output):
        with open(args.output, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    item = json.loads(line)
                    existing.add((item.get("paperId"), item.get("year")))
                except json.JSONDecodeError:
                    continue

    def iter_eligible(records_iter):
        for rec in records_iter:
            year = rec.get("year")
            if isinstance(year, str) and year.isdigit():
                year = int(year)
            if year not in years:
                continue
            if rec.get("paper_type") != "REFERENCED":
                continue
            title = (rec.get("title") or "").strip()
            abstract = (rec.get("abstract") or "").strip()
            paper_id = rec.get("paperId") or rec.get("paper_id") or rec.get("id")
            if not title or not abstract or not paper_id:
                continue
            if title.lower() == "null" or abstract.lower() == "null":
                continue
            yield paper_id, year, title, abstract

    if args.stats:
        total = 0
        dedupe_ids = set()
        processed_ids = set()
        for paper_id, year, _title, _abstract in iter_eligible(records):
            total += 1
            dedupe_ids.add(paper_id)
            if (paper_id, year) in existing:
                processed_ids.add(paper_id)
        deduped = len(dedupe_ids)
        processed_count = len(processed_ids)
        remaining = max(deduped - processed_count, 0)
        print(f"Eligible records: {total}")
        print(f"After dedupe (paperId): {deduped}")
        print(f"Already processed: {processed_count}")
        print(f"Remaining: {remaining}")
        return 0

    client = None
    if args.provider == "openai":
        model = args.model or "gpt-4o-mini"
        if not args.dry_run:
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("OPENAI_API_KEY is not set.", file=sys.stderr)
                return 2
            client = OpenAI(api_key=api_key)
    elif args.provider == "xai":
        model = args.model or "grok-4-1-fast-reasoning"
        if not args.dry_run:
            api_key = os.getenv("XAI_API_KEY")
            if not api_key:
                print("XAI_API_KEY is not set.", file=sys.stderr)
                return 2
            base_url = os.getenv("XAI_BASE_URL", "https://api.x.ai/v1")
            client = OpenAI(api_key=api_key, base_url=base_url)
    elif args.provider == "gemini":
        model = args.model or "gemini-2.5-flash-lite"
        if not args.dry_run:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print("GEMINI_API_KEY is not set.", file=sys.stderr)
                return 2
            base_url = os.getenv(
                "GEMINI_BASE_URL",
                "https://generativelanguage.googleapis.com/v1beta/openai/",
            )
            client = OpenAI(api_key=api_key, base_url=base_url)
    else:
        model = args.model or "claude-3-5-haiku-20241022"
        if not args.dry_run:
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                print("ANTHROPIC_API_KEY is not set.", file=sys.stderr)
                return 2
            base_url = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1/")
            client = OpenAI(api_key=api_key, base_url=base_url)

    processed = 0
    selected = 0
    seen_ids = set()
    if args.verbose and args.log_file:
        os.makedirs(os.path.dirname(args.log_file), exist_ok=True)
    out_fh = None if args.dry_run else open(args.output, "a", encoding="utf-8")
    log_fh = open(args.log_file, "a", encoding="utf-8") if args.verbose else None
    with out_fh or open(os.devnull, "w") as out:
        for paper_id, year, title, abstract in iter_eligible(records):
            if paper_id in seen_ids:
                continue
            seen_ids.add(paper_id)
            if (paper_id, year) in existing:
                continue
            selected += 1

            if args.dry_run:
                line = f"paperId={paper_id} | year={year} | title={title}"
                print(line)
                if log_fh:
                    log_fh.write(line + "\n")
                    log_fh.flush()
            else:
                start = time.time()
                labels = call_openai(client, model, title, abstract)
                elapsed = time.time() - start
                if args.verbose:
                    log_line = (
                        f"paperId={paper_id} | title={title} | "
                        f"problem_focus={labels['problem_focus']} | "
                        f"solution_type={labels['solution_type']} | "
                        f"elapsed_s={elapsed:.2f} | usage={labels.get('usage', {})}"
                    )
                    print(log_line)
                    if log_fh:
                        log_fh.write(log_line + "\n")
                        log_fh.flush()
                out.write(
                    json.dumps(
                        {
                            "paperId": paper_id,
                            "year": year,
                            "problem_focus": labels["problem_focus"],
                            "solution_type": labels["solution_type"],
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                out.flush()
            processed += 1
            if args.max and processed >= args.max:
                break
            time.sleep(args.sleep)
        if log_fh:
            log_fh.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
