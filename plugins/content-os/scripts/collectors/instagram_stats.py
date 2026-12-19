"""Numbers for the creator's own Instagram reels posted in the last 30 days.

  python collectors/instagram_stats.py    print what one run would append (writes nothing)

Reads through scripts/instagram.py (the one module that talks to Meta; see CONTRACTS.md, "Instagram"). When that
module or the token is missing, Instagram is simply off.

Per reel: the media fields (caption, permalink, like and comment counts, is_shared_to_feed), then its insights.
The insights are asked for in one batch; if Meta refuses the batch, each metric is asked for on its own, so one
metric Meta does not support for this reel loses only that metric. Skip rate is newer than the rest and always gets
its own call for the same reason.

  views, reach, likes, comments, shares, saved -> views, reach, likes, comments, shares, saves
  ig_reels_avg_watch_time (milliseconds)       -> avg_watch_s (seconds)
  reels_skip_rate (percent)                    -> skip_rate (share, 0 to 1)

kind is "trial" while the reel is not on the feed, "feed" once is_shared_to_feed is true or the posting ledger says
it was posted to the feed. collect(profile) never raises: it returns (status, snapshot lines, reason).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import common  # noqa: E402

LOOKBACK_DAYS = 30
MAX_PAGES = 6
MEDIA_FIELDS = "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count,is_shared_to_feed"
METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "ig_reels_avg_watch_time"]
EXTRA = ["reels_skip_rate"]
NAMES = {"views": "views", "reach": "reach", "likes": "likes", "comments": "comments", "shares": "shares", "saved": "saves"}
MEDIA_UNAVAILABLE = {2108006}   # "posted before the account became a business account": no metric will work


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(ts: str) -> datetime:
    ts = ts.replace("Z", "+00:00")
    if len(ts) > 5 and ts[-5] in "+-" and ts[-3] != ":":      # Meta writes +0000
        ts = ts[:-2] + ":" + ts[-2:]
    return datetime.fromisoformat(ts)


def _values(body: dict) -> dict:
    """{metric: number} from an /insights answer, whichever of Meta's two shapes it came in."""
    out = {}
    for entry in (body or {}).get("data", []) or []:
        total, values = entry.get("total_value"), entry.get("values") or []
        if isinstance(total, dict) and isinstance(total.get("value"), (int, float)):
            out[entry.get("name")] = total["value"]
        elif values and isinstance(values[0].get("value"), (int, float)):
            out[entry.get("name")] = values[0]["value"]
    return out


def _insights(ig, media_id: str, metrics: list[str]) -> dict:
    try:
        return _values(ig.call("GET", f"/{media_id}/insights", metric=",".join(metrics)))
    except ig.ApiError as e:
        if len(metrics) == 1 or getattr(e, "subcode", None) in MEDIA_UNAVAILABLE:
            return {}
    out = {}
    for m in metrics:                               # one refused metric must not lose the others
        try:
            out.update(_values(ig.call("GET", f"/{media_id}/insights", metric=m)))
        except ig.ApiError:
            continue
    return out


def _ledger_feed_ids() -> set[str]:
    """Ids (and permalinks) the posting ledger says went straight to the feed."""
    path = common.home() / "posts" / "ledger.jsonl"
    out = set()
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except Exception:
            continue
        if r.get("platform") == "instagram" and r.get("kind") == "feed":
            out.update(x for x in (str(r.get("id") or ""), (r.get("permalink") or "").rstrip("/")) if x)
    return out


def collect(profile: dict) -> tuple[str, list[dict], str]:
    try:
        try:
            import instagram as ig                  # lazy: a missing module just means Instagram is off
        except ImportError:
            return "off", [], "scripts/instagram.py not found"
        try:
            acct = ig.account()
        except Exception as e:
            return "off", [], f"Instagram not set up ({type(e).__name__})"
        if not acct:
            return "off", [], "no Instagram token (IG_ACCESS_TOKEN, IG_USER_ID)"
        user_id = acct[1]
        now = datetime.now(timezone.utc)
        since = now - timedelta(days=LOOKBACK_DAYS)
        feed_ids = _ledger_feed_ids()
        reels, after, errors = [], None, []
        for _ in range(MAX_PAGES):
            params = {"fields": MEDIA_FIELDS, "limit": 50, **({"after": after} if after else {})}
            try:
                body = ig.call("GET", f"/{user_id}/media", **params)
            except ig.ApiError as e:
                return "error", [], f"reading the reels list failed: {str(e)[:160]}"
            items = body.get("data", []) or []
            old = False
            for m in items:
                if not m.get("timestamp"):
                    continue
                if _parse(m["timestamp"]) < since:
                    old = True
                    continue
                if m.get("media_product_type") == "REELS" or (m.get("media_type") == "VIDEO" and "/reel/" in (m.get("permalink") or "")):
                    reels.append(m)
            after = ((body.get("paging") or {}).get("cursors") or {}).get("after")
            if old or not after or not (body.get("paging") or {}).get("next"):
                break
        at, lines = _iso(now), []
        for m in reels:
            values = _insights(ig, m["id"], METRICS)
            values.update(_insights(ig, m["id"], EXTRA))
            caption = m.get("caption") or ""
            title = next((l.strip() for l in caption.splitlines() if l.strip()), "")[:200]
            on_feed = bool(m.get("is_shared_to_feed"))
            line = {"at": at, "platform": "instagram", "id": str(m["id"]), "posted_at": _iso(_parse(m["timestamp"])),
                    "permalink": m.get("permalink") or "", "title": title,
                    "kind": "feed" if on_feed or str(m["id"]) in feed_ids or (m.get("permalink") or "").rstrip("/") in feed_ids else "trial"}
            for metric, field in NAMES.items():
                if metric in values:
                    line[field] = int(values[metric])
            if "likes" not in line and m.get("like_count") is not None:
                line["likes"] = int(m["like_count"])
            if "comments" not in line and m.get("comments_count") is not None:
                line["comments"] = int(m["comments_count"])
            if "ig_reels_avg_watch_time" in values:
                line["avg_watch_s"] = round(values["ig_reels_avg_watch_time"] / 1000, 1)
            if "reels_skip_rate" in values:
                line["skip_rate"] = round(float(values["reels_skip_rate"]) / 100, 4)   # Meta gives a percent
            line["on_feed"] = on_feed
            if "views" not in line:
                errors.append(m["id"])
            lines.append(line)
        why = f"{len(errors)} reel(s) came back without views" if errors else ""
        return "ok", lines, why
    except Exception as e:                          # a collector never raises to its caller
        return "error", [], f"{type(e).__name__}: {str(e)[:160]}"


if __name__ == "__main__":
    status, lines, why = collect(common.load_profile())
    for line in lines:
        print(json.dumps(line, ensure_ascii=False))
    print(f"instagram: {status} ({len(lines)} reels)" + (f" - {why}" if why else ""))
