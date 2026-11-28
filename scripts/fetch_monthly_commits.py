#!/usr/bin/env python3
"""Refresh monthly public commit counts from GitHub's commit search."""

from __future__ import annotations

import argparse
from calendar import monthrange
from datetime import date, datetime
from pathlib import Path
import time
from urllib.parse import urlencode

from fetch_contributions import write_json_atomic
from fetch_repository_metrics import GitHubClient, INDIA, ROOT, USERNAME, valid_username


SOURCE = "GitHub Search API: public commits by GitHub author and author date"
COMMITS_PATH = ROOT / "data" / "monthly-commits.json"


def month_windows(as_of: date) -> list[tuple[date, date]]:
    """The 12 calendar months ending with the current month in India."""
    last_month = as_of.year * 12 + as_of.month - 1
    windows = []
    for index in range(last_month - 11, last_month + 1):
        year, zero_based_month = divmod(index, 12)
        month = zero_based_month + 1
        start = date(year, month, 1)
        end = min(date(year, month, monthrange(year, month)[1]), as_of)
        windows.append((start, end))
    return windows


def fetch_months(client: GitHubClient, username: str, as_of: date) -> dict:
    valid_username(username)
    months = []
    for start, end in month_windows(as_of):
        span = f"{start}T00:00:00+05:30..{end}T23:59:59+05:30"
        query = f"author:{username} is:public author-date:{span}"
        # total_count describes the query result, so we do not page through commits.
        path = "/search/commits?" + urlencode({"q": query, "per_page": 1})
        month = start.strftime("%Y-%m")
        for attempt in range(3):
            result = client.get_json(path)
            if result.get("incomplete_results") is not True or attempt == 2:
                break
            time.sleep(2 ** (attempt + 1))
        count = result.get("total_count")
        if result.get("incomplete_results") is not False or type(count) is not int or count < 0:
            raise ValueError(f"GitHub did not return a complete commit count for {month}")
        months.append({"month": month, "count": count})
    return {"username": username, "as_of": as_of.isoformat(), "source": SOURCE, "months": months}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default=USERNAME)
    parser.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(INDIA).date())
    parser.add_argument("--output", type=Path, default=COMMITS_PATH)
    args = parser.parse_args()
    payload = fetch_months(GitHubClient(), args.username, args.as_of)
    write_json_atomic(args.output, payload)
    print(f"Saved 12 monthly public commit counts through {args.as_of}.")


if __name__ == "__main__":
    main()
