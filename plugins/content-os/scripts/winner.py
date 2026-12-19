"""Winner check: how did each video do a day after posting and a week after, against the creator's own usual?

  python winner.py                 videos posted in the last 3 days, plus any whose 7-day read is now due
  python winner.py --days 14       look further back
  python winner.py --json          the same, as data (the winner-check skill and dashboard.py read this)
  python winner.py --backtest      over every video: did the 24-hour call foretell the 7-day result?

Read-only. It reads <workspace>/state/stats.jsonl (snapshots written by collect.py) and
<workspace>/posts/ledger.jsonl (the posting record), calls no API and writes nothing.

A VIDEO is every post of one piece of work on one platform: the posts that share a ledger `group`, or else an
identical caption (Instagram) or title (YouTube). Several trial versions of one edit are one video.

Each post is read twice: the snapshot nearest 24 hours after posting (between 12 and 48 hours) and the one nearest
7 days (between 6 and 9 days). Posts are only ever compared with posts of the same platform and the same kind, at the
same age. These are the LANES, and two lanes are never compared with each other:

  Instagram, trial versions   at 24 hours: the typical (median) of the versions that stayed trials, against the same
                              figure for the creator's other videos. Trial reels reach non-followers only and are
                              mostly finished by 24 hours.
  Instagram, feed version     at 7 days: the version on the feed, however it got there, against the feed versions of
                              other videos at 7 days. Followers see it too, so it gets more views and keeps growing.
                              A reel posted straight to the feed also gets a 24-hour read, against other
                              straight-to-feed reels. A trial version that reached the feed is shown at 24 hours but
                              not judged, because nothing records when it reached the feed.
  YouTube, Shorts             Shorts against Shorts, at 24 hours and at 7 days.
  YouTube, long videos        long against long, at 24 hours and at 7 days.

USUAL is the median of the creator's other videos in that lane posted in the 30 days before this one (90 days when
30 holds fewer than 8). With fewer than 8 there is no usual to compare with, and the tool says so instead of guessing.
  Beat usual     in the top quarter of that pool
  Above usual    1.5x the usual or more, without reaching the top quarter
  About usual    0.75x to 1.5x
  Under usual    below 0.75x

The BEST VERSION of a video with several versions is the one with the most views at 24 hours. It is named for
crossposting. Between versions of one edit the difference is mostly luck, so it is never a verdict on how they look.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import statistics as st
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

DAY = (12, 48)          # hours after posting that count as "the 24-hour read"
WEEK = (144, 216)       # and as "the 7-day read" (6 to 9 days), nearest 168 h
BASE_DAYS = (30, 90)    # how far back "usual" looks: 30 days, or 90 when 30 holds too few videos
BASE_MIN = 8            # fewer comparable videos than this and there is no usual
DUE = (7, 10)           # days old: a video whose 7-day read is due now (shown whatever --days says)
PLATFORMS = {"instagram": "Instagram", "youtube": "YouTube"}
YT_LANE = {"short": "Short", "long": "long video"}


# ---------------- reading the files ----------------

def parse_ts(ts) -> datetime | None:
    if not ts:
        return None
    try:
        t = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def read_jsonl(path: Path) -> list[dict]:
    out = []
    if path.exists():
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        continue
    return out


def first_line(text) -> str:
    return next((l.strip() for l in str(text or "").splitlines() if l.strip()), "")


def norm(text) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def link_key(url) -> str:
    return str(url or "").split("?")[0].rstrip("/").lower()


def reading(aged, window, target):
    """The snapshot nearest `target` hours after posting, inside `window`; None when there is none there."""
    fit = [(a, s) for a, s in aged if window[0] <= a <= window[1] and s.get("views") is not None]
    if not fit:
        return None
    a, s = min(fit, key=lambda x: abs(x[0] - target))
    reach = s.get("reach") or 0
    out = dict(at_h=round(a, 1), views=int(s["views"]))
    if s.get("skip_rate") is not None:
        out["skip"] = round(float(s["skip_rate"]) * 100, 1)              # percent who left in the first 3 s
    if reach and (s.get("saves") is not None or s.get("shares") is not None):
        out["keep"] = ((s.get("saves") or 0) + (s.get("shares") or 0)) / reach   # saved or shared, per person reached
    for k in ("likes", "comments", "shares", "saves", "reach", "avg_watch_s"):
        if s.get(k) is not None:
            out[k] = s[k]
    return out


def load(ws: Path | None = None, now: datetime | None = None) -> list[dict]:
    """One record per post: its two readings, its lane, and the video it belongs to."""
    ws = ws or common.home()
    now = now or datetime.now(timezone.utc)
    snaps = read_jsonl(ws / "state" / "stats.jsonl")
    ledger = [r for r in read_jsonl(ws / "posts" / "ledger.jsonl") if r.get("platform") in PLATFORMS]
    by_id = {(r["platform"], str(r.get("id"))): r for r in ledger if r.get("id")}
    by_link = {link_key(r.get("permalink")): r for r in ledger if r.get("permalink")}
    groups = collections.defaultdict(list)
    for s in snaps:
        at = parse_ts(s.get("at"))
        if s.get("platform") in PLATFORMS and s.get("id") and at and at <= now:
            groups[(s["platform"], str(s["id"]))].append(s)
    uses_trials = (any(s.get("platform") == "instagram" and s.get("on_feed") is False for s in snaps)
                   or any(r["platform"] == "instagram" and r.get("kind") == "trial" for r in ledger))
    posts, matched = [], set()
    for (platform, pid), ss in groups.items():
        ss.sort(key=lambda s: parse_ts(s["at"]))
        last = ss[-1]
        led = by_id.get((platform, pid)) or by_link.get(link_key(last.get("permalink")))
        if led:
            matched.add(id(led))
            if led.get("published") is False:
                continue
        posted = parse_ts(last.get("posted_at")) or parse_ts((led or {}).get("posted_at"))
        if not posted:
            continue
        aged = [((parse_ts(s["at"]) - posted).total_seconds() / 3600, s) for s in ss]
        if platform == "instagram":
            first, first_age = aged[0][1], aged[0][0]
            if led and led.get("kind") in ("trial", "feed"):
                posted_as = led["kind"]
            elif first.get("on_feed") is False or first.get("kind") == "trial":
                posted_as = "trial"
            elif first_age <= 36 or not uses_trials:
                posted_as = "feed"                  # on the feed from the start
            else:
                posted_as = "trial"                 # first seen on the feed late: it may have got there from a trial
            on_feed = bool(last.get("on_feed")) or last.get("kind") == "feed"
            lane = "feed" if posted_as == "feed" or on_feed else "trial"
        else:
            posted_as = last.get("kind") or (led or {}).get("kind") or "long"
            posted_as = posted_as if posted_as in YT_LANE else "long"
            on_feed, lane = False, posted_as
        title = (first_line(last.get("title")) or first_line((led or {}).get("caption")))[:120]
        # Keep early samples for the nearest-snapshot comparison, but wait until the checkpoint.
        age = now - posted
        posts.append(_post(platform, pid, posted, now, title, led, posted_as, lane, on_feed, last.get("permalink"),
                           reading(aged, DAY, 24) if age >= timedelta(days=1) else None,
                           reading(aged, WEEK, 168) if age >= timedelta(days=7) else None,
                           sorted((round(a, 1), int(s["views"])) for a, s in aged if s.get("views") is not None and 0 <= a <= 220),
                           max((int(s["views"]) for _, s in aged if s.get("views") is not None), default=None)))
    for led in ledger:                              # posted, but never collected yet
        if id(led) in matched or led.get("published") is False:
            continue
        posted = parse_ts(led.get("posted_at"))
        if not posted or (now - posted).days > 60:
            continue
        p = led["platform"]
        kind = led.get("kind") or ("trial" if p == "instagram" else "long")
        if p == "instagram":
            kind = kind if kind in ("trial", "feed") else "trial"
        else:
            kind = kind if kind in YT_LANE else "long"
        posts.append(_post(p, str(led.get("id") or led.get("permalink") or led.get("file")), posted, now,
                           first_line(led.get("caption"))[:120], led, kind, kind, False, led.get("permalink"),
                           None, None, [], None))
    # Group: the ledger group, else an identical caption/title; a post with no group joins one that shares its title.
    named = {}
    for r in posts:
        if r["group"]:
            named.setdefault((r["platform"], norm(r["title"])), r["group"])
    for r in posts:
        g = r["group"] or (named.get((r["platform"], norm(r["title"]))) if r["title"] else None)
        g = g or ("t:" + hashlib.sha1(norm(r["title"]).encode("utf-8")).hexdigest()[:10] if r["title"] else "id:" + r["id"])
        r["group"] = g
        r["key"] = f"{r['platform']}:{g}"
    return posts


def _post(platform, pid, posted, now, title, led, posted_as, lane, on_feed, permalink, read, week, series, latest):
    led = led or {}
    f = str(led.get("file") or "").replace("\\", "/")
    version = Path(f).stem if f else ("reel " + link_key(permalink).split("/")[-1] if platform == "instagram" and permalink
                                      else "video")
    return dict(platform=platform, id=pid, posted=posted, age_h=round((now - posted).total_seconds() / 3600, 1),
                title=title or "(untitled)", group=led.get("group") or None, hook_pattern=led.get("hook_pattern") or None,
                version=version, posted_as=posted_as, lane=lane, on_feed=on_feed, permalink=permalink or led.get("permalink"),
                read=read, week=week, series=series, latest=latest)


# ---------------- judging ----------------

def median(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def summarise(posts, f):
    """Every video at 24 hours (f="read") or 7 days (f="week")."""
    units = collections.defaultdict(list)
    for r in posts:
        units[r["key"]].append(r)
    top = lambda rs: max(rs, key=lambda r: r[f]["views"]) if rs else None
    out = {}
    for key, v in units.items():
        v.sort(key=lambda r: r["posted"])
        got = [r for r in v if r[f]]
        ig = v[0]["platform"] == "instagram"
        trial = [r for r in got if r["lane"] == "trial"] if ig else []
        feed = [r for r in got if r["lane"] == "feed"] if ig else []
        own = trial or got                          # the opening's hold: off the trial versions when there are any
        if ig:
            kind = "trial" if any(r["posted_as"] == "trial" for r in v) else "feed"
        else:
            kind = collections.Counter(r["posted_as"] for r in v).most_common(1)[0][0]
        out[key] = dict(v=v, got=got, trial=trial, platform=v[0]["platform"], first=v[0]["posted"], kind=kind,
                        typical=median([r[f]["views"] for r in trial]), feed=top(feed), best=top(got),
                        skip=median([r[f].get("skip") for r in own]), keep=median([r[f].get("keep") for r in own]))
    return out


def beats(value, pool):
    return round(100 * sum(1 for x in pool if x < value) / len(pool))


def label(x):
    """Words for a result outside the top quarter. Views are lopsided (a few videos get ten times the rest), so a
    video can sit well above the middle and still be outside the top quarter: that is "above usual", not a win."""
    return "Above usual" if x >= 1.5 else "About usual" if x >= 0.75 else "Under usual"


def against(key, g, allg, value, val, skip=lambda o: None):
    """`value` against `val(o)` of the creator's other videos on the same platform, first posted in the 30 days before
    this one (90 when 30 holds too few). {} when even 90 days holds fewer than BASE_MIN."""
    for span in BASE_DAYS:
        base = [o for k, o in allg.items() if k != key and o["platform"] == g["platform"] and val(o) is not None
                and 0 < (g["first"] - o["first"]).total_seconds() / 86400 <= span]
        if len(base) >= BASE_MIN:
            xs = [val(o) for o in base]
            sk = [x for x in (skip(o) for o in base) if x is not None]
            q = st.quantiles(xs, n=4)[2]
            mid = st.median(xs)
            return dict(x=round(value / mid, 2) if mid else None, beats=beats(value, xs), beat=value >= q,
                        usual=dict(videos=len(base), days=span, views=int(mid), top_quarter=int(q),
                                   skip=round(st.median(sk), 1) if sk else None))
    # Say how many there were, so "no usual" can be explained.
    n = sum(1 for k, o in allg.items() if k != key and o["platform"] == g["platform"] and val(o) is not None
            and 0 < (g["first"] - o["first"]).total_seconds() / 86400 <= BASE_DAYS[-1])
    return dict(pool=n)


def lane_result(name, at, views, x=None, **extra):
    d = dict(lane=name, at=at, views=int(views), judged=True)
    d.update(extra)
    if x:
        d.update(x)
    return d


def judge_day(key, g, allg):
    """The 24-hour lanes of one video: a list (empty when it has no reading yet)."""
    out = []
    if not g["got"]:
        return out
    if g["platform"] == "instagram":
        if g["trial"]:
            out.append(lane_result("trial versions", "24 hours", g["typical"], n=len(g["trial"]),
                                   x=against(key, g, allg, g["typical"], lambda o: o["typical"],
                                             lambda o: o["skip"] if o["trial"] else None)))
        fv = g["feed"]
        if fv:
            base = dict(version=fv["version"], id=fv["id"], permalink=fv["permalink"], direct=fv["posted_as"] == "feed")
            if fv["posted_as"] == "feed":           # on the feed from the start: fair against others that were too
                out.append(lane_result("feed version", "24 hours", fv["read"]["views"], **base,
                                       x=against(key, g, allg, fv["read"]["views"],
                                                 lambda o: o["feed"]["read"]["views"] if o["feed"] and o["feed"]["posted_as"] == "feed" else None,
                                                 lambda o: o["feed"]["read"].get("skip") if o["feed"] else None)))
            else:                                   # a trial version that reached the feed: wait for its 7 days
                out.append(lane_result("feed version", "24 hours", fv["read"]["views"], judged=False, **base))
    else:
        b = g["best"]
        out.append(lane_result(YT_LANE[g["kind"]], "24 hours", b["read"]["views"], version=b["version"], id=b["id"],
                               permalink=b["permalink"],
                               x=against(key, g, allg, b["read"]["views"],
                                         lambda o: o["best"]["read"]["views"] if o["best"] and o["kind"] == g["kind"] else None)))
    return out


def judge_week(key, g, allg):
    """The 7-day lane of one video, or None."""
    if g["platform"] == "instagram":
        fv = g["feed"]
        if not fv:
            return None
        return lane_result("feed version", "7 days", fv["week"]["views"], version=fv["version"], id=fv["id"],
                           permalink=fv["permalink"], direct=fv["posted_as"] == "feed",
                           x=against(key, g, allg, fv["week"]["views"],
                                     lambda o: o["feed"]["week"]["views"] if o["feed"] else None,
                                     lambda o: o["feed"]["week"].get("skip") if o["feed"] else None))
    b = g["best"]
    if not b:
        return None
    return lane_result(YT_LANE[g["kind"]], "7 days", b["week"]["views"], version=b["version"], id=b["id"],
                       permalink=b["permalink"],
                       x=against(key, g, allg, b["week"]["views"],
                                 lambda o: o["best"]["week"]["views"] if o["best"] and o["kind"] == g["kind"] else None))


def call(early, final):
    """The one-line result: each early lane at 24 hours, replaced by the 7-day read of the same lane once there is one."""
    judged = [e for e in early if "x" in e and e["x"] is not None]
    fin = [final] if final and final.get("x") is not None else []
    parts = [p for p in judged if not (fin and p["lane"] == fin[0]["lane"])] + fin
    if not parts:
        if early and not final and all(e.get("judged") is False for e in early):
            return dict(state="pending", label="Judged at 7 days")
        if early or final:
            return dict(state="none", label="No usual yet")
        return dict(state="wait", label="Not due yet")
    wins = [p for p in parts if p["beat"]]
    p = max(wins, key=lambda q: q["x"]) if wins else parts[-1]
    return dict(state="win" if wins else "rest", label="Beat usual" if wins else label(p["x"]),
                on=[q["lane"] for q in wins] or [p["lane"]], lane=p["lane"], at=p["at"], x=p["x"],
                late=bool(judged and fin and fin[0]["beat"] and not any(q["beat"] for q in judged)),
                early_only=bool(judged and fin and not fin[0]["beat"] and any(q["beat"] for q in judged)))


def kind_text(platform, kind, versions):
    if platform == "instagram":
        if kind == "trial":
            return "trial, " + (f"{versions} versions" if versions > 1 else "1 version")
        return "straight to feed"
    return "Short" if kind == "short" else "long video"


def videos(posts, days=None, full=False, now=None):
    """One dict per video, newest first."""
    now = now or datetime.now(timezone.utc)
    day, wk, out = summarise(posts, "read"), summarise(posts, "week"), []
    groups_on = collections.defaultdict(set)
    for r in posts:
        groups_on[r["group"]].add(r["platform"])
    for key, g in day.items():
        age_d = (now - g["first"]).total_seconds() / 86400
        due7 = DUE[0] <= age_d <= DUE[1]
        if days is not None and age_d > days and not due7:
            continue
        v = g["v"]
        early = judge_day(key, g, day)
        final = judge_week(key, wk[key], wk) if wk[key]["got"] else None
        d = dict(key=key, platform=g["platform"], title=v[0]["title"], kind=g["kind"],
                 kind_text=kind_text(g["platform"], g["kind"], len(v)),
                 posted=g["first"].isoformat(), posted_text=g["first"].astimezone().strftime("%b %d %H:%M"),
                 age_h=round(age_d * 24, 1), versions=len(v), group=v[0]["group"],
                 hook_pattern=next((r["hook_pattern"] for r in v if r["hook_pattern"]), None),
                 elsewhere=sorted(p for p in groups_on[v[0]["group"]] if p != g["platform"]),
                 week_due=(g["first"] + timedelta(days=7)).isoformat(), week_due_now=due7 and final is None,
                 waiting=sum(1 for r in v if not r["read"] and r["age_h"] < DAY[1]),
                 skip=round(g["skip"], 1) if g["skip"] is not None else None,
                 keep=round(g["keep"] * 100, 2) if g["keep"] is not None else None,
                 early=early, final=final,
                 rows=[dict(version=r["version"], id=r["id"], permalink=r["permalink"], age_h=r["age_h"], lane=r["lane"],
                            posted_as=r["posted_as"], on_feed=r["on_feed"],
                            views=(r["read"] or {}).get("views"), at_h=(r["read"] or {}).get("at_h"),
                            skip=(r["read"] or {}).get("skip"), keep=(r["read"] or {}).get("keep"),
                            week_views=(r["week"] or {}).get("views"),
                            **(dict(series=r["series"], latest=r["latest"]) if full else {})) for r in v])
        usual = next((e.get("usual") for e in early + ([final] if final else []) if e.get("usual")), None) or {}
        d["usual_skip"] = usual.get("skip")
        b = g["best"]
        if b:
            d["best"] = dict(version=b["version"], id=b["id"], permalink=b["permalink"], views=b["read"]["views"], lane=b["lane"])
            on_feed = {r["id"] for r in v if r["lane"] == "feed"}
            if len(v) > 1 and on_feed and g["platform"] == "instagram":
                d["pick_on_feed"] = b["id"] in on_feed
            wb = wk[key]["best"]
            if wb and len(wk[key]["got"]) > 1:
                pw = next((r["week"]["views"] for r in v if r["id"] == b["id"] and r["week"]), None)
                d["pick_held"] = b["id"] == wb["id"]
                d["pick_week_views"], d["week_best"] = pw, dict(version=wb["version"], views=wb["week"]["views"])
        d["call"] = call(early, final)
        out.append(d)
    out.sort(key=lambda d: d["age_h"])
    return out


def history(posts):
    """How many videos each lane holds with a 24-hour reading: the creator's history, per lane."""
    day = summarise(posts, "read")
    n = collections.Counter()
    for g in day.values():
        if not g["got"]:
            continue
        if g["platform"] == "instagram":
            if g["trial"]:
                n["Instagram trial versions"] += 1
            if g["feed"]:
                n["Instagram feed versions"] += 1
        else:
            n["YouTube " + YT_LANE[g["kind"]] + "s"] += 1
    return dict(n)


# ---------------- back-test ----------------

def spearman(a, b):
    def ranks(xs):
        order = sorted(range(len(xs)), key=lambda i: xs[i])
        r = [0.0] * len(xs)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    if len(a) < 3:
        return None
    ra, rb = ranks(a), ranks(b)
    try:
        return st.correlation(ra, rb)
    except Exception:
        return None


def backtest_data(vs, posts):
    """The numbers behind --backtest and the dashboard's "did the 24-hour call hold" section."""
    early1 = lambda d: next((e for e in d["early"] if e.get("x") is not None), None)
    both = [d for d in vs if early1(d) and d["final"] and d["final"].get("x") is not None]
    won = lambda d: any(e.get("beat") for e in d["early"] if e.get("x") is not None)
    fwon = lambda d: d["final"]["beat"]
    cats = dict(held=[d for d in both if won(d) and fwon(d)], early_only=[d for d in both if won(d) and not fwon(d)],
                late=[d for d in both if not won(d) and fwon(d)], neither=[d for d in both if not won(d) and not fwon(d)])
    rho = spearman([early1(d)["x"] for d in both], [d["final"]["x"] for d in both]) if len(both) > 3 else None
    sets = [d for d in vs if "pick_on_feed" in d and d["final"]]
    grow = collections.defaultdict(list)
    for r in posts:
        if r["read"] and r["week"] and r["read"]["views"]:
            if r["platform"] == "instagram":
                name = ("a trial version that stayed a trial" if r["lane"] == "trial" else
                        "a trial version that reached the feed" if r["posted_as"] == "trial" else
                        "a reel posted straight to the feed")
            else:
                name = "a YouTube " + YT_LANE[r["posted_as"]]
            grow[name].append(r["week"]["views"] / r["read"]["views"])
    return dict(n=len(both), rho=round(rho, 2) if rho is not None else None,
                **{k: len(v) for k, v in cats.items()}, lists=cats,
                sets=len(sets), same=sum(1 for d in sets if d["pick_on_feed"]), set_list=sets,
                growth={k: dict(median=round(st.median(g), 2), reels=len(g),
                                low=round(st.quantiles(g, n=4)[0], 2) if len(g) > 1 else None,
                                high=round(st.quantiles(g, n=4)[2], 2) if len(g) > 1 else None)
                        for k, g in grow.items() if g})


def backtest(posts):
    vs = [d for d in videos(posts) if d.get("best") and d["final"]]
    if not vs:
        print("No video has both a 24-hour and a 7-day reading yet. Come back once a few videos are over a week old.")
        return
    b = backtest_data(vs, posts)
    print(f"{len(vs)} videos have both a 24-hour and a 7-day reading.\n")
    if b["sets"]:
        print(f"1. Is the Instagram version leading at 24 hours the one that ends up on the feed?  "
              f"{b['same']} of {b['sets']} videos with two or more versions and one on the feed.")
        for d in b["set_list"]:
            if not d["pick_on_feed"]:
                print(f"     {d['posted_text'][:6]}  {d['title'][:52]:<52}  led: {d['best']['version']}, on feed: {d['final']['version']}")
    if b["n"]:
        print(f"\n2. Does beating usual at 24 hours foretell beating usual at 7 days?  {b['n']} videos judged at both.")
        print(f"   won at 24 hours, and won at 7 days:            {b['held']}")
        print(f"   won at 24 hours, not at 7 days:                {b['early_only']}")
        print(f"   ordinary at 24 hours, won at 7 days:           {b['late']}   (the 24-hour check misses these)")
        print(f"   ordinary at both:                              {b['neither']}")
        for tag, key in (("held", "held"), ("early only", "early_only"), ("late winner", "late")):
            for d in b["lists"][key]:
                e = next(e for e in d["early"] if e.get("x") is not None)
                f = d["final"]
                print(f"     {tag:<11} {PLATFORMS[d['platform']]:<9} {d['title'][:42]:<42}  24 h {e['views']:,} ({e['x']}x, {e['lane']})"
                      f" -> 7 days {f['views']:,} ({f['x']}x, {f['lane']})")
        if b["rho"] is not None:
            print(f"   Rank agreement between the 24-hour figure and the 7-day one (1.0 = same order): {b['rho']:.2f}.")
        if b["n"] < 10:
            print(f"   {b['n']} videos is too few to lean on. Run this again once there are more.")
    else:
        print("\n2. No video has been judged at both 24 hours and 7 days yet (each needs 8 earlier videos to compare with).")
    if b["growth"]:
        print("\n3. How much is still to come after 24 hours? (views at 7 days / views at 24 hours)")
        for name, g in sorted(b["growth"].items()):
            spread = f" (middle half {g['low']:.2f}x to {g['high']:.2f}x)" if g["low"] is not None else ""
            print(f"   {name}: {g['median']:.2f}x{spread}, {g['reels']} post(s)")


# ---------------- plain text ----------------

def lane_line(e):
    what = e["lane"] + (f" (typical of {e['n']})" if e.get("n", 1) > 1 else "")
    if e.get("version") and e["lane"] == "feed version":
        what += f", {e['version']}" + (", posted straight to the feed" if e.get("direct") else "")
    if e.get("judged") is False:
        return (f"  {e['at']}, {what}: {e['views']:,} views. It reached the feed from a trial, so this number is not "
                f"judged; it is judged at 7 days against other feed versions.")
    if e.get("x") is None:
        n = e.get("pool", 0)
        return (f"  {e['at']}, {what}: {e['views']:,} views. No usual to compare with yet: {n} earlier "
                f"{'video' if n == 1 else 'videos'} in this lane, and a usual needs {BASE_MIN}.")
    u = e["usual"]
    word = "BEAT USUAL" if e["beat"] else label(e["x"]).lower()
    thin = f" Only {u['videos']} videos behind that usual, so read it loosely." if u["videos"] < BASE_MIN + 3 else ""
    return (f"  {e['at']}, {what}: {e['views']:,} views = {e['x']}x your usual {u['views']:,} ({word}). "
            f"It beats {e['beats']}% of {u['videos']} videos from the {u['days']} days before; "
            f"the top quarter starts at {u['top_quarter']:,}.{thin}")


def show(vs, posts):
    if not posts:
        print("No numbers yet. Run collect.py (or the winner-check skill) once your keys are set up; each video is read "
              "about a day after it is posted and again at 7 days.")
        return
    h = history(posts)
    if h:
        print("History (videos with a 24-hour reading): " + ", ".join(f"{name} {n}" for name, n in sorted(h.items())) +
              f". A usual needs {BASE_MIN} earlier videos in the same lane.")
        if max(h.values()) < BASE_MIN:
            print(f"Not enough history yet: {max(h.values())} of {BASE_MIN}. Until then you get the numbers, not a verdict.")
    if not vs:
        print("\nNo video in that window. Try --days 14.")
        return
    for d in vs:
        print(f"\n{d['title']}")
        line = f"  {PLATFORMS[d['platform']]}, posted {d['posted_text']}, {d['kind_text']}"
        if d["hook_pattern"]:
            line += f". Hook: {d['hook_pattern']}"
        if d["elsewhere"]:
            line += f". Also on {', '.join(PLATFORMS.get(p, p) for p in d['elsewhere'])}"
        print(line)
        if not d.get("best"):
            if d["age_h"] < 24:
                print(f"  24 hours: not due yet ({d['age_h']:.1f} hours old)")
            else:
                print("  24 hours: no snapshot between 12 and 48 hours after posting.")
            if d["final"]:
                print(lane_line(d["final"]))
            continue
        many = d["versions"] > 1
        for r in sorted((r for r in d["rows"] if r.get("views") is not None), key=lambda r: -r["views"]):
            bits = [f"{r['views']:>9,} views at {r['at_h']:.0f} h"]
            if r.get("skip") is not None:
                bits.append(f"{r['skip']:.0f}% left in 3 s")
            if r.get("keep") is not None:
                bits.append(f"{r['keep'] * 100:.1f}% saved or shared")
            tail = r["version"] if many or d["platform"] == "instagram" else ""
            tail += "  <- best" if many and r["id"] == d["best"]["id"] else ""
            tail += "  [on feed]" if r["lane"] == "feed" and d["platform"] == "instagram" else ""
            tail += f"  -> {r['week_views']:,} at 7 days" if r.get("week_views") is not None else ""
            print("  " + "   ".join(bits) + ("   " + tail if tail else ""))
        if d["waiting"]:
            print(f"    ({d['waiting']} version(s) not read yet)")
        for e in d["early"]:
            print(lane_line(e))
        if d["final"]:
            print(lane_line(d["final"]))
        elif d["platform"] == "instagram" and d["kind"] == "trial" and not any(r["lane"] == "feed" for r in d["rows"]):
            if d["age_h"] >= 168:
                print("  7 days: no version reached the feed; it stayed a trial.")
        elif d["week_due_now"]:
            print("  7 days: due now, but there is no reading 6 to 9 days after posting yet. Collect again.")
        else:
            print(f"  7 days: due {datetime.fromisoformat(d['week_due']).astimezone().strftime('%b %d')}")
        if d["skip"] is not None:
            print(f"  opening: {d['skip']:.0f}% left in the first 3 seconds"
                  + (f", against your usual {d['usual_skip']:.0f}% (lower is better)" if d["usual_skip"] is not None else ""))
        c = d["call"]
        if c["state"] in ("win", "rest"):
            print(f"  result: {c['label'].upper() if c['state'] == 'win' else c['label']} ({' and '.join(c['on'])}, {c['x']}x at {c['at']})"
                  + ("; ordinary on day 1, then won at 7 days" if c["late"] else "")
                  + ("; won at 24 hours, but not at 7 days" if c["early_only"] else ""))
        else:
            print(f"  result: {c['label']}")
        if d.get("pick_held") is False:
            print(f"  the 24-hour leader was overtaken by {d['week_best']['version']} by day 7")
        if many:
            b = d["best"]
            print(f"  best version to crosspost: {b['version']}  {b['permalink'] or ''}  (most views at 24 hours; "
                  f"between versions of one edit that is mostly luck, not a verdict on the look)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=float, default=3, help="videos first posted within this many days (default 3)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--backtest", action="store_true", help="did the 24-hour call foretell the 7-day one, over every video")
    a = ap.parse_args()
    posts = load()
    if a.backtest:
        backtest(posts)
        return
    vs = videos(posts, a.days)
    if a.json:
        print(json.dumps(dict(history=history(posts), base_min=BASE_MIN, videos=vs), indent=1, default=str, ensure_ascii=False))
    else:
        show(vs, posts)


if __name__ == "__main__":
    main()
