"""
Check that every evidence quote in the question set appears verbatim in its parsed filing
"""

import json
import sys
import unicodedata
from pathlib import Path

from waferline.config import PARSED_DIR
from waferline.ingest.parse import QUOTE_MAP

GOLDEN_SET = Path(__file__).parent / "golden_set.jsonl"
CATEGORIES = {"single_hop", "two_hop", "three_hop", "aggregation", "out_of_scope"}


def clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(QUOTE_MAP)
    return " ".join(text.split())


def main() -> None:
    problems = []
    seen_categories = set()
    rows = [json.loads(line) for line in GOLDEN_SET.read_text().splitlines() if line.strip()]
    for row in rows:
        seen_categories.add(row["category"])
        if row["category"] not in CATEGORIES:
            problems.append(f"{row['id']}: unknown category {row['category']!r}")
        for evidence in row["evidence"]:
            parsed_path = PARSED_DIR / f"{evidence['doc_id']}.json"
            if not parsed_path.exists():
                problems.append(f"{row['id']}: no parsed file for {evidence['doc_id']}")
                continue
            sections = json.loads(parsed_path.read_text())["sections"]
            if not any(clean(evidence["quote"]) in text for text in sections.values()):
                problems.append(f"{row['id']}: quote not found in {evidence['doc_id']}: {evidence['quote'][:60]!r}")
    missing = CATEGORIES - seen_categories
    print(f"{len(rows)} questions; categories missing: {sorted(missing) or 'none'}")
    for problem in problems:
        print("  " + problem)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
