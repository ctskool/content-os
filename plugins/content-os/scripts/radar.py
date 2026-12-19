"""Outlier radar: recent videos from small channels in your niche that are
beating that channel's own usual numbers. No AI in the loop.

  1. Search YouTube for each query in the profile (last 7 days)   [100 units each]
  2. Look up video and channel stats                               [1 unit each]
  3. Build a baseline per channel from its recent uploads          [2 units each, cached a day]
  4. Score: views / the median LIFETIME views of the channel's recent
     videos. A second number, "vel" (views per hour against the channel's
     usual), catches videos under 48 hours old before the views pile up.
  5. Re-check a watchlist of small channels that already produced an outlier.
  6. Shorts lane: the same idea for YouTube Shorts, scored against the
     channel's own recent Shorts.
  7. Append what is NEW to <workspace>/radar/YYYY-MM-DD.md

Everything about the niche comes from <workspace>/profile.json:
  radar.queries, radar.shorts_queries, niche.terms, niche.exclude_terms,
  and optional radar.subs_min / subs_max / ratio / shorts_ratio / shorts_min_views.

Needs YOUTUBE_API_KEY in ~/.content-os/.env (a free Google key). A full run
uses about 100 units per query plus a few hundred, out of 10,000 free a day.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

PROFILE = common.load_profile()

# ---------------- Tuning (profile first, these are the fallbacks) ----------------
SEED_QUERIES = list(common.get(PROFILE, "radar.queries", []))
ROTATING_QUERIES_MAX = 2       # today's story queries, written by the morning brief's memory
PUBLISHED_WITHIN_DAYS = 7      # search window
SEARCH_RESULTS_PER_QUERY = 25
SUBS_MAX = int(common.get(PROFILE, "radar.subs_max", 100_000))  # "small channel" ceiling
SUBS_MIN = int(common.get(PROFILE, "radar.subs_min", 200))      # ignore brand-new/spam channels
MIN_VIEWS = 500                # floor before we bother scoring
RATIO_THRESHOLD = float(common.get(PROFILE, "radar.ratio", 1.5))  # report at >= 1.5x the pool's median LIFETIME views
FRESH_VEL_HOURS = 48           # videos younger than this can also qualify on velocity
FRESH_VEL_THRESHOLD = 10.0     # ... at >= 10x median pool VPH (inflated scale)
FRESH_RATIO_FLOOR = 1.0        # ... but must already match the channel's normal views
WATCHLIST_MAX = 75
WATCHLIST_MIN_NICHE_SHARE = 0.3  # share of recent titles on-niche to stay watched
REPORT_TOP_N = 15              # max new outliers reported per run
PAID_VIEWS_TO_SUBS = 20.0      # flag "possible paid views" when views >= 20x subs ...
PAID_MAX_LIKE_RATE = 0.003     # ... AND likes are under 0.3% of views (ad traffic rarely likes)
MAX_RUNTIME_S = 120            # stop early with a partial report; the brief can't wait

# Shorts lane. Runs after the long-form scan on its own clock.
SHORTS_QUERIES = list(common.get(PROFILE, "radar.shorts_queries", []))
SHORTS_MIN_VIEWS = int(common.get(PROFILE, "radar.shorts_min_views", 5_000))  # Shorts get views cheaply
SHORTS_RATIO_THRESHOLD = float(common.get(PROFILE, "radar.shorts_ratio", 3.0))  # x the channel's usual Short
SHORTS_REPORT_TOP_N = 10
SHORTS_MAX_RUNTIME_S = 50      # the morning brief gives the whole radar 180 s

# Niche filter: a title must contain one of the creator's terms and none of the
# excluded ones. Short ASCII terms match on letter boundaries ("ai" won't hit "said").
NICHE_TERMS = [t.lower() for t in common.get(PROFILE, "niche.terms", [])]
EXCLUDE_TERMS = [t.lower() for t in common.get(PROFILE, "niche.exclude_terms", [])]

SHORT_FORMAT_MAX_S = 181
MIN_AGE_HOURS = 2
POOL_MIN_AGE_HOURS = 72
POOL_MAX = 10
POOL_MIN = 3
POOL_MEDIAN_MIN_VIEWS = 100
YOUNG_VIDEO_DAYS = 7

BASELINE_TTL_S = 20 * 3600     # under a day, so each daily run re-polls the watchlist
SEEN_RETENTION_DAYS = 30

BASE = "https://www.googleapis.com/youtube/v3"

# ---------------- Paths ----------------
REPORT_DIR = common.home() / "radar"
STATE_FILE = common.state_dir() / "radar.json"
INTEL_STATE_FILE = common.state_dir() / "intel.json"

units_spent = 0
started_at = time.time()
deadline = started_at + MAX_RUNTIME_S

# ---------------- API ----------------

class QuotaExceeded(Exception):
    pass


class OutOfTime(QuotaExceeded):
    """Past MAX_RUNTIME_S. Handled like a quota stop: report what we have."""


def api(endpoint: str, params: dict, units: int) -> dict:
    global units_spent
    if time.time() > deadline:
        raise OutOfTime("out of time")
    key = common.env("YOUTUBE_API_KEY")
    if not key:
        print("No YOUTUBE_API_KEY found in ~/.content-os/.env. "
              "Run /content-os:setup to add one (it is free).")
        sys.exit(1)
    qs = urllib.parse.urlencode({**params, "key": key})
    url = f"{BASE}/{endpoint}?{qs}"
    last_err: Exception = RuntimeError("unreachable")
    for attempt in range(3):
        units_spent += units
        try:
            with urllib.request.urlopen(url, timeout=30) as res:
                return json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = {}
            try:
                body = json.loads(e.read().decode("utf-8"))
            except Exception:
                pass
            reason = ""
            try:
                reason = body["error"]["errors"][0]["reason"]
            except Exception:
                pass
            if reason in ("quotaExceeded", "dailyLimitExceeded"):
                raise QuotaExceeded(reason)
            if e.code == 429 or e.code >= 500:
                last_err = e
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = e
            time.sleep(0.5 * (attempt + 1))
    raise last_err


def chunks(xs: list, n: int):
    for i in range(0, len(xs), n):
        yield xs[i : i + n]

# ---------------- Stat helpers ----------------

DUR_RE = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def parse_duration(iso: str | None) -> int:
    m = DUR_RE.match(iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def parse_ts(iso: str) -> float:
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


def hours_since(iso: str, now_s: float) -> float:
    return (now_s - parse_ts(iso)) / 3600.0


def median(xs: list[float]) -> float:
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return float("nan")
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _term_hit(term: str, text: str) -> bool:
    if len(term) <= 4 and term.isascii():
        return re.search(rf"(?<![a-z]){re.escape(term)}(?![a-z])", text) is not None
    return term in text


def in_niche(title: str) -> bool:
    t = title.lower()
    if any(_term_hit(x, t) for x in EXCLUDE_TERMS):
        return False
    if not NICHE_TERMS:      # no terms in the profile = trust the search queries
        return True
    return any(_term_hit(x, t) for x in NICHE_TERMS)


def niche_share(pool: list[dict]) -> float:
    """Share of a channel's recent uploads with an on-niche title."""
    if not pool:
        return 0.0
    return sum(in_niche(r["title"]) for r in pool) / len(pool)


def possible_paid_views(viewCount: int | None, subs: int | None, likes: int | None) -> bool:
    """Ad-driven videos show huge views on a small channel with almost no likes
    (or likes hidden, which is why None counts here)."""
    if not viewCount or not subs or viewCount / subs < PAID_VIEWS_TO_SUBS:
        return False
    return likes is None or likes / viewCount < PAID_MAX_LIKE_RATE


def pool_record_vph(rec: dict) -> float:
    age_h = (rec["fetchedAt"] - parse_ts(rec["publishedAt"])) / 3600.0
    return (rec["viewCount"] or 0) / max(age_h, MIN_AGE_HOURS)


def compute_scores(scored: dict, pool: list[dict], now_s: float) -> dict | None:
    """None = not enough of the channel's history to say.

    Returns {"ratio", "velocity"}:
      ratio    — views / median LIFETIME views of the pool (headline metric;
                 conservative for young videos, means what it sounds like)
      velocity — current views per hour / the pool's usual (inflated by view
                 front-loading; used to catch < 48h videos early, and shown as
                 a secondary column). None if pool VPH is degenerate.
    """
    if scored["durationS"] <= SHORT_FORMAT_MAX_S or scored["viewCount"] is None:
        return None
    eligible = [
        r for r in pool
        if r["id"] != scored["id"]
        and hours_since(r["publishedAt"], now_s) >= POOL_MIN_AGE_HOURS
        and r["durationS"] > SHORT_FORMAT_MAX_S
        and r["viewCount"] is not None
        and not r["isLive"]
    ]
    eligible.sort(key=lambda r: parse_ts(r["publishedAt"]), reverse=True)
    eligible = eligible[:POOL_MAX]
    if len(eligible) < POOL_MIN:
        return None
    median_views = median([float(r["viewCount"]) for r in eligible])
    if median_views < POOL_MEDIAN_MIN_VIEWS:
        return None
    ratio = scored["viewCount"] / max(median_views, 1)
    age_h = hours_since(scored["publishedAt"], now_s)
    vph = scored["viewCount"] / max(age_h, MIN_AGE_HOURS)
    median_pool_vph = median([pool_record_vph(r) for r in eligible])
    velocity = vph / median_pool_vph if median_pool_vph > 0 else None
    return {"ratio": ratio, "velocity": velocity}

# ---------------- Parsers ----------------

def parse_video_item(item: dict) -> dict:
    sn = item.get("snippet", {})
    st = item.get("statistics", {})
    return {
        "id": item.get("id", ""),
        "title": sn.get("title", "?"),
        "channelId": sn.get("channelId", ""),
        "channelTitle": sn.get("channelTitle", "?"),
        "publishedAt": sn.get("publishedAt", ""),
        "durationS": parse_duration(item.get("contentDetails", {}).get("duration")),
        "viewCount": int(st["viewCount"]) if "viewCount" in st else None,
        "likeCount": int(st["likeCount"]) if "likeCount" in st else None,
        "isLive": item.get("liveStreamingDetails") is not None
        or sn.get("liveBroadcastContent") in ("live", "upcoming"),
    }


def fetch_videos(ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for batch in chunks(ids, 50):
        body = api("videos", {
            "part": "snippet,statistics,contentDetails,liveStreamingDetails",
            "id": ",".join(batch), "maxResults": "50",
        }, 1)
        for item in body.get("items", []):
            v = parse_video_item(item)
            out[v["id"]] = v
    return out


def fetch_channels(ids: list[str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for batch in chunks(ids, 50):
        body = api("channels", {
            "part": "statistics,contentDetails", "id": ",".join(batch),
        }, 1)
        for item in body.get("items", []):
            st = item.get("statistics", {})
            subs = None
            if not st.get("hiddenSubscriberCount") and "subscriberCount" in st:
                subs = int(st["subscriberCount"])
            out[item["id"]] = {
                "subs": subs,
                "uploads": item.get("contentDetails", {})
                .get("relatedPlaylists", {}).get("uploads"),
            }
    return out


def fetch_baseline(uploads_playlist: str, now_s: float) -> list[dict]:
    """Newest <=50 uploads with stats. Doubles as pool AND new-upload feed."""
    body = api("playlistItems", {
        "part": "contentDetails", "playlistId": uploads_playlist, "maxResults": "50",
    }, 1)
    ids = [i["contentDetails"]["videoId"] for i in body.get("items", [])
           if i.get("contentDetails", {}).get("videoId")]
    if not ids:
        return []
    vids = fetch_videos(ids[:50])
    recs = []
    for vid in ids[:50]:
        v = vids.get(vid)
        if v:
            recs.append({**v, "fetchedAt": now_s})
    return recs

def shorts_playlist(channel_id: str) -> str | None:
    """YouTube keeps a per-channel playlist of Shorts only: UUSH + the channel id's tail."""
    return "UUSH" + channel_id[2:] if channel_id.startswith("UC") else None


def fetch_shorts_pool(channel_id: str, now_s: float) -> list[dict]:
    """Newest <=50 Shorts of a channel. Empty when the channel has none."""
    pl = shorts_playlist(channel_id)
    if not pl:
        return []
    try:
        return fetch_baseline(pl, now_s)
    except urllib.error.HTTPError as e:
        if e.code == 404:      # no Shorts playlist = no Shorts
            return []
        raise


def score_short(video: dict, pool: list[dict], now_s: float) -> float | None:
    """views / median views of the channel's other recent Shorts. None = can't say."""
    if video["viewCount"] is None:
        return None
    eligible = [
        r for r in pool
        if r["id"] != video["id"]
        and hours_since(r["publishedAt"], now_s) >= POOL_MIN_AGE_HOURS
        and r["viewCount"] is not None
    ]
    eligible.sort(key=lambda r: parse_ts(r["publishedAt"]), reverse=True)
    eligible = eligible[:POOL_MAX]
    if len(eligible) < POOL_MIN:
        return None
    median_views = median([float(r["viewCount"]) for r in eligible])
    if median_views < POOL_MEDIAN_MIN_VIEWS:
        return None
    return video["viewCount"] / median_views


def scan_shorts(state: dict, now_s: float, published_after: str) -> tuple[list[dict], str | None]:
    """The Shorts lane. Returns (new Shorts outliers, note)."""
    note = None
    found: list[dict] = []
    search_ids: dict[str, str] = {}
    pools = state.setdefault("shorts_baselines", {})
    try:
        for q in SHORTS_QUERIES:
            body = api("search", {
                "part": "snippet", "q": q + " #shorts", "type": "video",
                "videoDuration": "short",
                "publishedAfter": published_after, "order": "viewCount",
                "maxResults": str(SEARCH_RESULTS_PER_QUERY),
            }, 100)
            for item in body.get("items", []):
                vid = item.get("id", {}).get("videoId")
                if vid and vid not in search_ids:
                    search_ids[vid] = q
            print(f"shorts search '{q}': {len(body.get('items', []))} results")
    except QuotaExceeded as e:
        note = f"Shorts: stopped during search ({e}); partial."
    try:
        videos = fetch_videos(list(search_ids)) if search_ids else {}
        keep = [
            v for v in videos.values()
            if 0 < v["durationS"] <= SHORT_FORMAT_MAX_S
            and not v["isLive"]
            and (v["viewCount"] or 0) >= SHORTS_MIN_VIEWS
            and hours_since(v["publishedAt"], now_s) >= MIN_AGE_HOURS
            and in_niche(v["title"])
        ]
        chans = fetch_channels(list({v["channelId"] for v in keep}))
        for v in sorted(keep, key=lambda v: v["viewCount"], reverse=True):
            ch = chans.get(v["channelId"])
            if not ch or ch["subs"] is None or not SUBS_MIN <= ch["subs"] <= SUBS_MAX:
                continue
            cached = pools.get(v["channelId"])
            if cached and now_s - cached["fetchedAt"] < BASELINE_TTL_S:
                pool = cached["records"]
            else:
                pool = fetch_shorts_pool(v["channelId"], now_s)
                pools[v["channelId"]] = {"fetchedAt": now_s, "records": pool}
            # In the channel's Shorts playlist = a real Short, not a short sideways video.
            if v["id"] not in {r["id"] for r in pool}:
                continue
            ratio = score_short(v, pool, now_s)
            if ratio is None or ratio < SHORTS_RATIO_THRESHOLD:
                continue
            found.append({
                **v, "ratio": ratio, "subs": ch["subs"],
                "ageH": hours_since(v["publishedAt"], now_s),
                "source": f'shorts search "{search_ids[v["id"]]}"',
                "paidFlag": possible_paid_views(v["viewCount"], ch["subs"], v.get("likeCount")),
            })
        print(f"shorts: {len(keep)} candidates from {len(videos)} searched, "
              f"{len(found)} qualifying")
    except QuotaExceeded as e:
        note = (note or "") + f" Shorts: stopped mid-scoring ({e}); partial."
    # Biggest first. Sorting by the multiple puts tiny channels with a near-zero
    # median on top; views say more about the idea.
    found.sort(key=lambda o: o["viewCount"], reverse=True)
    fresh = [o for o in found if o["id"] not in state["seen"]][:SHORTS_REPORT_TOP_N]
    for o in fresh:
        state["seen"][o["id"]] = now_s
    return fresh, note

# ---------------- State ----------------

def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"seen": {}, "watchlist": {}, "baselines": {}}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state), encoding="utf-8")


def rotating_queries() -> list[str]:
    """Today's story queries, written by the morning brief's memory step."""
    try:
        state = json.loads(INTEL_STATE_FILE.read_text(encoding="utf-8"))
        queries = (state.get("yt_queries") or {}).get("queries") or []
    except (OSError, ValueError):
        return []
    return [q for q in queries if q not in SEED_QUERIES][:ROTATING_QUERIES_MAX]

# ---------------- Report ----------------

def fmt_count(n: int | None) -> str:
    if n is None:
        return "?"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def fmt_age(hours: float) -> str:
    return f"{hours:.0f}h" if hours < 48 else f"{hours / 24:.1f}d"


def write_report(outliers: list[dict], now: datetime, note: str | None,
                 shorts: list[dict] | None = None, shorts_note: str | None = None) -> Path:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / f"{now:%Y-%m-%d}.md"
    lines = []
    if not path.exists():
        lines += [
            "---",
            f"date: {now:%Y-%m-%d}",
            "type: outlier-radar",
            "---",
            "",
            f"# Outlier radar — {now:%Y-%m-%d}",
            "",
            "Recent videos from small channels (< "
            + fmt_count(SUBS_MAX)
            + f" subs) at >= {RATIO_THRESHOLD:g}x the median LIFETIME views of "
            "the channel's recent uploads (or < 48h old with >= "
            + f"{FRESH_VEL_THRESHOLD:g}x velocity). 'vel' is the VPH-ratio "
            "metric — inflated for young videos, use for early detection only.",
        ]
    lines += ["", f"## Run {now:%H:%M}", ""]
    if note:
        lines.append(f"> {note}")
        lines.append("")
    if not outliers:
        lines.append("_No new outliers this run._")
    for o in outliers:
        flag = " ⚠️ possible paid views" if o.get("paidFlag") else ""
        title = o["title"].replace("[", "(").replace("]", ")")  # brackets break the link parsers
        ratio = ">100x" if o["ratio"] > 100 else f"{o['ratio']:.1f}x"
        vel = (
            "vel ?"
            if o["velocity"] is None
            else "vel >100x" if o["velocity"] > 100 else f"vel {o['velocity']:.1f}x"
        )
        lines.append(
            f"- **[{title}](https://youtu.be/{o['id']})** — **{ratio}** ({vel}) | "
            f"{fmt_count(o['viewCount'])} views in {fmt_age(o['ageH'])} | "
            f"[{o['channelTitle']}](https://www.youtube.com/channel/{o['channelId']}) "
            f"({fmt_count(o['subs'])} subs) | via {o['source']}{flag}"
        )
    if shorts is not None:
        # A different bullet shape on purpose, so the long-form parser in
        # intel/fetch_outliers.py does not pick these up.
        lines += ["", "### Shorts", ""]
        if shorts_note:
            lines += [f"> {shorts_note.strip()}", ""]
        if not shorts:
            lines.append("_No new Shorts outliers this run._")
        for o in shorts:
            flag = " ⚠️ possible paid views" if o.get("paidFlag") else ""
            title = o["title"].replace("[", "(").replace("]", ")").replace("|", "/")
            ratio = ">100x" if o["ratio"] > 100 else f"{o['ratio']:.1f}x"
            lines.append(
                f"- [{title}](https://www.youtube.com/shorts/{o['id']}) | **{ratio}** | "
                f"{fmt_count(o['viewCount'])} views in {fmt_age(o['ageH'])} | "
                f"[{o['channelTitle']}](https://www.youtube.com/channel/{o['channelId']}) "
                f"({fmt_count(o['subs'])} subs) | via {o['source']}{flag}"
            )
    with path.open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path

# ---------------- Main ----------------

def main() -> None:
    if common.get(PROFILE, "modules.outlier_radar", True) is False:
        print("radar: off (modules.outlier_radar)")
        return
    now = datetime.now()
    now_s = time.time()
    if not SEED_QUERIES and not SHORTS_QUERIES:
        print("profile.json has no radar.queries or radar.shorts_queries. "
              "Run /content-os:setup, or add a few search phrases for your niche.")
        sys.exit(2)
    state = load_state()
    note = None

    # Prune old seen entries / stale baseline cache.
    cutoff = now_s - SEEN_RETENTION_DAYS * 86400
    state["seen"] = {k: v for k, v in state["seen"].items() if v > cutoff}
    state["baselines"] = {
        k: v for k, v in state["baselines"].items()
        if now_s - v["fetchedAt"] < 7 * 86400
    }
    state["shorts_baselines"] = {
        k: v for k, v in state.get("shorts_baselines", {}).items()
        if now_s - v["fetchedAt"] < 2 * 86400
    }

    candidates: dict[str, dict] = {}  # videoId -> {video, source}
    outliers: list[dict] = []
    off_niche_dropped = 0
    evicted: list[str] = []

    # --- Discovery: seed-query searches ---
    published_after = (
        datetime.now(timezone.utc) - timedelta(days=PUBLISHED_WITHIN_DAYS)
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    search_ids: dict[str, str] = {}  # videoId -> seed query
    try:
        for q in SEED_QUERIES + rotating_queries():
            body = api("search", {
                "part": "snippet", "q": q, "type": "video",
                "publishedAfter": published_after, "order": "viewCount",
                "maxResults": str(SEARCH_RESULTS_PER_QUERY),
            }, 100)
            for item in body.get("items", []):
                vid = item.get("id", {}).get("videoId")
                if vid and vid not in search_ids:
                    search_ids[vid] = q
            print(f"search '{q}': {len(body.get('items', []))} results")
    except QuotaExceeded as e:
        note = f"Stopped during search ({e}); partial run."
        print(f"WARN: stopped during search: {e}")

    try:
        if search_ids:
            videos = fetch_videos(list(search_ids.keys()))
            # Pre-filter before paying for channel lookups.
            keep = [
                v for v in videos.values()
                if v["durationS"] > SHORT_FORMAT_MAX_S
                and not v["isLive"]
                and (v["viewCount"] or 0) >= MIN_VIEWS
                and hours_since(v["publishedAt"], now_s) >= MIN_AGE_HOURS
            ]
            chans = fetch_channels(list({v["channelId"] for v in keep}))
            for v in keep:
                ch = chans.get(v["channelId"])
                if ch and ch["subs"] is not None and SUBS_MIN <= ch["subs"] <= SUBS_MAX:
                    candidates[v["id"]] = {
                        "video": v, "subs": ch["subs"], "uploads": ch["uploads"],
                        "source": f'search "{search_ids[v["id"]]}"',
                    }
            print(f"candidates after filters: {len(candidates)} "
                  f"(from {len(videos)} searched)")

        # --- Watchlist scan: baseline fetch doubles as new-upload detection ---
        for ch_id, w in list(state["watchlist"].items()):
            cached = state["baselines"].get(ch_id)
            if cached and now_s - cached["fetchedAt"] < BASELINE_TTL_S:
                recs = cached["records"]
            else:
                if not w.get("uploads"):
                    continue
                recs = fetch_baseline(w["uploads"], now_s)
                state["baselines"][ch_id] = {"fetchedAt": now_s, "records": recs}
            if niche_share(recs) < WATCHLIST_MIN_NICHE_SHARE:
                evicted.append(w.get("title", ch_id))
                del state["watchlist"][ch_id]
                continue
            for r in recs:
                if (
                    r["id"] not in candidates
                    and hours_since(r["publishedAt"], now_s)
                    < PUBLISHED_WITHIN_DAYS * 24
                    and r["durationS"] > SHORT_FORMAT_MAX_S
                    and not r["isLive"]
                    and (r["viewCount"] or 0) >= MIN_VIEWS
                    and hours_since(r["publishedAt"], now_s) >= MIN_AGE_HOURS
                ):
                    candidates[r["id"]] = {
                        "video": r, "subs": w.get("subs"), "uploads": w["uploads"],
                        "source": f"watchlist ({w.get('title', ch_id)})",
                    }

        # --- Score ---
        for vid, c in candidates.items():
            v = c["video"]
            if not in_niche(v["title"]):
                off_niche_dropped += 1
                continue
            ch_id = v["channelId"]
            cached = state["baselines"].get(ch_id)
            if cached and now_s - cached["fetchedAt"] < BASELINE_TTL_S:
                pool = cached["records"]
            else:
                if not c.get("uploads"):
                    continue
                pool = fetch_baseline(c["uploads"], now_s)
                state["baselines"][ch_id] = {"fetchedAt": now_s, "records": pool}
            scores = compute_scores(v, pool, now_s)
            if scores is None:
                continue
            age_h = hours_since(v["publishedAt"], now_s)
            qualifies = scores["ratio"] >= RATIO_THRESHOLD or (
                age_h < FRESH_VEL_HOURS
                and scores["ratio"] >= FRESH_RATIO_FLOOR
                and scores["velocity"] is not None
                and scores["velocity"] >= FRESH_VEL_THRESHOLD
            )
            if qualifies:
                outliers.append({
                    **v, "ratio": scores["ratio"], "velocity": scores["velocity"],
                    "subs": c["subs"], "ageH": age_h,
                    "source": c["source"], "uploads": c.get("uploads"),
                    "niche": niche_share(pool),
                    "paidFlag": possible_paid_views(
                        v["viewCount"], c["subs"], v.get("likeCount")),
                })
    except QuotaExceeded as e:
        note = (note or "") + f" Stopped mid-scoring ({e}); partial run."
        print(f"WARN: stopped during scoring: {e}")

    # --- New vs already-reported ---
    outliers.sort(key=lambda o: o["ratio"], reverse=True)
    fresh = [o for o in outliers if o["id"] not in state["seen"]][:REPORT_TOP_N]
    for o in fresh:
        state["seen"][o["id"]] = now_s
        # Confirmed on-niche outlier -> watch that channel cheaply from now on.
        if (
            o["channelId"] not in state["watchlist"]
            and o.get("uploads")
            and o["niche"] >= WATCHLIST_MIN_NICHE_SHARE
            and not o["paidFlag"]
        ):
            state["watchlist"][o["channelId"]] = {
                "title": o["channelTitle"], "subs": o["subs"],
                "uploads": o["uploads"], "addedAt": now_s,
            }
    # Evict oldest watchlist entries past the cap.
    if len(state["watchlist"]) > WATCHLIST_MAX:
        for ch_id in sorted(state["watchlist"], key=lambda k: state["watchlist"][k]["addedAt"])[
            : len(state["watchlist"]) - WATCHLIST_MAX
        ]:
            del state["watchlist"][ch_id]

    # --- Shorts lane, on its own clock so a slow long-form scan can't starve it ---
    global deadline
    deadline = time.time() + SHORTS_MAX_RUNTIME_S
    try:
        shorts, shorts_note = scan_shorts(state, now_s, published_after)
    except Exception as e:  # the long-form report must still be written
        shorts, shorts_note = [], f"Shorts lane failed: {type(e).__name__}: {e}"
        print(f"WARN: {shorts_note}")

    path = write_report(fresh, now, note, shorts, shorts_note)
    save_state(state)
    print(f"shorts: {len(shorts)} new Shorts outliers")
    print(f"done: {len(fresh)} new outliers ({len(outliers)} total qualifying), "
          f"{off_niche_dropped} off-niche dropped, {units_spent} quota units, "
          f"watchlist {len(state['watchlist'])} channels ({len(evicted)} evicted), "
          f"{time.time() - started_at:.0f}s")
    print(f"report: {path}")
    try:  # the readable page, rebuilt from the whole day's report
        import radar_page
        print(f"page: {radar_page.build(path)}")
    except Exception as e:  # never fail a run over the page
        print(f"WARN: page not built: {e}")


if __name__ == "__main__":
    main()
