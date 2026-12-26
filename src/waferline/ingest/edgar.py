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

"""
The idea:

Archives/edgar/data/
└── 1045810/                      ← NVIDIA's folder
    └── 000104581026000021/       ← the folder for this one filing
        └── nvda-20260125.htm     ← the report
"""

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
                "primary_document": document,
                "filing_date": filing_date,
                "report_date": report_date,
                "fiscal_year": int(report_date[:4])
            }

    raise LookupError(f"No {form} found for CIK {cik}")

def make_doc_id(prefix: str, form: str, fiscal_year: int) -> str:
    return f"{prefix}-{form.lower().replace('-', '')}-{fiscal_year}"
    # example: tsm-20f-2025

def download(client: httpx.Client, company: Company) -> str:
    existing = sorted(RAW_DIR.glob(f"{company.prefix}-*.html"))
    """
    - RAW_DIR.glob() - looks into the RAW_DIR
    - sorted() - puts the matches in alphabetical order
    - -*.html - a wildcard (any text can go at the place of '*')
    """
    if existing:
        print(f"skip {existing[-1].stem} (already downloaded)")
        return existing[-1].stem

    filing = latest_filing(client, company.cik, company.form)
    time.sleep(REQUEST_PAUSE_S)

    doc_id = make_doc_id(company.prefix, company.form, filing['fiscal_year'])
    html_path = RAW_DIR / f"{doc_id}.html"

    url = ARCHIVE_URL.format(
        cik=company.cik,
        accession=filing['accession'].replace("-", ""),
        document=filing['primary_document']
    )

    response = client.get(url)
    response.raise_for_status()
    time.sleep(REQUEST_PAUSE_S)
    # Get raw bytes

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    html_path.write_bytes(response.content)
    meta = {**filing, "doc_id": doc_id, "prefix": company.prefix, "source_url": url}
    (RAW_DIR / f"{doc_id}.meta.json").write_text(json.dumps(meta, indent=2))

    print(f"saved {doc_id} ({len(response.content) / 1e6:.1f} MB)")
    return doc_id

def main() -> None:
    with make_client() as client:
        for company in active_companies():
            download(client, company)

if __name__ == '__main__':
    main()

