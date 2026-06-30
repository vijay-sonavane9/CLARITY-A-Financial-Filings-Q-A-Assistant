"""SEC EDGAR ingestion.

Fetches filings (10-K / 10-Q) from SEC EDGAR, extracts clean text from the
primary HTML document, and saves it to disk with metadata.

Design notes
------------
* The ingestion layer is *source-agnostic* in spirit: it produces a plain
  `Filing` record (text + metadata). Swapping in another source (e.g. Indian
  annual report PDFs) would only require a new fetcher that returns the same
  record shape.
* Supports BOTH a curated set of companies (config.DEFAULT_COMPANIES) and
  ON-DEMAND ingestion of any company by ticker, by resolving the ticker to a
  CIK via SEC's public company_tickers.json.

SEC EDGAR requires a descriptive User-Agent header and rate-limits to ~10
requests/second. We stay well under that.
"""

from __future__ import annotations

import json
import time
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

from app.config import settings, DEFAULT_COMPANIES


# SEC endpoints
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik10}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc_nodash}/{doc}"

# Be polite to SEC servers.
_REQUEST_DELAY_SEC = 0.2


@dataclass
class Filing:
    """A single parsed filing ready for chunking/embedding."""

    ticker: str
    company: str
    cik: str
    form: str            # "10-K" or "10-Q"
    filing_date: str     # YYYY-MM-DD
    accession: str
    source_url: str
    text: str

    def metadata(self) -> dict:
        """Metadata dict (everything except the heavy text body)."""
        d = asdict(self)
        d.pop("text")
        return d


def _headers() -> dict:
    settings.require_user_agent()
    return {"User-Agent": settings.sec_user_agent, "Accept-Encoding": "gzip, deflate"}


def _get(url: str) -> requests.Response:
    """GET with the required headers, basic retry, and politeness delay."""
    last_exc: Optional[Exception] = None
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=_headers(), timeout=30)
            resp.raise_for_status()
            time.sleep(_REQUEST_DELAY_SEC)
            return resp
        except requests.RequestException as exc:  # pragma: no cover - network
            last_exc = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_exc}")


def _pad_cik(cik: str | int) -> str:
    """Zero-pad a CIK to the 10-digit form SEC uses."""
    return str(int(str(cik).lstrip("0") or "0")).zfill(10)


# ---------------------------------------------------------------------------
# Ticker -> CIK resolution
# ---------------------------------------------------------------------------
_ticker_cache: dict[str, str] | None = None


def resolve_cik(ticker: str) -> tuple[str, str]:
    """Resolve a ticker symbol to (cik10, company_name).

    Checks the curated list first (fast, offline), then falls back to SEC's
    public ticker->CIK mapping for on-demand companies.
    """
    ticker = ticker.upper().strip()

    if ticker in DEFAULT_COMPANIES:
        info = DEFAULT_COMPANIES[ticker]
        return _pad_cik(info["cik"]), info["name"]

    global _ticker_cache
    if _ticker_cache is None:
        resp = _get(TICKERS_URL)
        raw = resp.json()
        # company_tickers.json is keyed by row index: {"0": {ticker, cik_str, title}}
        _ticker_cache = {}
        _name_cache: dict[str, str] = {}
        for row in raw.values():
            t = str(row["ticker"]).upper()
            _ticker_cache[t] = _pad_cik(row["cik_str"])
            _name_cache[t] = row["title"]
        resolve_cik._names = _name_cache  # type: ignore[attr-defined]

    if ticker not in _ticker_cache:
        raise ValueError(
            f"Ticker '{ticker}' not found on SEC EDGAR. "
            "Check the symbol (US-listed companies only)."
        )
    name = getattr(resolve_cik, "_names", {}).get(ticker, ticker)
    return _ticker_cache[ticker], name


# ---------------------------------------------------------------------------
# Filing discovery + download
# ---------------------------------------------------------------------------
def _find_latest_filing(cik10: str, form: str) -> dict:
    """Return metadata for the most recent filing of `form` for a CIK."""
    resp = _get(SUBMISSIONS_URL.format(cik10=cik10))
    data = resp.json()
    recent = data["filings"]["recent"]

    forms = recent["form"]
    accession_numbers = recent["accessionNumber"]
    primary_docs = recent["primaryDocument"]
    filing_dates = recent["filingDate"]

    for i, f in enumerate(forms):
        if f.upper() == form.upper():
            return {
                "accession": accession_numbers[i],
                "primary_document": primary_docs[i],
                "filing_date": filing_dates[i],
            }
    raise ValueError(f"No {form} filing found for CIK {cik10}.")


def _html_to_text(html: str) -> str:
    """Extract readable text from a filing's HTML document."""
    soup = BeautifulSoup(html, "lxml")

    # Drop non-content elements.
    for tag in soup(["script", "style", "head", "title", "meta", "link"]):
        tag.decompose()

    text = soup.get_text(separator="\n")

    # Normalise whitespace: collapse runs of blank lines and trailing spaces.
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    text = "\n".join(lines)
    # Collapse excessive spaces.
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text


def fetch_filing(ticker: str, form: str = "10-K") -> Filing:
    """Fetch + parse the latest `form` filing for `ticker`.

    Returns a Filing record. Does NOT write to disk (see save_filing).
    """
    cik10, company = resolve_cik(ticker)
    meta = _find_latest_filing(cik10, form)

    acc_nodash = meta["accession"].replace("-", "")
    cik_int = str(int(cik10))  # archive path uses non-padded CIK
    url = ARCHIVE_URL.format(
        cik=cik_int, acc_nodash=acc_nodash, doc=meta["primary_document"]
    )
    resp = _get(url)
    text = _html_to_text(resp.text)

    return Filing(
        ticker=ticker.upper(),
        company=company,
        cik=cik10,
        form=form.upper(),
        filing_date=meta["filing_date"],
        accession=meta["accession"],
        source_url=url,
        text=text,
    )


def save_filing(filing: Filing) -> Path:
    """Persist a filing's text + metadata to data/filings/."""
    base = settings.filings_path / f"{filing.ticker}_{filing.form}_{filing.filing_date}"
    base.with_suffix(".txt").write_text(filing.text, encoding="utf-8")
    base.with_suffix(".json").write_text(
        json.dumps(filing.metadata(), indent=2), encoding="utf-8"
    )
    return base.with_suffix(".txt")


def ingest_company(ticker: str, form: str = "10-K") -> Filing:
    """Fetch, parse, and save the latest filing for a ticker. Returns the Filing."""
    filing = fetch_filing(ticker, form)
    save_filing(filing)
    return filing


def ingest_default_companies(form: str = "10-K") -> list[Filing]:
    """Ingest all curated companies. Used to build the initial corpus."""
    results: list[Filing] = []
    for ticker in DEFAULT_COMPANIES:
        try:
            print(f"[ingest] {ticker} {form} ...")
            results.append(ingest_company(ticker, form))
        except Exception as exc:  # keep going on individual failures
            print(f"[ingest] FAILED {ticker}: {exc}")
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ingest SEC filings.")
    parser.add_argument("ticker", nargs="?", help="Ticker to ingest (e.g. AAPL).")
    parser.add_argument("--form", default="10-K", help="Filing form (default 10-K).")
    parser.add_argument(
        "--all", action="store_true", help="Ingest all curated companies."
    )
    args = parser.parse_args()

    if args.all:
        filings = ingest_default_companies(args.form)
        print(f"\nIngested {len(filings)} filings.")
    elif args.ticker:
        f = ingest_company(args.ticker, args.form)
        print(f"Saved {f.ticker} {f.form} ({f.filing_date}), {len(f.text):,} chars.")
    else:
        parser.error("Provide a ticker or use --all.")
