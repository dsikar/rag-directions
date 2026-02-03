
import csv
import json
import os
import time
from difflib import SequenceMatcher

import requests

BASE_URL = "https://api.semanticscholar.org/graph/v1"
API_KEY = os.getenv("S2_API_KEY")


def _normalize_title(title):
    return " ".join(title.lower().split())


def _request_json(url, params=None, max_retries=4, backoff_base=1.5):
    headers = {}
    if API_KEY:
        headers["x-api-key"] = API_KEY

    for attempt in range(max_retries):
        try:
            response = requests.get(url, params=params, headers=headers, timeout=20)
            if response.status_code in (429, 500, 502, 503, 504):
                raise requests.exceptions.HTTPError(
                    f"HTTP {response.status_code}", response=response
                )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise
            sleep_for = (backoff_base ** attempt) + 0.5
            print(f"Request failed ({e}); retrying in {sleep_for:.1f}s...")
            time.sleep(sleep_for)


def search_paper(title):
    """
    Searches for a paper on Semantic Scholar by title and returns the best match.
    """
    url = f"{BASE_URL}/paper/search"
    params = {
        "query": title,
        "fields": "title,year,venue,paperId",
        "limit": 10,
    }
    data = _request_json(url, params=params)
    results = data.get("data", [])
    if not results:
        return None

    normalized_title = _normalize_title(title)
    exact_matches = [
        r for r in results if _normalize_title(r.get("title", "")) == normalized_title
    ]
    if exact_matches:
        return exact_matches[0]

    def score(r):
        return SequenceMatcher(
            None, normalized_title, _normalize_title(r.get("title", ""))
        ).ratio()

    return max(results, key=score)


def fetch_paper_details(paper_id, max_references=1000):
    url = f"{BASE_URL}/paper/{paper_id}"
    params = {
        "fields": "title,authors,abstract,url",
    }
    paper = _request_json(url, params=params)

    references = []
    offset = 0
    limit = 100
    while True:
        if max_references is not None and len(references) >= max_references:
            break
        ref_url = f"{BASE_URL}/paper/{paper_id}/references"
        ref_params = {
            "fields": "title,paperId,doi,url",
            "offset": offset,
            "limit": limit,
        }
        ref_data = _request_json(ref_url, params=ref_params)
        items = ref_data.get("data", [])
        for item in items:
            cited = item.get("citedPaper") or {}
            references.append(
                {
                    "title": cited.get("title"),
                    "paperId": cited.get("paperId"),
                    "doi": cited.get("doi"),
                    "url": cited.get("url"),
                }
            )
            if max_references is not None and len(references) >= max_references:
                break
        next_offset = ref_data.get("next")
        if next_offset is None or not items:
            break
        offset = next_offset

    paper["references"] = references
    return paper

def main():
    """
    Main function to process the CSV and generate output files.
    """
    input_csv_path = 'data/lierature_review_iclr(Sheet1).csv'
    output_json_path = 'ICLR-2026-RAG-accepted-paper-references.json'
    output_csv_path = 'ICLR-2026-RAG-accepted-paper-references.csv'

    results = []
    csv_results = [['Title', 'Found']]

    with open(input_csv_path, "r", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
        title_idx = None
        for i, col in enumerate(header):
            if col and "title" in col.lower():
                title_idx = i
                break
        if title_idx is None:
            raise ValueError("No Title column found in CSV header.")
        for row in reader:
            if not row:
                continue
            if title_idx >= len(row):
                continue
            title = row[title_idx].strip()
            if not title:
                continue

            print(f"Processing: {title}")
            try:
                match = search_paper(title)
            except requests.exceptions.RequestException as e:
                print(f"Error searching for '{title}': {e}")
                match = None

            if match and match.get("paperId"):
                try:
                    paper_data = fetch_paper_details(match["paperId"])
                except requests.exceptions.RequestException as e:
                    print(f"Error fetching details for '{title}': {e}")
                    paper_data = None
            else:
                paper_data = None

            if paper_data:
                results.append({
                    "title": title,
                    "found": True,
                    "paperId": paper_data.get('paperId'),
                    "url": paper_data.get('url'),
                    "authors": [author['name'] for author in paper_data.get('authors', [])],
                    "abstract": paper_data.get('abstract'),
                    "references": paper_data.get('references', [])
                })
                csv_results.append([title, 'YES'])
            else:
                results.append({
                    "title": title,
                    "found": False,
                    "paperId": None,
                    "url": None,
                    "authors": [],
                    "abstract": "",
                    "references": []
                })
                csv_results.append([title, 'NO'])

            # Respect rate limits for anonymous requests
            time.sleep(1.0 if not API_KEY else 0.2)

    # Write JSON output
    with open(output_json_path, 'w') as f:
        json.dump(results, f, indent=4)

    # Write CSV output
    with open(output_csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(csv_results)

    print("Processing complete.")

if __name__ == '__main__':
    main()
