"""Freshness check: has a newer monthly dump appeared than the one the Atlas is built from?

Compares two dates:

1. **The Atlas's month** -- `__content_version__` in docs/VERSION, which
   `make process` stamps from the dump it built from (e.g. "2026-11-01").
2. **The newest complete dump** on dumps.wikimedia.org's
   mediawiki_content_current/sawikisource/, found with the same
   `pipeline.fetch.find_latest_export` that `make refresh-dump` uses. "Complete"
   means SHA256SUMS exists in that month's directory, so a month whose
   generation has started but not finished does not count yet -- this check
   fires when the dump is actually downloadable, not when its folder appears.

Exit codes (any non-zero turns the GitHub Actions run red, which is the
notification):

- 0: the two dates match -- the Atlas is current.
- 1: they differ -- normally a newer dump is out and the monthly update
  sequence (see CLAUDE.md) is due.
- 2: no complete export could be found or the site could not be reached --
  reported separately so it is not mistaken for "update due".

Run standalone (`python -m pipeline.check_dump_freshness`) or via
`make check-dump`. `.github/workflows/dump-watch.yml` runs it daily.
Needs only `requests` and network access; it downloads nothing but the
small SHA256SUMS files and never touches data/ or docs/.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import requests

from pipeline.fetch import DATASET, WIKI_ID, find_latest_export

VERSION_FILE = Path(__file__).resolve().parent.parent / "docs" / "VERSION"
LISTING_URL = f"https://dumps.wikimedia.org/other/{DATASET}/{WIKI_ID}/"


def read_content_version(path: Path = VERSION_FILE) -> str:
    """Returns docs/VERSION's __content_version__, e.g. "2026-11-01"."""
    match = re.search(
        r'^__content_version__\s*=\s*"([^"]*)"',
        path.read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    if not match:
        raise ValueError(f"{path} has no __content_version__ line")
    return match.group(1)


def _report(message: str, level: str) -> None:
    """Prints the result, and also shows it in the GitHub Actions UI when run there.

    `level` is "notice" or "error": GitHub renders `::error::` lines as an
    annotation on the run page, and the step summary is the box at the top
    of the run, so the reason is visible without opening the logs.
    """
    print(f"::{level}::{message}" if os.environ.get("GITHUB_ACTIONS") else message)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(message + "\n")


def main() -> int:
    atlas_date = read_content_version()

    try:
        # 6 months back is ample: the endpoint keeps a ~3-month rolling window.
        export = find_latest_export(max_months_back=6)
    except requests.RequestException as exc:
        _report(f"Could not reach dumps.wikimedia.org: {exc}", "error")
        return 2
    if export is None:
        _report(
            f"No complete export found in the last 6 months at {LISTING_URL} "
            f"(Atlas is at {atlas_date}). Has the URL layout changed?",
            "error",
        )
        return 2

    if export.date == atlas_date:
        _report(f"Atlas is current: built from the {atlas_date} dump, the newest complete one.", "notice")
        return 0

    if export.date > atlas_date:  # ISO dates compare correctly as strings
        _report(
            f"New dump available: {export.date} (Atlas is built from {atlas_date}). "
            f"Time for the monthly update. {LISTING_URL}",
            "error",
        )
    else:
        _report(
            f"Atlas ({atlas_date}) is newer than the newest complete dump ({export.date}); "
            f"was that month's export withdrawn? {LISTING_URL}",
            "error",
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
