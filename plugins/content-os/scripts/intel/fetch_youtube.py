"""What is getting views in the niche this week, via the YouTube Data API v3.

Queries: intel.youtube_queries from the profile (up to MAX_FIXED), plus up to
ROTATING_MAX queries that memory.py saved from the last brief's hottest stories,
so the search follows the news instead of only the evergreen terms.

Signals per video:
  ratio   views / channel subs. A 20k-view video on a 40k-sub channel beats a
          100k-view video on a 2M-sub channel.
  vph     views per hour since publishing.
  rising  under RISING_MAX_AGE_H hours old and moving fast for its channel's
          size, before the ratio has had time to show.

Cost: 100 quota units per query plus about 1 per 50 videos and channels, of
the 10,000 units a key gets per day. Needs YOUTUBE_API_KEY.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import env, get, http_json, load_profile, state_dir, write_result  # noqa: E402

SOURCE = "youtube"
API = "https://www.googleapis.com/youtube/v3"
MAX_FIXED = 6
ROTATING_MAX = 2
ROTATING_FRESH_DAYS = 2
RISING_MAX_AGE_H = 48
DAYS_BACK = 7
PER_QUERY = 15


class ApiError(Exception):
    pass


def call(path: str, params: dict, key: str) -> dict:
    url = f"{API}/{path}?{urllib.parse.urlencode({**params, 'key': key})}"
    try:
        return http_json(url)
    except urllib.error.HTTPError as e:
        reason = ""
        try:
            body = json.loads(e.read().decode("utf-8", "replace"))
            reason = body["error"]["errors"][0].get("reason", "") or body["error"].get("message", "")
        except Exception:
            pass
        raise ApiError(f"HTTP {e.code} {reason}".strip()) from None


def rotating_queries(fixed: list[str]) -> list[str]:
    try:
        state = json.loads((state_dir() / "intel.json").read_text(encoding="utf-8"))
        yq = state.get("yt_queries") or {}
        age = (datetime.now().date() - datetime.strptime(yq["date"], "%Y-%m-%d").date()).days
        if age > ROTATING_FRESH_DAYS:
            return []
        lower = {q.lower() for q in fixed}
        return [q for q in yq.get("queries", []) if q.lower() not in lower][:ROTATING_MAX]
    except Exception:
        return []


def is_rising(age_h: float, vph: float, subs: int) -> bool:
    if age_h > RISING_MAX_AGE_H:
        return False
    # a day at this pace would reach 10% of the channel's subs, or 1,500 views an hour outright
    return vph >= 1500 or (subs > 0 and vph * 24 / subs >= 0.10)


def run(profile: dict, key: str) -> None:
    fixed = [q for q in get(profile, "intel.youtube_queries", []) if isinstance(q, str) and q.strip()][:MAX_FIXED]
    if not fixed:
        write_result(SOURCE, "off", [], "no queries in profile (intel.youtube_queries)")
        return
    queries = fixed + rotating_queries(fixed)
    exclude = [t.lower() for t in get(profile, "niche.exclude_terms", [])]
    own_channel = get(profile, "creator.youtube_channel_id", "")
    now = datetime.now(timezone.utc)
    after = (now - timedelta(days=DAYS_BACK)).strftime("%Y-%m-%dT%H:%M:%SZ")

    found: dict[str, str] = {}  # video id -> the query that found it
    for q in queries:
        data = call("search", {"part": "id", "q": q, "type": "video", "order": "viewCount",
                               "publishedAfter": after, "maxResults": PER_QUERY}, key)
        for it in data.get("items", []):
            found.setdefault(it["id"]["videoId"], q)
    if not found:
        write_result(SOURCE, "ok", [], "no videos this week for: " + ", ".join(queries))
        return

    ids, videos = list(found), []
    for i in range(0, len(ids), 50):
        videos += call("videos", {"part": "snippet,statistics", "id": ",".join(ids[i:i + 50])}, key).get("items", [])
    channel_ids = sorted({v["snippet"]["channelId"] for v in videos})
    subs: dict[str, int] = {}
    for i in range(0, len(channel_ids), 50):
        for c in call("channels", {"part": "statistics", "id": ",".join(channel_ids[i:i + 50])}, key).get("items", []):
            subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0) or 0)

    items = []
    for v in videos:
        sn, st = v["snippet"], v.get("statistics", {})
        if sn["channelId"] == own_channel or any(t in sn["title"].lower() for t in exclude):
            continue
        views = int(st.get("viewCount", 0) or 0)
        ch_subs = subs.get(sn["channelId"], 0)
        pub = datetime.strptime(sn["publishedAt"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        age_h = max((now - pub).total_seconds() / 3600, 1.0)
        vph = views / age_h
        items.append({
            "title": sn["title"],
            "channel": sn["channelTitle"],
            "channel_id": sn["channelId"],
            "channel_subs": ch_subs,
            "published": sn["publishedAt"][:10],
            "views": views,
            "ratio": round(views / ch_subs, 2) if ch_subs else None,
            "url": f"https://www.youtube.com/watch?v={v['id']}",
            "query": found.get(v["id"], ""),
            "age_h": round(age_h, 1),
            "vph": round(vph),
            "rising": is_rising(age_h, vph, ch_subs),
        })
    # keep the top 15 by views, the top 10 by ratio (channels of 1,000+ subs)
    # and the top 5 rising by views per hour
    by_views = sorted(items, key=lambda i: i["views"], reverse=True)[:15]
    outliers = sorted((i for i in items if i["channel_subs"] >= 1000 and i["ratio"]),
                      key=lambda i: i["ratio"], reverse=True)[:10]
    rising = sorted((i for i in items if i["rising"]), key=lambda i: i["vph"], reverse=True)[:5]
    outlier_urls = {i["url"] for i in outliers}
    seen, merged = set(), []
    for i in by_views + outliers + rising:
        if i["url"] not in seen:
            seen.add(i["url"])
            merged.append({**i, "outlier": i["url"] in outlier_urls})
    write_result(SOURCE, "ok", merged, "queries: " + ", ".join(queries))


def main() -> None:
    profile = load_profile()
    if get(profile, "intel.sources.youtube", True) is False:
        write_result(SOURCE, "off", [], "switched off in profile (intel.sources.youtube)")
        return
    key = env("YOUTUBE_API_KEY")
    if not key:
        write_result(SOURCE, "off", [], "no YOUTUBE_API_KEY: add it to ~/.content-os/.env (see /content-os:setup)")
        return
    try:
        run(profile, key)
    except Exception as e:
        write_result(SOURCE, "error", [], str(e).replace(key, "***")[:200])


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except Exception as e:
        write_result(SOURCE, "error", [], str(e)[:200])
    sys.exit(0)
