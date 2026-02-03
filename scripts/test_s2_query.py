"""
Test script for s2_query.py
Run this to test title, abstract, and references retrieval functionality.
"""
from s2_query import search_paper_by_title, fetch_paper_references


def test_search_paper():
    """Test searching for papers by title."""
    print("Testing Semantic Scholar paper search...\n")

    test_cases = [
        "Attention Is All You Need",
        "BERT: Pre-training of Deep Bidirectional Transformers",
        "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
    ]

    for title in test_cases:
        print(f"Searching for: '{title}'")
        result = search_paper_by_title(title)

        if result:
            print(f"  ✓ Found: {result.get('title')}")
            print(f"    Paper ID: {result.get('paperId')}")
            print(f"    Year: {result.get('year')}")
            abstract = result.get('abstract')
            if abstract:
                print(f"    Abstract: {abstract[:150]}...")
            else:
                print(f"    Abstract: Not available")

            # Fetch references
            paper_id = result.get('paperId')
            if paper_id:
                references = fetch_paper_references(paper_id)
                print(f"    References: {len(references)} total (showing first 3):")
                for i, ref in enumerate(references[:3], 1):
                    print(f"      {i}. {ref.get('title')} ({ref.get('year', 'N/A')})")
        else:
            print(f"  ✗ Not found")
        print()


if __name__ == "__main__":
    test_search_paper()
