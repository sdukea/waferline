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