"""
Project wide settings
1. where data lives
2. which filings Waferline ingests
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PARSED_DIR = DATA_DIR / "parsed"
CHUNKS_DIR = DATA_DIR / "chunks"
CACHE_DIR = DATA_DIR / "cache"
EXTRACTED_DIR = DATA_DIR / "extracted"
RESOLVED_DIR = DATA_DIR / "resolved"

@dataclass(frozen=True)
class Company:
    prefix: str
    name: str
    cik: int
    form: str

COMPANIES = [
    Company("nvda", "NVIDIA", 1045810, "10-K"),
    Company("amd", "AMD", 2488, "10-K"),
    Company("tsm", "TSMC", 1046179, "20-F"),
    Company("intc", "Intel", 50863, "10-K"),
    Company("qcom", "Qualcomm", 804328, "10-K"),
    Company("avgo", "Broadcom", 1730168, "10-K"),
    Company("mu", "Micron", 723125, "10-K"),
    Company("amat", "Applied Materials", 6951, "10-K"),
    Company("lrcx", "Lam Research", 707549, "10-K"),
    Company("asml", "ASML", 937966, "20-F"),
]

THIN_SLICE = {"nvda", "amd", "tsm"}

def active_companies() -> list[Company]:
    if os.environ.get('WAFERLINE_ALL') == '1':
        return COMPANIES
    return [c for c in COMPANIES if c.prefix in THIN_SLICE]