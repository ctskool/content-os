"""Dashboard: one page of how the creator's videos are doing, built from winner.py and the hook bank.

  python dashboard.py            writes <workspace>/dashboard.html and prints its path
  python dashboard.py --open     the same, then opens it in the default browser

Read-only apart from the one HTML file it writes. The numbers come from winner.videos() (every video's 24-hour and
7-day readings, judged lane by lane, plus each post's view history), the hook patterns from the Patterns table in
<workspace>/hook-bank.md. This file only gathers the data; the page itself is scripts/dashboard.html, which gets the
data written into it. The result is one self-contained file: no server, no network, no web fonts, no libraries.
"""
from __future__ import annotations

import json
import re
import sys
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402
import winner  # noqa: E402

TEMPLATE = HERE / "dashboard.html"


def lane(e, due=None):
    """One reading (a lane at 24 hours or 7 days) in the shape the page wants; None when there is none."""
    if not e:
        return None
    u = e.get("usual") or {}
    return dict(views=e["views"], lane=e["lane"], at=e["at"], n=e.get("n"), version=e.get("version"), direct=e.get("direct"),
                x=e.get("x"), beat=e.get("beat"), pending=e.get("judged") is False, due=due, usual=u.get("views"),
                pool=u.get("videos") if u else e.get("pool"), span=u.get("days"), top=u.get("top_quarter"))


def patterns(ws: Path) -> list[dict]:
    """Rows of the hook bank's Patterns table: name, shape, and 'N of M' when it has results."""
    bank = ws / "hook-bank.md"
    if not bank.is_file():
        return []
    out, on = [], False
    for line in bank.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("## "):
            on = line.strip().lower() == "## patterns"
            continue
        if not (on and line.strip().startswith("|")) or set(line.replace("|", "").strip()) <= set("-: "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or cells[0].lower() == "pattern":
            continue
        m = re.search(r"(\d+)\s+of\s+(\d+)", cells[2])
        rest = (cells[2][m.end():] if m else "").strip(" ,;")
        out.append(dict(name=cells[0].strip("*").strip(), shape=cells[1].replace("`", ""),
                        won=int(m.group(1)) if m else None, of=int(m.group(2)) if m else None,
                        note=rest.strip("()") if m else ""))
    out.sort(key=lambda r: (r["of"] is None, -(r["won"] or 0), r["of"] or 0))
    return out


def build(ws: Path | None = None) -> tuple[Path, int]:
    ws = ws or common.home()
    now = datetime.now(timezone.utc)
    posts = winner.load(ws, now)
    vs = winner.videos(posts, full=True, now=now)
    hist = winner.history(posts)
    videos = []
    for d in vs:
        c, early, final = d["call"], d["early"], d["final"]
        first = datetime.fromisoformat(d["posted"])
        due = (first + timedelta(days=7)).isoformat()
        main24 = next((e for e in early if e.get("judged")), early[0] if early else None)
        pend = next((e for e in early if e.get("judged") is False), None)
        at7 = lane(final) if final else (dict(lane(pend), pending=True, due=due) if pend else None)
        part = next((e for e in early + ([final] if final else []) if e["lane"] == c.get("lane") and e["at"] == c.get("at")), None)
        top = max(d["rows"], key=lambda r: r.get("latest") or 0)
        videos.append(dict(
            id=d["key"], platform=d["platform"], title=d["title"], kind=d["kind"], kind_text=d["kind_text"],
            posted=d["posted"], due=due, versions=d["versions"], hook=d["hook_pattern"],
            v24=(d.get("best") or {}).get("views"), at24=lane(main24), at7=at7,
            stayed_trial=(d["platform"] == "instagram" and d["kind"] == "trial" and not any(r["lane"] == "feed" for r in d["rows"])
                          and d["age_h"] >= winner.WEEK[0]),
            skip=d.get("skip"), keep=d.get("keep"), usual_skip=d.get("usual_skip"),
            state=c["state"], label=c["label"], x=c.get("x"), on=c.get("on"), lane=c.get("lane"), at=c.get("at"),
            lead=part["views"] if part else None, late=c.get("late", False), early_only=c.get("early_only", False),
            best_id=(d.get("best") or {}).get("id"), pick_on_feed=d.get("pick_on_feed"), top_id=top["id"],
            reels=[dict(version=r["version"], id=r["id"], url=r["permalink"], feed=r["lane"] == "feed" and d["platform"] == "instagram",
                        v24=r.get("views"), v7=r.get("week_views"), skip=r.get("skip"), latest=r.get("latest"),
                        series=r.get("series") or []) for r in d["rows"]]))
    b = winner.backtest_data([d for d in vs if d.get("best") and d["final"]], posts)
    bt = {k: b[k] for k in ("n", "held", "early_only", "late", "neither", "rho", "sets", "same")}
    bt["growth"] = {k: g["median"] for k, g in b["growth"].items()}
    most = max(hist.values(), default=0)
    data = dict(now=now.isoformat(), first=min((v["posted"] for v in videos), default=now.isoformat()),
                base_min=winner.BASE_MIN, history=hist, most=most, enough=most >= winner.BASE_MIN,
                platforms=sorted({v["platform"] for v in videos}), videos=videos, patterns=patterns(ws), backtest=bt)
    page = TEMPLATE.read_text(encoding="utf-8").replace(
        "__DATA__", json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/"))
    out = ws / "dashboard.html"
    ws.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out, len(videos)


if __name__ == "__main__":
    out, n = build()
    print(f"{out}  ({n} videos, {out.stat().st_size // 1024} KB)")
    if "--open" in sys.argv:
        webbrowser.open(out.resolve().as_uri())
