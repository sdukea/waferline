"""
Find and download annual filings from SEC and cache them onto disk
"""

import json
import os
import time

import httpx

from waferline.config import RAW_DIR, Company, active_companies

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
# the endpoint returns one JSON document per company listing its filings
# {cik:010d} pads the integer with zeros to 10 digits, because we need CIK0001045810, not CIK1045810

"""
The idea:

SUBMISSIONS_URL.format(cik=1045810)
→ "https://data.sec.gov/submissions/CIK0001045810.json"
"""

ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{document}"

REQUEST_PAUSE_S = 0.15
# well-kept under SEC's limit of 10 requests per second

def make_client() -> httpx.Client:
    user_agent = os.environ.get('SEC_USER_AGENT')
    if not user_agent:
        raise RuntimeError("SEC_USER_AGENT is not set. Copy .env.example to .env and fill it in.")
    
    return httpx.Client(headers={"User-Agent": user_agent}, timeout=30.0, follow_redirects=True)

def latest_filing(client: httpx.Client, cik: int, form: str) -> dict:
    response = client.get(SUBMISSIONS_URL.format(cik=cik))
    response.raise_for_status()
    data = response.json()
    recent = data['filings']['recent']

    rows = zip(
        recent['form'],
        recent['accessionNumber'],
        recent['primaryDocument'],
        recent['filingDate'],
        recent['reportDate']
    )
    # filings.recent is a columnar; zip() turns the column back into rows
    

    for row_form, accession, document, filing_date, report_date in rows:
        if row_form == form:
            return {
                "company": data['name'],
                "cik": cik,
                "form": form,
                "accession": accession,
                "primary_doc": document,
                "filing_date": filing_date,
                "report_date": report_date,
                "fiscal_year": int(report_date[:4])
            }

    raise LookupError(f"No {form} found for CIK {cik}")