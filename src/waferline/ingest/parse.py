"""
Turn raw EDGAR HTML into clean text (Business and Risk Factors)
"""

"""Turn raw EDGAR HTML into clean text, split into the Business and Risk Factors sections."""

import json
import re

import unicodedata
# Fixing unusual characters

import warnings
# Hide 1 warning

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
# BeautifulSoup; reading HTML

from waferline.config import PARSED_DIR, RAW_DIR

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

MIN_SECTION_CHARS = 5000
# Section < 5000 characters -> wrong

SECTION_SPECS = {
    "10-K": {
        "business": (r"item\s+1\.", r"item\s+1a\."),
        "risk_factors": (r"item\s+1a\.", r"item\s+1b\.|item\s+1c\.|item\s+2\."),
    },
    "20-F": {
        "business": (r"item\s+4\.", r"item\s+4a\."),
        "risk_factors": (r"risk factors$", r"item\s+4\."),
    },
}



def html_to_lines(html: bytes) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    # Python can now tell HTML tags from words

    for hidden in soup.find_all("ix:header"):
        hidden.decompose()

    """
    Say:
    <p>  NVIDIA’s chips  </p>
    <p> </p>
    <p>Made by TSMC</p>
    """

    text = soup.get_text(separator="\n")
    """
    Text is now:
      NVIDIA’s chips  

    Made by TSMC
    """

    text = unicodedata.normalize("NFKC", text).translate(QUOTE_MAP)
    return [line.strip() for line in text.splitlines() if line.strip()]

def heading_positions(lines: list[str], pattern: str) -> list[int]:
    regex = re.compile(pattern, re.IGNORECASE)
    return [i for i, line in enumerate(lines) if regex.match(line)]

def extract_section(lines: list[str], start_pattern: str, end_pattern: str) -> str:
    starts = heading_positions(lines, start_pattern)
    ends = heading_positions(lines, end_pattern)
    best = (0, 0)

    for start in starts:
        following = [end for end in ends if end > start]
        if not following:
            continue
        end = following[0]
        if end - start > best[1] - best[0]:
            best = (start, end)
    section_lines = lines[best[0] + 1 : best[1]]

    return " ".join(" ".join(section_lines).split())


def parse_filing(doc_id: str) -> dict:
    meta = json.loads((RAW_DIR / f"{doc_id}.meta.json").read_text())
    lines = html_to_lines((RAW_DIR / f"{doc_id}.html").read_bytes())
    sections = {}

    for name, (start_pattern, end_pattern) in SECTION_SPECS[meta["form"]].items():
        text = extract_section(lines, start_pattern, end_pattern)
        if len(text) < MIN_SECTION_CHARS:
            raise ValueError(f"{doc_id}: section {name!r} is only {len(text)} chars; check the headings")
        sections[name] = text
        
    return {
        "doc_id": doc_id,
        "company": meta["company"],
        "form": meta["form"],
        "fiscal_year": meta["fiscal_year"],
        "source_url": meta["source_url"],
        "sections": sections,
    }


def main() -> None:
    PARSED_DIR.mkdir(parents=True, exist_ok=True)
    for html_path in sorted(RAW_DIR.glob("*.html")):
        doc_id = html_path.stem
        parsed = parse_filing(doc_id)
        (PARSED_DIR / f"{doc_id}.json").write_text(json.dumps(parsed, indent=2, ensure_ascii=False))
        sizes = ", ".join(f"{name}={len(text):,}" for name, text in parsed["sections"].items())
        print(f"parsed {doc_id}: {sizes}")


if __name__ == "__main__":
    main()
