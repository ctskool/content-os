"""Memory for the morning brief: which stories are running, and how they move.

State lives in <workspace>/state/intel.json (machine-written):
  {
    "version": 1,
    "stories":   {"<id>": {label, keywords[], first_seen, last_seen,
                           history: [{date, hits, surfaces[], note}]}},
    "archived":  {...stories not seen for ARCHIVE_DAYS days...},
    "snapshots": {"repo:<owner/name>" | "video:<url>": {label, values: {YYYY-MM-DD: int}}},
    "yt_queries": {date, queries[]},     # read by fetch_youtube.py the next day
    "covered":   [{date, title, keywords[]}]   # ideas the creator already made
  }

Two commands:
  python memory.py build
      After the fetchers. Scores every running story against today's caches,
      snapshots repo stars and video views, writes cache/<today>/memory.json.
  python memory.py update <stories.json>
      After the brief is written. The payload:
        {"stories": [{"id", "label", "keywords": [...], "note"}],
         "yt_queries": ["...", "..."],
         "covered": [{"title": "...", "keywords": [...]}]}
      Upserts stories (a same-day re-run replaces today's entry), dates new
      stories from past briefs, archives stale ones, appends to covered.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import home, load_cache, state_dir, today, write_result  # noqa: E402

SNAPSHOT_DAYS = 14
ARCHIVE_DAYS = 14
HISTORY_KEEP = 30
COVERED_KEEP = 200
SIGNAL_MAX = 12
TREND_POINTS = {"growing": 2, "new": 1, "holding": 0, "fading": -2, "quiet": -3}


# ---------- state ----------

def state_path() -> Path:
    return state_dir() / "intel.json"


def load_state() -> dict:
    p = state_path()
    state = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    for k, v in (("version", 1), ("stories", {}), ("archived", {}), ("snapshots", {}),
                 ("yt_queries", {}), ("covered", [])):
        state.setdefault(k, v)
    return state


def save_state(state: dict) -> None:
    state_path().write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")


def days_ago(n: int) -> str:
    return (datetime.now() - timedelta(days=n)).strftime("%Y-%m-%d")


# ---------- matching ----------

def norm(text: str) -> str:
    """'model-5-5' and 'model 5.5' should match: punctuation becomes spaces."""
    return re.sub(r"[\W_]+", " ", (text or "").lower()).strip()


def kw_match(kw: str, text: str) -> bool:
    kw = kw.lower()
    if len(kw) <= 4:  # short keywords need letter boundaries, so "tamp" does not match "tampa"
        return re.search(rf"(?<![a-z]){re.escape(kw)}(?![a-z])", text) is not None
    return kw in text


def items(source: str) -> list[dict]:
    cache = load_cache(source)
    if source in ("outliers", "shorts") and cache.get("status") != "ok":
        return []
    return [i for i in cache.get("items", []) if isinstance(i, dict) and not i.get("paid_flag")]


def corpus() -> dict[str, list[str]]:
    """Lowercased text per source. A story found in several sources is confirmed."""
    return {
        "youtube": [i.get("title", "").lower() for i in items("youtube")],
        "outliers": [i.get("title", "").lower() for i in items("outliers")],
        "shorts": [i.get("title", "").lower() for i in items("shorts")],
        "news": [f"{i.get('title', '')} {i.get('summary', '')}".lower() for i in items("news")],
        "hn": [i.get("title", "").lower() for i in items("hn")],
        "github": [f"{i.get('repo', '')} {i.get('description', '')}".lower() for i in items("github")],
        # written by the skill after the optional short-form connector scan
        "short_form": [f"{i.get('concept', '')} {i.get('hook_text', '')}".lower() for i in items("short_form")],
    }


def score_story(keywords: list[str], texts: dict[str, list[str]]) -> tuple[int, list[str]]:
    hits, surfaces = 0, []
    for surface, rows in texts.items():
        n = sum(1 for t in rows if any(kw_match(k, t) for k in keywords))
        if n:
            hits += n
            surfaces.append(surface)
    return hits, surfaces


def covered_by(keywords: list[str], covered: list[dict]) -> list[str]:
    out = []
    for c in covered:
        text = norm(" ".join([c.get("title", ""), *c.get("keywords", [])]))
        if any(kw_match(norm(k), text) for k in keywords if norm(k)):
            out.append(c.get("title", ""))
    return out


# ---------- trend and score ----------

def trend(story: dict, hits_today: int) -> str:
    past = [h for h in story.get("history", []) if h["date"] < today()]
    if not past:
        return "new"
    if hits_today == 0:
        return "quiet"
    recent = [h["hits"] for h in past[-3:]]
    avg = sum(recent) / len(recent)
    if avg == 0 or hits_today >= avg * 1.25:
        return "growing"
    if hits_today <= avg * 0.6:
        return "fading"
    return "holding"


def signal_score(surfaces: list[str], tr: str, covered: bool) -> int:
    """The data half of the opportunity score, 0-12. The brief adds fit and urgency."""
    s = 2 * len(surfaces) + TREND_POINTS[tr] - (2 if covered else 0)
    return min(max(s, 0), SIGNAL_MAX)


# ---------- snapshots: repo stars and video views over time ----------

def snapshot_today(state: dict) -> None:
    day, snaps = today(), state["snapshots"]
    for r in items("github"):
        if r.get("repo") and isinstance(r.get("stars"), int):
            snaps.setdefault(f"repo:{r['repo']}", {"label": r["repo"], "values": {}})["values"][day] = r["stars"]
    for v in items("youtube"):
        if v.get("url") and isinstance(v.get("views"), int):
            label = f"{v.get('title', '')} ({v.get('channel', '')})"
            snaps.setdefault(f"video:{v['url']}", {"label": label, "values": {}})["values"][day] = v["views"]
    cutoff = days_ago(SNAPSHOT_DAYS)
    for key in list(snaps):
        snaps[key]["values"] = {d: n for d, n in snaps[key]["values"].items() if d >= cutoff}
        if not snaps[key]["values"]:
            del snaps[key]


def movers(state: dict, kind: str, top: int = 5) -> list[dict]:
    day, out = today(), []
    for key, snap in state["snapshots"].items():
        vals = snap["values"]
        prior = sorted(d for d in vals if d < day)
        if not key.startswith(kind + ":") or day not in vals or not prior:
            continue
        prev, now = vals[prior[-1]], vals[day]
        if now > prev:
            out.append({"key": key.split(":", 1)[1], "label": snap["label"], "prev": prev, "now": now,
                        "since": prior[-1], "gain": now - prev,
                        "pct": round((now - prev) / prev * 100, 1) if prev else None})
    return sorted(out, key=lambda x: x["gain"], reverse=True)[:top]


# ---------- commands ----------

def cmd_build() -> None:
    try:
        state = load_state()
        snapshot_today(state)
        texts = corpus()
        stories = []
        for sid, st in state["stories"].items():
            hits, surfaces = score_story(st["keywords"], texts)
            tr = trend(st, hits)
            cov = covered_by(st["keywords"], state["covered"])
            prev = [h for h in st.get("history", []) if h["date"] < today()]
            first = st.get("first_seen") or today()
            stories.append({
                "id": sid, "label": st.get("label", sid), "trend": tr,
                "hits_today": hits, "hits_prev": prev[-1]["hits"] if prev else None,
                "surfaces": surfaces, "first_seen": first,
                "days_running": (datetime.now().date() - datetime.strptime(first, "%Y-%m-%d").date()).days + 1,
                "covered_by": cov,
                "signal_score": signal_score(surfaces, tr, bool(cov)),
                "last_note": prev[-1].get("note", "") if prev else "",
            })
        stories.sort(key=lambda s: s["signal_score"], reverse=True)
        save_state(state)
        write_result("memory", "ok", [{
            "stories": stories,
            "movers": {"repos": movers(state, "repo"), "videos": movers(state, "video")},
            "covered_recent": state["covered"][-30:],
            "yt_queries_used": state["yt_queries"],
        }])
    except Exception as e:
        write_result("memory", "error", [], str(e)[:200])


def first_seen_from_briefs(keyword: str) -> str | None:
    """Start of the unbroken run of daily briefs, newest backwards, that mention the
    keyword. A gap ends the run, so a term that was hot months ago and again now
    dates from now."""
    briefs = home() / "briefs"
    first = None
    for p in sorted(briefs.glob("????-??-??.md"), reverse=True):
        if p.stem >= today():
            continue
        if not kw_match(keyword, p.read_text(encoding="utf-8", errors="ignore").lower()):
            break
        first = p.stem
    return first


def cmd_update(path: str) -> None:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    state = load_state()
    day = today()
    texts = corpus()
    stories, archived = state["stories"], state["archived"]
    upserted = 0
    for s in payload.get("stories", []):
        keywords = [k.lower() for k in s.get("keywords", []) if isinstance(k, str) and k.strip()]
        if not s.get("id") or not keywords:
            continue
        sid = s["id"]
        st = stories.get(sid) or archived.pop(sid, None) or {"history": []}
        st["label"] = s.get("label") or st.get("label") or sid
        st["keywords"] = list(dict.fromkeys([*(st.get("keywords") or []), *keywords]))
        if not st.get("first_seen"):
            # the first keyword listed is the most specific one
            st["first_seen"] = first_seen_from_briefs(keywords[0]) or day
        st["last_seen"] = day
        hits, surfaces = score_story(st["keywords"], texts)
        st["history"] = [h for h in st.get("history", []) if h["date"] != day] + [
            {"date": day, "hits": hits, "surfaces": surfaces, "note": s.get("note", "")}]
        st["history"] = st["history"][-HISTORY_KEEP:]
        stories[sid] = st
        upserted += 1
    # every running story gets a data point today, so its trend line stays continuous
    for st in stories.values():
        if any(h["date"] == day for h in st.get("history", [])):
            continue
        hits, surfaces = score_story(st["keywords"], texts)
        st.setdefault("history", []).append({"date": day, "hits": hits, "surfaces": surfaces, "note": ""})
        st["history"] = st["history"][-HISTORY_KEEP:]
        if hits:
            st["last_seen"] = day
    cutoff = days_ago(ARCHIVE_DAYS)
    for sid in [k for k, v in stories.items() if v.get("last_seen", day) < cutoff]:
        archived[sid] = stories.pop(sid)
    if payload.get("yt_queries"):
        state["yt_queries"] = {"date": day, "queries": [q for q in payload["yt_queries"] if isinstance(q, str)][:2]}
    known = {norm(c.get("title", "")) for c in state["covered"]}
    for c in payload.get("covered", []):
        title = c.get("title", "") if isinstance(c, dict) else str(c)
        if title and norm(title) not in known:
            known.add(norm(title))
            state["covered"].append({"date": c.get("date", day) if isinstance(c, dict) else day,
                                     "title": title,
                                     "keywords": [k.lower() for k in (c.get("keywords", []) if isinstance(c, dict) else [])]})
    state["covered"] = state["covered"][-COVERED_KEEP:]
    save_state(state)
    print(f"memory: {upserted} stories upserted, {len(stories)} running, {len(archived)} archived, "
          f"{len(state['covered'])} covered -> {state_path()}")


if __name__ == "__main__":
    try:
        if len(sys.argv) >= 2 and sys.argv[1] == "build":
            cmd_build()
        elif len(sys.argv) >= 3 and sys.argv[1] == "update":
            cmd_update(sys.argv[2])
        else:
            print(__doc__)
    except SystemExit:
        pass
    except Exception as e:
        print(f"memory: error - {str(e)[:200]}")
    sys.exit(0)
