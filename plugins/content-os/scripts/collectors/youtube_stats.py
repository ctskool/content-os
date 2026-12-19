"""Public numbers for the creator's own YouTube videos posted in the last 30 days.

  python collectors/youtube_stats.py      print what one run would append (writes nothing)

Needs YOUTUBE_API_KEY and creator.youtube_channel_id in the profile. Three calls, about 3 quota units a run:
  1. playlistItems on the channel's uploads playlist (UU + the channel id's tail): the newest 50 uploads
  2. playlistItems on the channel's Shorts playlist (UUSH + the same tail): which of them are Shorts
  3. videos.list for the ones posted in the last 30 days: views, likes, comments, duration

A video is a Short when it runs 181 seconds or less AND is in the Shorts playlist. When the Shorts playlist cannot be
read for a reason other than "this channel has no Shorts", length alone decides (181 s or less = short).

collect(profile) never raises: it returns (status, snapshot lines, reason), status ok | off | error.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common  # noqa: E402

BASE = "https://www.googleapis.com/youtube/v3"
LOOKBACK_DAYS = 30
SHORT_MAX_S = 181
DUR_RE = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


class Stop(Exception):
    """A reason to give up this run, already in plain words."""


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def _seconds(iso: str | None) -> int | None:
    m = DUR_RE.match(iso or "")
    if not m or not iso:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def _api(endpoint: str, params: dict, key: str) -> dict:
    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode({**params, 'key': key})}"
    try:
        return common.http_json(url, timeout=30)
    except urllib.error.HTTPError as e:
        reason, message = "", ""
        try:
            body = json.loads(e.read().decode("utf-8"))
            reason = body["error"]["errors"][0].get("reason", "")
            message = body["error"].get("message", "")
        except Exception:
            pass
        if reason in ("quotaExceeded", "dailyLimitExceeded"):
            raise Stop("YouTube quota used up for today (it resets at midnight Pacific)")
        if e.code == 404:
            raise
        if reason in ("keyInvalid", "badRequest") and "key" in message.lower():
            raise Stop("YouTube rejected the API key")
        # Never echo the URL: it carries the key.
        raise Stop(f"YouTube answered {e.code} {reason or ''} on {endpoint}".strip())
    except urllib.error.URLError as e:
        raise Stop(f"could not reach YouTube ({e.reason})")


def _playlist_ids(playlist: str, key: str) -> list[dict]:
    body = _api("playlistItems", {"part": "contentDetails", "playlistId": playlist, "maxResults": "50"}, key)
    return [i.get("contentDetails", {}) for i in body.get("items", []) if i.get("contentDetails", {}).get("videoId")]


def collect(profile: dict) -> tuple[str, list[dict], str]:
    try:
        key = common.env("YOUTUBE_API_KEY")
        channel = (common.get(profile, "creator.youtube_channel_id", "") or "").strip()
        if not key:
            return "off", [], "no YOUTUBE_API_KEY"
        if not channel:
            return "off", [], "no creator.youtube_channel_id in the profile"
        if not channel.startswith("UC") or len(channel) < 10:
            return "error", [], "creator.youtube_channel_id should start with UC (the channel id, not the @handle)"
        now = datetime.now(timezone.utc)
        since = now - timedelta(days=LOOKBACK_DAYS)
        tail = channel[2:]
        try:
            uploads = _playlist_ids("UU" + tail, key)
        except urllib.error.HTTPError:
            return "error", [], "the channel's uploads list was not found; check creator.youtube_channel_id"
        recent = [u for u in uploads if u.get("videoPublishedAt") and _parse(u["videoPublishedAt"]) >= since]
        if not recent:
            return "ok", [], ""
        shorts_known = True
        try:
            shorts = {u["videoId"] for u in _playlist_ids("UUSH" + tail, key)}
        except urllib.error.HTTPError:          # 404: the channel has no Shorts
            shorts = set()
        except Stop as e:
            if "quota" in str(e):
                raise
            shorts, shorts_known = set(), False
        body = _api("videos", {"part": "snippet,statistics,contentDetails",
                               "id": ",".join(u["videoId"] for u in recent[:50])}, key)
        at, lines = _iso(now), []
        for v in body.get("items", []):
            sn, stt, cd = v.get("snippet", {}), v.get("statistics", {}), v.get("contentDetails", {})
            if sn.get("liveBroadcastContent") in ("live", "upcoming"):
                continue
            dur = _seconds(cd.get("duration"))
            is_short = dur is not None and dur <= SHORT_MAX_S and (v["id"] in shorts or not shorts_known)
            line = {"at": at, "platform": "youtube", "id": v["id"], "posted_at": _iso(_parse(sn["publishedAt"])),
                    "permalink": (f"https://www.youtube.com/shorts/{v['id']}" if is_short
                                  else f"https://www.youtube.com/watch?v={v['id']}"),
                    "title": (sn.get("title") or "").strip()[:200], "kind": "short" if is_short else "long"}
            for field, name in (("views", "viewCount"), ("likes", "likeCount"), ("comments", "commentCount")):
                if stt.get(name) is not None:           # hidden likes are left out, never guessed
                    line[field] = int(stt[name])
            if dur is not None:
                line["duration_s"] = dur
            lines.append(line)
        return "ok", lines, ("" if shorts_known else "Shorts list unreadable, sorted by length alone")
    except Stop as e:
        return "error", [], str(e)
    except Exception as e:                          # a collector never raises to its caller
        return "error", [], f"{type(e).__name__}: {str(e)[:160]}"


if __name__ == "__main__":
    status, lines, why = collect(common.load_profile())
    for line in lines:
        print(json.dumps(line, ensure_ascii=False))
    print(f"youtube: {status} ({len(lines)} videos)" + (f" - {why}" if why else ""))
