"""New and fast-growing GitHub repos in the niche, via the GitHub search API.

For each keyword in intel.github_keywords: repos created in the last
WINDOW_DAYS days, most stars first. Speed is stars per day since creation, so a
week-old repo with 2,000 stars ranks above a month-old one with 3,000.

Off unless intel.sources.github is true. GITHUB_TOKEN is optional: without it
the search API allows 10 calls a minute, which MAX_KEYWORDS stays under.
"""
from __future__ import annotations

import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import env, get, http_json, load_profile, write_result  # noqa: E402

SOURCE = "github"
API = "https://api.github.com/search/repositories"
WINDOW_DAYS = 30
NEW_DAYS = 7
PER_KEYWORD = 10
MAX_KEYWORDS = 5
KEEP = 25


def main() -> None:
    profile = load_profile()
    if get(profile, "intel.sources.github", False) is not True:
        write_result(SOURCE, "off", [], "switched off in profile (intel.sources.github)")
        return
    keywords = [k for k in get(profile, "intel.github_keywords", []) if isinstance(k, str) and k.strip()]
    if not keywords:
        write_result(SOURCE, "off", [], "no keywords in profile (intel.github_keywords)")
        return
    keywords = keywords[:MAX_KEYWORDS]
    token = env("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=WINDOW_DAYS)).strftime("%Y-%m-%d")
    repos: dict[str, dict] = {}
    errors = []
    for kw in keywords:
        q = f"{kw} created:>={since}"
        url = f"{API}?{urllib.parse.urlencode({'q': q, 'sort': 'stars', 'order': 'desc', 'per_page': PER_KEYWORD})}"
        try:
            data = http_json(url, headers=headers)
        except Exception as e:
            msg = str(e)
            errors.append(f"{kw}: {(msg.replace(token, '***') if token else msg)[:80]}")
            continue
        for r in data.get("items", []):
            name = r.get("full_name")
            if not name or name in repos:
                continue
            created = datetime.strptime(r["created_at"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
            age_days = max((now - created).total_seconds() / 86400, 1.0)
            stars = int(r.get("stargazers_count") or 0)
            repos[name] = {
                "repo": name,
                "url": r.get("html_url") or f"https://github.com/{name}",
                "description": (r.get("description") or "")[:240],
                "stars": stars,
                "language": r.get("language") or "",
                "created": r["created_at"][:10],
                "age_days": round(age_days, 1),
                "stars_per_day": round(stars / age_days, 1),
                "bucket": "new_7d" if age_days <= NEW_DAYS else "new_30d",
                "keyword": kw,
            }
    items = sorted(repos.values(), key=lambda r: r["stars_per_day"], reverse=True)[:KEEP]
    status = "error" if len(errors) == len(keywords) else ("stale" if errors else "ok")
    write_result(SOURCE, status, items, "; ".join(errors))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except Exception as e:
        write_result(SOURCE, "error", [], str(e)[:200])
    sys.exit(0)
