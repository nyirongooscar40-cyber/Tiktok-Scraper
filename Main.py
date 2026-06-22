"""
main.py
-------
Entry point. Runs: scrape -> analyze -> export to Excel.

Usage:
    python main.py
    python main.py --output custom_report.xlsx
"""

import argparse
import asyncio
import logging

from scraper import run_scrape
from analysis import analyze_all
from export import export_to_excel, default_output_path

log = logging.getLogger("main")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


def main():
    parser = argparse.ArgumentParser(description="Scrape TikTok accounts and produce an Excel report.")
    parser.add_argument("--output", default=None, help="Path for the output .xlsx file")
    args = parser.parse_args()

    log.info("Starting scrape...")
    scraped = asyncio.run(run_scrape())

    if not scraped:
        log.error("No data was scraped successfully. Check config/ms_token.txt and config/accounts.yaml.")
        return

    log.info(f"Scraped {len(scraped)} account(s). Running analysis...")
    analyzed = analyze_all(scraped)

    output_path = args.output or default_output_path()
    log.info(f"Writing report to {output_path}...")
    export_to_excel(analyzed, output_path)
    log.info("Done.")


if __name__ == "__main__":
    main()
