import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from scripts.query_semantic_scholar import fetch_paper_details, search_paper


@pytest.mark.integration
def test_attention_is_all_you_need_found():
    if not os.getenv("S2_API_KEY"):
        pytest.skip("Set S2_API_KEY to run Semantic Scholar integration tests.")

    title = "Attention Is All You Need"
    match = search_paper(title)
    assert match is not None
    assert match.get("paperId")

    details = fetch_paper_details(match["paperId"])
    assert details is not None
    assert details.get("title")
    assert details.get("authors")
    assert details.get("abstract") is not None
