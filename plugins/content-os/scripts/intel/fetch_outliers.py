"""Small-channel outliers from the outlier radar's report. Spends no quota.

run_intel.py runs scripts/radar.py first; this reads what it wrote to
<workspace>/radar/YYYY-MM-DD.md (today and yesterday, local time) and keeps the
runs from the last WINDOW_HOURS hours. Two cache files come out:

  outliers  long-form videos. Bullet shape:
    - **[TITLE](https://youtu.be/ID)** — **2.3x** (vel 12.3x) | 45.1k views in 38h |
      [CHANNEL](https://www.youtube.com/channel/CID) (12.3k subs) | via search "q"
  shorts    the "### Shorts" block of each run. Bullet shape:
    - [TITLE](https://www.youtube.com/shorts/ID) | **4.2x** | 120.0k views in 3.1d |
      [CHANNEL](https://www.youtube.com/channel/CID) (12.3k subs) | via shorts search "q"

Status: ok (0 items is a real answer: the radar ran and found nothing new),
stale (no radar run in the last FRESH_HOURS hours, so today's radar failed),
off (module or brief source disabled).
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import home, load_profile, radar_enabled, write_result  # noqa: E402

WINDOW_HOURS = 24
FRESH_HOURS = 12  # the radar runs right before this script, so an older run means it failed
PAID = " ⚠️ possible paid views"

RUN_RE = re.compile(r"^## Run (\d{2}):(\d{2})\s*$")
BULLET_RE = re.compile(
    r"^- \*\*\[(?P<title>.*?)\]\(https://youtu\.be/(?P<id>[\w-]+)\)\*\* — "
    r"\*\*(?P<mult>>?[\d.]+)x\*\*(?: \(vel (?P<vel>>?[\d.?]+)x?\))? \| "
    r"(?P<views>\S+) views in (?P<age>\S+) \| "
    r"\[(?P<channel>.*?)\]\(https://www\.youtube\.com/channel/(?P<cid>[\w-]+)\) "
    r"\((?P<subs>\S+) subs\) \| via (?P<source>.+)$"
)
SHORT_RE = re.compile(
    r"^- \[(?P<title>.*?)\]\(https://www\.youtube\.com/shorts/(?P<id>[\w-]+)\) \| "
    r"\*\*(?P<mult>>?[\d.]+)x\*\* \| (?P<views>\S+) views in (?P<age>\S+) \| "
    r"\[(?P<channel>.*?)\]\(https://www\.youtube\.com/channel/(?P<cid>[\w-]+)\) "
    r"\((?P<subs>\S+) subs\) \| via (?P<source>.+)$"
)


def common_fields(m: re.Match, run_dt: datetime | None) -> dict:
    return {
        "title": m["title"],
        "video_id": m["id"],
        "multiplier": m["mult"] + "x",
        "views": m["views"],
        "age": m["age"],
        "channel": m["channel"],
        "channel_url": f"https://www.youtube.com/channel/{m['cid']}",
        "subs": m["subs"],
        "found_via": m["source"].replace(PAID, "").strip(),
        "paid_flag": "possible paid views" in m["source"],
        "run_at": run_dt.strftime("%Y-%m-%d %H:%M") if run_dt else "",
    }


def main() -> None:
    profile = load_profile()
    if not radar_enabled(profile):
        for source in ("outliers", "shorts"):
            write_result(source, "off", [], "switched off in profile (modules.outlier_radar or intel.sources.radar)")
        return
    radar_dir = home() / "radar"
    now = datetime.now()
    cutoff = now - timedelta(hours=WINDOW_HOURS)
    fresh_cutoff = now - timedelta(hours=FRESH_HOURS)
    items: list[dict] = []
    shorts: list[dict] = []
    files_seen = fresh_runs = 0

    for day in (now, now - timedelta(days=1)):
        path = radar_dir / f"{day:%Y-%m-%d}.md"
        if not path.exists():
            continue
        files_seen += 1
        run_dt: datetime | None = None
        run_recent = False
        for line in path.read_text(encoding="utf-8").splitlines():
            m = RUN_RE.match(line)
            if m:
                run_dt = day.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=0, microsecond=0)
                run_recent = run_dt >= cutoff
                if run_dt >= fresh_cutoff:
                    fresh_runs += 1
                continue
            if not run_recent:
                continue
            sh = SHORT_RE.match(line)
            if sh:
                shorts.append({**common_fields(sh, run_dt),
                               "url": f"https://www.youtube.com/shorts/{sh['id']}"})
                continue
            b = BULLET_RE.match(line)
            if b:
                items.append({**common_fields(b, run_dt),
                              "url": f"https://youtu.be/{b['id']}",
                              "velocity": (b["vel"] + "x") if b["vel"] not in (None, "?") else None})

    if fresh_runs == 0:
        note = ("no radar report for today or yesterday" if files_seen == 0
                else f"no radar run in the last {FRESH_HOURS}h") + \
               " - the radar step failed or is not set up; run /content-os:outlier-radar to see why"
        write_result("outliers", "stale", items, note)
        write_result("shorts", "stale", shorts, note)
    else:
        write_result("outliers", "ok", items)
        write_result("shorts", "ok", shorts)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except Exception as e:
        for source in ("outliers", "shorts"):
            write_result(source, "error", [], str(e)[:200])
    sys.exit(0)
