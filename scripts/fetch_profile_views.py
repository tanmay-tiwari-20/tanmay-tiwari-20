#!/usr/bin/env python3
"""Save the current Komarev view total for the generated hero image."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from fetch_contributions import write_json_atomic


ROOT = Path(__file__).resolve().parents[1]
COUNTER_URL = "https://komarev.com/ghpvc/?"
VIEWS_PATH = ROOT / "data" / "profile-views.json"
SVG = "{http://www.w3.org/2000/svg}"
BADGE_LABEL = "Profile views"


def load_profile_views(path: Path, username: str) -> int | None:
    if not path.exists():
        return None
    snapshot = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(snapshot, dict):
        raise ValueError("Invalid profile views snapshot")
    views = snapshot.get("views")
    if snapshot.get("username") != username or type(views) is not int or not 0 <= views < 2**63:
        raise ValueError("Invalid profile views snapshot")
    return views


def fetch_profile_views(username: str) -> int:
    url = COUNTER_URL + urlencode({"username": username, "style": "flat-square", "label": BADGE_LABEL})
    # Komarev counts GitHub Camo requests. This ordinary request only reads the total.
    request = Request(url, headers={"Accept": "image/svg+xml", "User-Agent": "github-profile-card-refresh/1.0"})
    with urlopen(request, timeout=20) as response:
        if response.headers.get_content_type() != "image/svg+xml":
            raise ValueError("Komarev returned an unexpected content type")
        body = response.read(32_769)
    if len(body) > 32_768:
        raise ValueError("Komarev badge is unexpectedly large")
    badge = ET.fromstring(body)
    if badge.tag != SVG + "svg":
        raise ValueError("Komarev returned an unexpected document")
    labels = {text.text for text in badge.iter(SVG + "text") if text.text}
    values = {value for value in labels if re.fullmatch(r"[0-9]{1,3}(,[0-9]{3}){0,6}", value)}
    if len(values) != 1 or labels != {BADGE_LABEL, *values}:
        raise ValueError("Komarev badge did not contain a profile views total")
    views = int(values.pop().replace(",", ""))
    if views >= 2**63:
        raise ValueError("Komarev profile views total is out of range")
    return views


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=ROOT / "data" / "profile.json")
    parser.add_argument("--output", type=Path, default=VIEWS_PATH)
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    username = profile["username"]
    views = fetch_profile_views(username)
    write_json_atomic(args.output, {"username": username, "views": views})
    print(f"Saved {views:,} profile views for {username}.")


if __name__ == "__main__":
    main()
