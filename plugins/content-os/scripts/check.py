"""Doctor: is this computer and workspace ready? Prints one line per check.

  python check.py            everything
  python check.py --json     the same as JSON, for the setup skill

Never prints a key. A key is reported as "found" or "missing" and, for YouTube,
tested with one 1-unit call.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


def youtube_key() -> tuple[str, str]:
    key = common.env("YOUTUBE_API_KEY")
    if not key:
        return "missing", "no YOUTUBE_API_KEY in ~/.content-os/.env"
    url = "https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(
        {"part": "id", "chart": "mostPopular", "maxResults": "1", "key": key})
    try:
        common.http_json(url)
        return "ok", "key works"
    except urllib.error.HTTPError as e:
        try:
            reason = json.loads(e.read().decode("utf-8"))["error"]["errors"][0]["reason"]
        except Exception:
            reason = f"HTTP {e.code}"
        hints = {
            "keyInvalid": "Google says the key is not valid. Copy it again, with no spaces or quotes.",
            "badRequest": "Google says the key is not valid. Copy it again, with no spaces or quotes.",
            "accessNotConfigured": "the key is fine but YouTube Data API v3 is not switched on for its project.",
            "forbidden": "the key is restricted to something else. Allow YouTube Data API v3 on it.",
            "quotaExceeded": "the key works but today's free quota is used up. It resets at midnight Pacific.",
        }
        return ("ok" if reason == "quotaExceeded" else "error"), hints.get(reason, reason)
    except Exception as e:
        return "error", f"could not reach Google: {type(e).__name__}"


def main() -> None:
    checks: list[dict] = []

    def add(name: str, status: str, note: str) -> None:
        checks.append({"check": name, "status": status, "note": note})

    v = sys.version_info
    add("python", "ok" if v >= (3, 10) else "error", f"{v.major}.{v.minor}.{v.micro}"
        + ("" if v >= (3, 10) else " (needs 3.10 or newer)"))

    ws = common.home()
    add("workspace", "ok" if ws.exists() else "missing", str(ws))
    profile_path = ws / "profile.json"
    profile: dict = {}
    if not profile_path.exists():
        add("profile", "missing", "run /content-os:setup")
    else:
        try:
            profile = json.loads(profile_path.read_text(encoding="utf-8"))
            gaps = [k for k in ("niche.one_line", "niche.terms", "radar.queries")
                    if not common.get(profile, k)]
            add("profile", "warn" if gaps else "ok",
                ("empty: " + ", ".join(gaps)) if gaps else "niche, terms and radar queries are filled in")
        except ValueError as e:
            add("profile", "error", f"profile.json is not valid JSON: {e}")
    add("hook bank", "ok" if (ws / "hook-bank.md").exists() else "missing", "hook-bank.md")

    status, note = youtube_key()
    add("youtube key", status, note)
    add("github token", "ok" if common.env("GITHUB_TOKEN") else "optional",
        "found" if common.env("GITHUB_TOKEN") else "not set (only matters if the github source is on)")

    modules = profile.get("modules") or {}
    names = ["morning_intel", "outlier_radar", "script", "trial_reels", "tool_post",
             "winner_check", "dashboard", "crosspost"]
    off = [n for n in names if modules.get(n, True) is False]
    add("modules", "ok", "all on" if not off else "off: " + ", ".join(off))

    def on(name: str) -> bool:
        return modules.get(name, True) is not False

    has_ig = bool(common.env("IG_ACCESS_TOKEN") and common.env("IG_USER_ID"))
    if on("trial_reels") or on("winner_check"):
        add("instagram", "ok" if has_ig else "optional",
            "token and user id found (run the Instagram check to test them)" if has_ig
            else "not connected: trial reels and Instagram results stay off until it is")
    if on("winner_check"):
        cid = common.get(profile, "creator.youtube_channel_id", "")
        add("youtube channel id", "ok" if str(cid).startswith("UC") else "optional",
            "set" if str(cid).startswith("UC") else "not set: winner check cannot read YouTube without it")
    if on("trial_reels"):
        import shutil
        for tool in ("ffmpeg", "ffprobe", "cloudflared"):
            add(tool, "ok" if shutil.which(tool) else "missing",
                "installed" if shutil.which(tool) else "needed by trial reels")
    for mod, name in (("tool_post", "tool-post.md"), ("crosspost", "crosspost.md")):
        if on(mod):
            there = (ws / "templates" / name).exists()
            add(f"template: {name}", "ok" if there else "missing",
                "in templates/" if there else "run setup to copy it in")

    for feed in common.get(profile, "intel.news_feeds", []):
        try:
            body = common.http_get(feed["url"], timeout=15)[:2000].lower()
            good = b"<rss" in body or b"<feed" in body or b"<rdf" in body
            add(f"feed: {feed.get('name', feed['url'])}", "ok" if good else "error",
                "loads" if good else "loads, but it is not an RSS or Atom feed")
        except Exception as e:
            add(f"feed: {feed.get('name', feed.get('url', '?'))}", "error",
                f"did not load ({type(e).__name__})")

    if "--json" in sys.argv:
        print(json.dumps(checks, indent=2))
    else:
        for c in checks:
            print(f"[{c['status']:>8}] {c['check']}: {c['note']}")
    sys.exit(0)


if __name__ == "__main__":
    main()
