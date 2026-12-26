"""
Turn raw EDGAR HTML into clean text (Business and Risk Factors)
"""

"""Turn raw EDGAR HTML into clean text, split into the Business and Risk Factors sections."""

import json
import re
import unicodedata
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from waferline.config import PARSED_DIR, RAW_DIR

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def html_to_lines(html: bytes) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    for hidden in soup.find_all("ix:header"):
        hidden.decompose()

    text = soup.get_text(separator="\n")
    text = unicodedata.normalize("NFKC", text).translate(QUOTE_MAP)
    return [line.strip() for line in text.splitlines() if line.strip()]