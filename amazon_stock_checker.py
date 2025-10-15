"""Amazon.pl Product Availability Checker.

This script fetches Amazon.pl product pages and records their availability
status (e.g. "In Stock", "Out of Stock", etc.).  It was written with
beginners in mind, so it contains plenty of comments explaining what is
happening at each step.

Usage examples
--------------
1. Check the URLs listed in a text file (one per line) and write a CSV file::

       python amazon_stock_checker.py --input urls.txt --output results.csv --format csv

2. Check a few URLs given directly on the command line and get JSON output::

       python amazon_stock_checker.py --url https://www.amazon.pl/dp/... \
           --url https://www.amazon.pl/dp/... --format json

The script respects Amazon by setting an appropriate ``User-Agent`` header and
waiting a random amount of time between requests.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Iterable, List, Optional

import requests
from lxml import html


# ---------------------------------------------------------------------------
# Configuration helpers
# ---------------------------------------------------------------------------

# A short list of realistic browser user agents.  Picking one at random for
# each request helps avoid being flagged as a bot.
USER_AGENTS: List[str] = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_5) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/16.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:117.0) Gecko/20100101 Firefox/117.0",
]

# Default timeout (seconds) for HTTP requests.  If Amazon does not respond
# within this window we treat the request as failed.
REQUEST_TIMEOUT = 20


@dataclass
class ProductResult:
    """Structured result representing a single product check."""

    url: str
    status: str
    title: Optional[str] = None
    availability: Optional[str] = None
    last_checked: str = datetime.utcnow().isoformat(timespec="seconds")
    http_status: Optional[int] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert the dataclass to a plain dictionary for JSON/CSV output."""

        return asdict(self)


# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------

def load_urls_from_file(path: Path) -> List[str]:
    """Read URLs from ``path`` (one per line), ignoring empty/commented lines."""

    urls: List[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cleaned = line.strip()
        # Allow comments that start with "#" so users can temporarily disable
        # certain links without deleting them.
        if cleaned and not cleaned.startswith("#"):
            urls.append(cleaned)
    return urls


# ---------------------------------------------------------------------------
# Core scraping logic
# ---------------------------------------------------------------------------

def build_session() -> requests.Session:
    """Create a configured :class:`requests.Session` for repeated use."""

    session = requests.Session()
    # Amazon often redirects HTTP to HTTPS; allowing redirects keeps things
    # simple.  ``Session`` will reuse the TCP connection for better performance
    # when checking many URLs.
    session.max_redirects = 5
    return session


def fetch_product_page(session: requests.Session, url: str) -> requests.Response:
    """Fetch the product page while applying headers and timeout."""

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7",
    }
    response = session.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
    return response


def parse_availability(document: html.HtmlElement) -> Optional[str]:
    """Extract availability text from the parsed HTML document."""

    # Amazon keeps availability in a few possible locations.  We look through
    # the common ones and return the first non-empty value.
    xpaths = [
        "//div[@id='availability']//span/text()",
        "//span[@id='availability']/text()",
        "//div[contains(@class, 'availability')]/span/text()",
        "//span[contains(@class, 'a-color-price')]/text()",
    ]
    for xpath in xpaths:
        candidates = [text.strip() for text in document.xpath(xpath)]
        for candidate in candidates:
            if candidate:
                return candidate
    return None


def parse_title(document: html.HtmlElement) -> Optional[str]:
    """Extract the product title if available."""

    candidates = document.xpath("//span[@id='productTitle']/text()")
    for candidate in candidates:
        cleaned = candidate.strip()
        if cleaned:
            return cleaned
    return None


def check_single_product(session: requests.Session, url: str) -> ProductResult:
    """Fetch and parse a single product page, returning a :class:`ProductResult`."""

    try:
        response = fetch_product_page(session, url)
    except requests.RequestException as exc:  # network, timeout, DNS, etc.
        return ProductResult(
            url=url,
            status="error",
            error=str(exc),
        )

    result = ProductResult(
        url=url,
        status="success" if response.ok else "http_error",
        http_status=response.status_code,
    )

    if not response.ok:
        result.error = f"HTTP {response.status_code}"
        return result

    document = html.fromstring(response.content)
    result.title = parse_title(document)
    availability = parse_availability(document)
    if availability:
        result.availability = availability
    else:
        # We did not find an availability string.  Return a helpful note so the
        # user knows to check manually.
        result.availability = "Unknown"
        result.error = "Could not determine availability automatically"
    return result


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------

def write_results_csv(results: Iterable[ProductResult], output_path: Path) -> None:
    """Write product results to ``output_path`` in CSV format."""

    rows = [result.to_dict() for result in results]
    if not rows:
        return

    fieldnames = list(rows[0].keys())
    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_results_json(results: Iterable[ProductResult], output_path: Path) -> None:
    """Write product results to ``output_path`` in JSON format."""

    data = [result.to_dict() for result in results]
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def parse_arguments(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Define and parse supported command-line arguments."""

    parser = argparse.ArgumentParser(
        description="Check availability for Amazon.pl product URLs.",
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Path to a text file containing one Amazon URL per line.",
    )
    parser.add_argument(
        "--url",
        action="append",
        default=[],
        help="Amazon URL to check (can be supplied multiple times).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("availability_results.csv"),
        help="Where to store the results (defaults to 'availability_results.csv').",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "json"),
        default="csv",
        help="Output format (CSV or JSON).",
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=1.5,
        help="Minimum delay (seconds) between requests.",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=3.5,
        help="Maximum delay (seconds) between requests.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only show which URLs would be checked without making requests.",
    )

    args = parser.parse_args(argv)

    if args.input and not args.input.exists():
        parser.error(f"Input file not found: {args.input}")

    if args.input:
        args.url.extend(load_urls_from_file(args.input))

    if not args.url:
        parser.error("No URLs provided. Use --input or --url.")

    if args.min_delay < 0 or args.max_delay < 0:
        parser.error("Delays must be non-negative numbers.")
    if args.min_delay > args.max_delay:
        parser.error("--min-delay cannot be greater than --max-delay.")

    return args


# ---------------------------------------------------------------------------
# Main execution flow
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    args = parse_arguments(argv)

    if args.dry_run:
        print("Dry run: the following URLs would be checked:")
        for url in args.url:
            print(f" - {url}")
        return 0

    session = build_session()
    results: List[ProductResult] = []

    for index, url in enumerate(args.url, start=1):
        print(f"Checking {index}/{len(args.url)}: {url}")
        result = check_single_product(session, url)
        results.append(result)

        # Respectful delay between requests.  Randomizing the wait time makes
        # the traffic appear more human-like.
        sleep_time = random.uniform(args.min_delay, args.max_delay)
        print(f" Waiting {sleep_time:.2f} seconds before the next request...")
        time.sleep(sleep_time)

    if args.format == "csv":
        write_results_csv(results, args.output)
    else:
        write_results_json(results, args.output)

    print(f"Saved {len(results)} results to {args.output} ({args.format.upper()}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
