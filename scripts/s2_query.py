"""
Progressive Semantic Scholar query script.
Features: title, abstract, and references retrieval.
"""
import os
import requests
import subprocess
import json

BASE_URL = "https://api.semanticscholar.org/graph/v1"


def get_api_headers():
    """Get headers with API key if available."""
    headers = {}
    api_key = os.getenv("S2_API_KEY")
    if api_key:
        headers["x-api-key"] = api_key
    return headers


def search_paper_by_title(title):
    """
    Search for a paper by title on Semantic Scholar.
    Returns the first match with basic info.
    """
    url = f"{BASE_URL}/paper/search"
    params = {
        "query": title,
        "fields": "title,paperId,year,abstract",
        "limit": 1,
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=get_api_headers(),
            timeout=10
        )
        response.raise_for_status()
        data = response.json()

        results = data.get("data", [])
        if results:
            return results[0]
        return None

    except requests.exceptions.RequestException as e:
        print(f"Error searching for paper: {e}")
        return None


def get_paper_by_id(paper_id):
    """
    Get paper details by paper ID from Semantic Scholar.
    Returns paper info including title, abstract, year.
    """
    if not paper_id:
        print("Error: No paper ID provided")
        return None

    url = f"{BASE_URL}/paper/{paper_id}"
    params = {
        "fields": "title,paperId,year,abstract",
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=get_api_headers(),
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        return data

    except requests.exceptions.Timeout:
        print(f"Error fetching paper {paper_id}: Request timed out")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching paper {paper_id}: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error fetching paper {paper_id}: Invalid JSON - {e}")
        return None
    except Exception as e:
        print(f"Error fetching paper {paper_id}: {type(e).__name__}: {e}")
        return None


def fetch_paper_references(paper_id, max_references=None):
    """
    Fetch references for a given paper ID with pagination support.
    Returns a list of referenced papers.
    Uses wget to retrieve the content.
    """
    references = []

    if not paper_id:
        print("Error: No paper ID provided")
        return references

    url = f"{BASE_URL}/paper/{paper_id}/references"

    try:
        # Execute wget with just the URL
        result = subprocess.run(
            ["wget", "-q", "-O", "-", url],
            capture_output=True,
            text=True,
            check=True,
            timeout=10
        )

        if not result.stdout or result.stdout.strip() == "":
            print(f"Warning: Empty response for paper {paper_id}")
            return references

        data = json.loads(result.stdout)

        if data is None:
            print(f"Warning: No data returned for paper {paper_id}")
            return references

        items = data.get("data", [])
        if items is None:
            print(f"Warning: No items in data for paper {paper_id}")
            return references

        for item in items:
            cited_paper = item.get("citedPaper", {})
            if cited_paper:
                references.append({
                    "title": cited_paper.get("title"),
                    "paperId": cited_paper.get("paperId"),
                    "year": cited_paper.get("year"),
                })
                if max_references is not None and len(references) >= max_references:
                    break

    except subprocess.CalledProcessError as e:
        print(f"Error fetching references (wget failed): {e.stderr if e.stderr else str(e)}")
    except subprocess.TimeoutExpired:
        print(f"Error fetching references: Request timed out")
    except json.JSONDecodeError as e:
        print(f"Error fetching references: Invalid JSON response - {e}")
    except Exception as e:
        print(f"Error fetching references: {type(e).__name__}: {e}")

    return references

if __name__ == "__main__":
    # Simple test
    test_title = "Attention Is All You Need"
    result = search_paper_by_title(test_title)

    if result:
        print(f"Found paper:")
        print(f"  Title: {result.get('title')}")
        print(f"  Paper ID: {result.get('paperId')}")
        print(f"  Year: {result.get('year')}")
        print(f"  Abstract: {result.get('abstract', 'N/A')[:200]}...")

        print(f"\nFetching references...")
        references = fetch_paper_references(result.get('paperId'))
        print(f"  Found {len(references)} references (showing first 5):")
        for i, ref in enumerate(references[:5], 1):
            print(f"    {i}. {ref.get('title')} ({ref.get('year', 'N/A')})")
        # show all references
        for i, ref in enumerate(references, 1):
            print(f"    {i}. {ref.get('title')} ({ref.get('year', 'N/A')})")
    else:
        print("Paper not found")
