"""Read the numbers of the creator's own posts and keep a snapshot of them.

  python collect.py            every platform it has keys for, unless collected in the last 3 hours
  python collect.py --force    collect even if a platform was collected recently

Appends one line per post to <workspace>/state/stats.jsonl (shape: CONTRACTS.md, "Posts and numbers").
Prints one line per platform (ok with a count, off with the reason, error with the reason) and always exits 0.
run_intel.py calls it during a brief; the winner-check skill calls it before reading.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "collectors"))
import common  # noqa: E402

RECENT = timedelta(hours=3)
PLATFORMS = [("youtube", "youtube_stats", "videos"), ("instagram", "instagram_stats", "reels")]


def last_collected(path: Path) -> dict[str, datetime]:
    """{platform: newest snapshot time} from stats.jsonl."""
    out: dict[str, datetime] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
                t = datetime.fromisoformat(r["at"].replace("Z", "+00:00"))
            except Exception:
                continue
            p = r.get("platform")
            if p and (p not in out or t > out[p]):
                out[p] = t
    return out


def main() -> None:
    force = "--force" in sys.argv
    ws = common.home()
    if not (ws / "profile.json").exists():
        print(f"stats: off - no profile at {ws / 'profile.json'}; run /content-os:setup")
        return
    profile = json.loads((ws / "profile.json").read_text(encoding="utf-8"))
    if common.get(profile, "modules.winner_check", True) is False:
        print("stats: off - the winner_check module is switched off in profile.json")
        return
    out = common.state_dir() / "stats.jsonl"
    recent = {} if force else last_collected(out)
    now = datetime.now(timezone.utc)
    for platform, module, noun in PLATFORMS:
        when = recent.get(platform)
        if when and now - when < RECENT:
            mins = int((now - when).total_seconds() // 60)
            print(f"{platform}: ok - already collected {mins} min ago (--force to collect again)")
            continue
        try:
            mod = __import__(module)
            status, lines, why = mod.collect(profile)
        except Exception as e:                      # a broken collector still leaves an honest line
            status, lines, why = "error", [], f"{type(e).__name__}: {str(e)[:160]}"
        if lines:
            try:
                with out.open("a", encoding="utf-8") as f:
                    for line in lines:
                        f.write(json.dumps(line, ensure_ascii=False) + "\n")
            except Exception as e:
                status, why = "error", f"could not write {out.name}: {e}"
        if status == "ok":
            print(f"{platform}: ok ({len(lines)} {noun})" + (f" - {why}" if why else ""))
        else:
            print(f"{platform}: {status} - {why}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"stats: error - {str(e)[:200]}")
    sys.exit(0)
