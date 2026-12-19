"""Hacker News stories about the creator's niche, via the Algolia API (no key).

Two pulls, both filtered to the niche:
  1. today's front page, kept only when a title matches a keyword
  2. stories from the last WINDOW_HOURS for each keyword, with MIN_POINTS or more

Keywords come from intel.hn_keywords, else niche.terms. Off unless
intel.sources.hn is true: most niches outside tech get little from HN.
"""
from __future__ import annotations

import re
import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import get, http_json, load_profile, write_result  # noqa: E402

SOURCE = "hn"
API = "https://hn.algolia.com/api/v1/search"
WINDOW_HOURS = 24
MIN_POINTS = 10
MAX_KEYWORDS = 8


def item(h: dict, bucket: str, keyword: str) -> dict:
    hn_url = f"https://news.ycombinator.com/item?id={h.get('objectID')}"
    return {
        "bucket": bucket,
        "title": h.get("title") or "",
        "url": h.get("url") or hn_url,
        "hn_url": hn_url,
        "points": h.get("points") or 0,
        "comments": h.get("num_comments") or 0,
        "created_at": h.get("created_at") or "",
        "keyword": keyword,
        "id": h.get("objectID"),
    }


def matches(keyword: str, text: str) -> str | None:
    kw = keyword.lower()
    if len(kw) <= 4:
        return kw if re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", text) else None
    return kw if kw in text else None


def main() -> None:
    profile = load_profile()
    if get(profile, "intel.sources.hn", False) is not True:
        write_result(SOURCE, "off", [], "switched off in profile (intel.sources.hn)")
        return
    keywords = get(profile, "intel.hn_keywords") or get(profile, "niche.terms", [])
    keywords = [k for k in keywords if isinstance(k, str) and k.strip()][:MAX_KEYWORDS]
    if not keywords:
        write_result(SOURCE, "off", [], "no keywords (intel.hn_keywords or niche.terms)")
        return
    items, errors, calls = [], [], 0
    seen: set = set()
    try:
        calls += 1
        for h in http_json(f"{API}?tags=front_page&hitsPerPage=30").get("hits", []):
            title = (h.get("title") or "").lower()
            kw = next((m for k in keywords if (m := matches(k, title))), None)
            if kw:
                seen.add(h.get("objectID"))
                items.append(item(h, "front_page", kw))
    except Exception as e:
        errors.append(f"front page: {str(e)[:80]}")
    cutoff = int(time.time()) - WINDOW_HOURS * 3600
    for kw in keywords:
        calls += 1
        try:
            url = (f"{API}?query={urllib.parse.quote(kw)}&tags=story&typoTolerance=false"
                   f"&numericFilters=created_at_i%3E{cutoff}&hitsPerPage=20")
            for h in http_json(url).get("hits", []):
                if h.get("objectID") in seen or (h.get("points") or 0) < MIN_POINTS:
                    continue
                if not matches(kw, (h.get("title") or "").lower()):  # Algolia also matches urls and loose spellings
                    continue
                seen.add(h.get("objectID"))
                items.append(item(h, "last_24h", kw))
        except Exception as e:
            errors.append(f"{kw}: {str(e)[:80]}")
    items.sort(key=lambda i: i["points"], reverse=True)
    status = "error" if len(errors) == calls else ("stale" if errors else "ok")
    write_result(SOURCE, status, items, "; ".join(errors))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except Exception as e:
        write_result(SOURCE, "error", [], str(e)[:200])
    sys.exit(0)
