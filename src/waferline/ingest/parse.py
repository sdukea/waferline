"""
Turn raw EDGAR HTML into clean text (Business and Risk Factors)
"""

import json
import re
import unicodedata
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from waferline.config import PARSED_DIR, RAW_DIR

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

QUOTE_MAP = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

def html_to_lines(html: bytes) -> list[str]:
    pass