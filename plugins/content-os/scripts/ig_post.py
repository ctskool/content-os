"""Post videos to the creator's Instagram as trial reels, through Meta's official API. Standard library only.

  python ig_post.py <video.mp4> --caption-file cap.txt                    dry run (the default): checks only
  python ig_post.py <video.mp4> --caption-file cap.txt --publish          posts it as a trial reel
  python ig_post.py --plan batch.json --publish                           several versions of one video
  python ig_post.py --check                                               is Instagram connected? (read-only)
  python ig_post.py --renew                                               renew the token (see instagram.py)

A plan is a list, or an object with shared fields and a list:
  {"group": "espresso-dial-in", "hook_pattern": "You can now", "caption": "...",
   "items": [{"video": "out/dial-in-v1.mp4"}, {"video": "out/dial-in-v2.mp4", "trial": "manual"}]}
Per item: video, caption or caption_file, trial (auto|manual), cover_ms, group, hook_pattern.

Options:
  --trial auto|manual   auto (default): a trial reel that Instagram moves to your followers by itself if it does
                        well. manual: a trial reel you share to followers yourself in the app.
  --public-reel         a NORMAL reel straight to followers. Only when the creator asks for one, for that post.
                        A plan cannot ask for this on its own.
  --group NAME          ties versions of one video together in the ledger (default: the plan's group, else the
                        first video's file name)
  --hook-pattern TEXT   the hook-bank pattern the script used, saved in the ledger
  --cover-ms N          cover frame, milliseconds into the video (default 0)
  --publish             without it nothing leaves this computer except read-only account checks
  --offline             dry run without asking Meta anything (no token, quota or trial count from Meta)
  --allow-duplicate     post a file the ledger already shows as posted

What was learned the hard way, and is built in:
  - Trial settings only stick when Meta fetches the video from a URL. A direct upload quietly drops them and the
    reel goes to followers. So the file is served from this computer for the minute Meta needs, through a
    temporary cloudflared tunnel (random https://*.trycloudflare.com host and a random path; one file, nothing
    else), and both shut down right after.
  - After each post the reel is read back from Meta. A trial reads back as not shared to feed. If one comes back
    shared to feed, the batch stops: the rest would most likely go public too. Archive that one in the app.
  - Meta has a separate, unpublished daily cap on trial reels through the API (seen between about 4 and 13 a
    day, often 10, on a rolling window). The script counts the last 24 hours from the ledger, warns above 10,
    and stops the batch the moment Meta refuses one, so the rest are not uploaded for nothing. Rerun later:
    posted files are skipped.
  - A file already in the ledger as posted (same path, same size and time stamp) is skipped, so a rerun after a
    failure never posts twice. A re-rendered file counts as new.
  - Meta refuses reels outside 3 s to 15 min, over 300 MB or 25 Mbps, wider than 1920 px, outside 23-60 fps, or
    with audio that is not AAC at 48 kHz or less. The script makes a copy with the index at the front and scales
    4K or over-bitrate files down to 1920 px before checking.
  - The token's data access runs out about 90 days after it was granted; a warning shows 14 days ahead.

Every published post is one line in <workspace>/posts/ledger.jsonl (shape in CONTRACTS.md). Dry runs write nothing.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import instagram  # noqa: E402

TRIAL = {"auto": "SS_PERFORMANCE", "manual": "MANUAL"}
TRIAL_WARN_24H = 10
TRIAL_CAP_SUBCODE = 2207078
DUPLICATE_FALLBACK_H = 48
CAPTION_MAX, HASHTAGS_MAX = 2200, 30

FIX = {
    "ffmpeg": "ffmpeg is not installed (it checks and prepares the video). Install it, then open a new terminal: "
              "Windows `winget install Gyan.FFmpeg`, Mac `brew install ffmpeg`, Linux `sudo apt install ffmpeg`.",
    "cloudflared": "cloudflared is not installed (it lets Meta fetch the video from this computer for a minute). "
                   "Install it, then open a new terminal: Windows `winget install --id Cloudflare.cloudflared`, "
                   "Mac `brew install cloudflared`, Linux: https://developers.cloudflare.com/cloudflare-one/"
                   "connections/connect-networks/downloads/",
}


class NotATrial(Exception):
    """Stops the batch: Meta posted a trial to followers, so the next ones would most likely go public too."""


class TrialCapReached(Exception):
    """Stops the batch: Meta's trial-reel cap for the API is reached."""


# ---- tools ----------------------------------------------------------------------------------------------------------

def find_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    if name == "cloudflared" and os.name == "nt":
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
            if base and (Path(base) / "cloudflared" / "cloudflared.exe").exists():
                return str(Path(base) / "cloudflared" / "cloudflared.exe")
    return None


def missing_tools(publish: bool) -> list[str]:
    need = ["ffmpeg", "ffprobe"] + (["cloudflared"] if publish else [])
    return [t for t in need if not find_tool(t)]


# ---- the video ------------------------------------------------------------------------------------------------------

def probe(video: Path) -> dict:
    out = subprocess.run([find_tool("ffprobe") or "ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate"
                          ":format=duration,size,bit_rate", "-of", "json", str(video)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe could not read {video.name}: {out.stderr.strip()[:200]}")
    return json.loads(out.stdout)


def describe(info: dict) -> str:
    fmt = info.get("format", {})
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    fps = ""
    try:
        n, d = (int(x) for x in v.get("avg_frame_rate", "0/0").split("/"))
        fps = f", {n / d:.0f} fps" if d else ""
    except ValueError:
        pass
    mb = int(fmt.get("size", 0)) / 1_048_576
    return (f"{float(fmt.get('duration', 0)):.1f} s, {v.get('width')}x{v.get('height')} {v.get('codec_name')}{fps}, "
            f"{'audio ' + a['codec_name'] if a else 'no audio'}, {mb:.1f} MB")


def problems(info: dict) -> list[str]:
    """What Meta would refuse, in plain words. Empty list = fine."""
    fmt = info.get("format", {})
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    bad = []
    dur = float(fmt.get("duration", 0) or 0)
    if not 3 <= dur <= 900:
        bad.append(f"length {dur:.1f} s (Instagram takes 3 s to 15 min)")
    if int(fmt.get("size", 0) or 0) > 300 * 1024 * 1024:
        bad.append("file over 300 MB")
    if int(fmt.get("bit_rate", 0) or 0) > 25_000_000:
        bad.append("bitrate over 25 Mbps")
    if not v or v.get("codec_name") not in ("h264", "hevc"):
        bad.append(f"video codec {v and v.get('codec_name')} (needs H.264 or HEVC)")
    elif max(v.get("width", 0), v.get("height", 0)) > 1920:
        bad.append(f"{v['width']}x{v['height']} (largest side at most 1920 px)")
    if v:
        try:
            n, d = (int(x) for x in v.get("avg_frame_rate", "0/0").split("/"))
            if d and not 23 <= n / d <= 60:
                bad.append(f"{n / d:.2f} fps (23 to 60)")
        except ValueError:
            pass
        if v.get("width") and v.get("height") and v["width"] > v["height"]:
            bad.append(f"{v['width']}x{v['height']} is landscape; reels are shown 9:16 (1080x1920), so it will "
                       "sit in a band in the middle")
    if a and (a.get("codec_name") != "aac" or int(a.get("sample_rate", 0) or 0) > 48000):
        bad.append(f"audio {a.get('codec_name')} {a.get('sample_rate')} Hz (needs AAC at 48 kHz or less)")
    return bad


def blocking(bad: list[str]) -> list[str]:
    return [b for b in bad if "landscape" not in b]


def prepare(video: Path, tmpdir: str) -> Path:
    """A copy Meta will take: index (moov) at the front; 4K or over-bitrate masters scaled to 1920 px."""
    info = probe(video)
    v = next((s for s in info["streams"] if s.get("codec_type") == "video"), {})
    out = Path(tmpdir) / "reel.mp4"
    too_big = (max(v.get("width", 0), v.get("height", 0)) > 1920
               or int(info["format"].get("bit_rate", 0) or 0) > 25_000_000)
    if too_big:
        print("  scaling down to fit 1920 px ...", flush=True)
        codec = ["-vf", "scale=w='if(gt(iw,ih),1920,-2)':h='if(gt(iw,ih),-2,1920)':flags=lanczos",
                 "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-maxrate", "20M", "-bufsize", "40M",
                 "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    else:
        codec = ["-c", "copy", "-map", "0"]
    res = subprocess.run([find_tool("ffmpeg") or "ffmpeg", "-v", "error", "-y", "-i", str(video), *codec,
                          "-movflags", "+faststart", str(out)], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg could not prepare {video.name}: {res.stderr.strip()[:200]}")
    return out


# ---- the tunnel -----------------------------------------------------------------------------------------------------

class OneFile(http.server.SimpleHTTPRequestHandler):
    """Serves exactly one file at one secret path; everything else is a 404."""

    def __init__(self, *a, secret_path, file, **kw):
        self.secret_path, self.file = secret_path, file
        super().__init__(*a, directory=str(file.parent), **kw)

    def translate_path(self, path):
        if urllib.parse.urlsplit(path).path == self.secret_path:
            return str(self.file)
        return str(self.file.parent / "_nothing_here_")

    def list_directory(self, path):
        self.send_error(404)

    def log_message(self, *a):
        pass


class PublicFile:
    """One file at https://<random>.trycloudflare.com/<random>/reel.mp4 for as long as the with-block runs."""

    def __init__(self, file: Path):
        self.file = Path(file)
        self.secret_path = f"/{secrets.token_urlsafe(24)}/reel.mp4"

    def __enter__(self):
        handler = functools.partial(OneFile, secret_path=self.secret_path, file=self.file)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        port = self.httpd.server_address[1]
        self.proc = subprocess.Popen([find_tool("cloudflared") or "cloudflared", "tunnel", "--no-autoupdate",
                                      "--url", f"http://127.0.0.1:{port}"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        host, deadline = None, time.time() + 60
        while time.time() < deadline and not host:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", self.proc.stderr.readline() or "")
            host = m and m.group(0)
        if not host:
            self.__exit__()
            raise RuntimeError("cloudflared gave no tunnel address within 60 s")
        threading.Thread(target=lambda: [None for _ in self.proc.stderr], daemon=True).start()  # keep the pipe drained
        self.url = host + self.secret_path
        for _ in range(30):  # a new tunnel host takes a few seconds to resolve
            try:
                with urllib.request.urlopen(urllib.request.Request(self.url, method="HEAD"), timeout=10) as r:
                    if r.status == 200:
                        return self
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(2)
        self.__exit__()
        raise RuntimeError("the tunnel address never answered")

    def __exit__(self, *exc):
        if getattr(self, "proc", None):
            self.proc.terminate()
        if getattr(self, "httpd", None):
            self.httpd.shutdown()


# ---- ledger ---------------------------------------------------------------------------------------------------------

def ledger_path() -> Path:
    return common.home() / "posts" / "ledger.jsonl"


def read_ledger() -> list[dict]:
    path = ledger_path()
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def append_ledger(row: dict) -> None:
    path = ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def resolve_video(video: str) -> Path:
    p = Path(video).expanduser()
    if p.is_absolute() or p.exists():
        return p.resolve()
    return (common.home() / p).resolve()


def ledger_file_name(p: Path) -> str:
    try:
        return p.relative_to(common.home().resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def _when(row: dict) -> datetime | None:
    try:
        at = datetime.fromisoformat(str(row.get("posted_at", "")).replace("Z", "+00:00"))
        return at if at.tzinfo else at.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def recent_trial_count(rows: list[dict], hours: int = 24) -> int:
    now = datetime.now(timezone.utc)
    n = 0
    for r in rows:
        if r.get("platform") != "instagram" or not r.get("published") or r.get("kind") != "trial":
            continue
        at = _when(r)
        if at and timedelta(0) <= now - at <= timedelta(hours=hours):
            n += 1
    return n


def find_published_duplicate(video: Path, rows: list[dict]) -> dict | None:
    """The latest ledger line that posted this same file to Instagram, or None. A re-rendered file is new."""
    key = os.path.normcase(str(video))
    st = video.stat() if video.exists() else None
    for r in reversed(rows):
        if r.get("platform") != "instagram" or not r.get("published") or not r.get("file"):
            continue
        if os.path.normcase(str(resolve_video(r["file"]))) != key:
            continue
        if "size" in r and "mtime_ns" in r:
            return r if st and r["size"] == st.st_size and r["mtime_ns"] == st.st_mtime_ns else None
        at = _when(r)  # a line the creator added by hand: same path within 48 h counts as a repeat
        if at and datetime.now(timezone.utc) - at <= timedelta(hours=DUPLICATE_FALLBACK_H):
            return r
        return None
    return None


def is_trial_cap_error(err: Exception) -> bool:
    if isinstance(err, instagram.ApiError) and err.subcode == TRIAL_CAP_SUBCODE:
        return True
    return "maximum number of trial reels" in str(err).lower()


# ---- posting --------------------------------------------------------------------------------------------------------

def wait_finished(container: str, timeout: int = 900) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = instagram.call("GET", f"/{container}", fields="status_code,status")
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Meta could not process the video ({code}): {st.get('status')}")
        time.sleep(5)
    raise RuntimeError("Meta was still processing the video after 15 minutes")


def post(item: dict, user_id: str) -> dict:
    """Publish one item. Returns its ledger line (already written). Raises NotATrial / TrialCapReached."""
    src: Path = item["path"]
    trial = item["trial"]
    params = {"media_type": "REELS", "caption": item["caption"], "share_to_feed": "true",
              "thumb_offset": str(item.get("cover_ms", 0))}
    if trial != "off":
        params["trial_params"] = json.dumps({"graduation_strategy": TRIAL[trial]})
    st = src.stat()
    with tempfile.TemporaryDirectory() as tmp:
        ready = prepare(src, tmp)
        bad = blocking(problems(probe(ready)))
        if bad:
            raise RuntimeError("; ".join(bad))
        # Every post goes by URL: direct uploads drop trial settings without saying so.
        with PublicFile(ready) as pub:
            print("  Meta is fetching the video through the tunnel ...", flush=True)
            container = instagram.call("POST", f"/{user_id}/media", video_url=pub.url, **params)["id"]
            wait_finished(container)  # inside: the tunnel stays up until Meta has the file
    print(f"  ready on Meta's side ({container})", flush=True)
    try:
        media = instagram.call("POST", f"/{user_id}/media_publish", creation_id=container)["id"]
    except instagram.ApiError as e:
        if trial != "off" and is_trial_cap_error(e):
            raise TrialCapReached(str(e)) from None
        raise
    got = instagram.call("GET", f"/{media}", fields="permalink,is_shared_to_feed")
    on_feed = got.get("is_shared_to_feed")
    went_public = trial == "off" or on_feed is not False
    row = {"posted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "platform": "instagram",
           "id": media, "permalink": got.get("permalink", ""), "file": ledger_file_name(src),
           "caption": item["caption"], "group": item["group"], "kind": "feed" if went_public else "trial",
           "hook_pattern": item.get("hook_pattern", ""), "published": True,
           "trial_mode": trial, "on_feed": on_feed, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    if trial != "off" and went_public:
        row["note"] = "asked for a trial reel; Meta posted it to followers"
    append_ledger(row)
    print(f"  posted: {row['permalink']}", flush=True)
    # A trial reads back is_shared_to_feed false (share_to_feed=true is asked for all the same). Anything else
    # means it went to followers.
    if trial != "off" and on_feed is not False:
        raise NotATrial(f"{row['permalink']} came back shared to your followers: it is NOT a trial. "
                        "Archive it in the Instagram app if you don't want it on your profile.")
    return row


# ---- the run --------------------------------------------------------------------------------------------------------

def load_items(a: argparse.Namespace) -> list[dict]:
    shared: dict = {}
    if a.plan:
        plan_path = Path(a.plan)
        data = json.loads(plan_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            shared = {k: data[k] for k in ("group", "hook_pattern", "caption", "caption_file", "trial", "cover_ms")
                      if k in data}
            raw = data.get("items", [])
        else:
            raw = data
        items = [{**shared, **it} for it in raw]
        for it in items:
            if it.get("caption_file") and not it.get("caption"):
                cf = Path(it["caption_file"])
                cf = cf if cf.is_absolute() else (plan_path.parent / cf if (plan_path.parent / cf).exists() else cf)
                it["caption"] = cf.read_text(encoding="utf-8").strip()
    elif a.video:
        cap = Path(a.caption_file).read_text(encoding="utf-8").strip() if a.caption_file else a.caption
        items = [{"video": a.video, "caption": cap, "trial": a.trial, "cover_ms": a.cover_ms}]
    else:
        return []
    for it in items:
        it.setdefault("trial", a.trial)
        if a.group:
            it["group"] = a.group
        if a.hook_pattern:
            it["hook_pattern"] = a.hook_pattern
    default_group = re.sub(r"[^a-z0-9]+", "-", Path(items[0]["video"]).stem.lower()).strip("-") if items else ""
    for it in items:
        it.setdefault("group", default_group)
        it.setdefault("hook_pattern", "")
        it["caption"] = (it.get("caption") or "").strip()
        it["path"] = resolve_video(it["video"])
    return items


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", nargs="?")
    ap.add_argument("--plan")
    ap.add_argument("--caption", default="")
    ap.add_argument("--caption-file")
    ap.add_argument("--trial", choices=sorted(TRIAL), default="auto")
    ap.add_argument("--public-reel", action="store_true")
    ap.add_argument("--group")
    ap.add_argument("--hook-pattern")
    ap.add_argument("--cover-ms", type=int, default=0)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--allow-duplicate", action="store_true")
    ap.add_argument("--check", action="store_true", help="read-only: is Instagram connected?")
    ap.add_argument("--renew", action="store_true", help="renew the token (see instagram.py)")
    a = ap.parse_args(argv)
    if a.renew:
        return instagram.renew()
    if a.check:
        return instagram.main(["--check"])
    if a.publish and a.offline:
        ap.error("--offline is for dry runs only")

    items = load_items(a)
    if not items:
        ap.error("give a video or --plan")

    # Trial reels unless --public-reel is on the command line. A plan cannot ask for a public reel by itself.
    for it in items:
        if a.public_reel:
            it["trial"] = "off"
        elif it.get("trial") not in TRIAL:
            print(f"{it['video']}: trial must be auto or manual. A normal reel to followers needs --public-reel "
                  "on the command line.")
            return 2

    gone = missing_tools(a.publish)
    if "ffmpeg" in gone or "ffprobe" in gone:
        print(FIX["ffmpeg"])
    if "cloudflared" in gone:
        print(FIX["cloudflared"])
    if gone:
        return 2
    if not a.publish and not find_tool("cloudflared"):
        print("note: " + FIX["cloudflared"] + " (needed to post, not for this dry run)")

    mode = "PUBLISH" if a.publish else "DRY RUN (nothing is uploaded or posted)"
    print(f"{len(items)} video(s), {mode}")

    # 1. Local checks: file, caption, duplicate guard, what Meta would refuse.
    ledger = read_ledger()
    ready: list[dict] = []
    blocked = 0
    for i, it in enumerate(items, 1):
        name = it["path"].name
        kind = "normal reel to followers" if it["trial"] == "off" else f"trial ({it['trial']})"
        print(f"[{i}/{len(items)}] {name}  {kind}, group {it['group']}")
        if not it["path"].exists():
            print(f"  NOT FOUND: {it['path']}")
            blocked += 1
            continue
        dup = None if a.allow_duplicate else find_published_duplicate(it["path"], ledger)
        if dup:
            print(f"  SKIPPED: already posted {dup.get('posted_at')} {dup.get('permalink', '')} "
                  "(--allow-duplicate posts it again)")
            continue
        issues = []
        if not it["caption"]:
            issues.append("no caption")
        if len(it["caption"]) > CAPTION_MAX:
            issues.append(f"caption is {len(it['caption'])} characters (at most {CAPTION_MAX})")
        if it["caption"].count("#") > HASHTAGS_MAX:
            issues.append(f"more than {HASHTAGS_MAX} hashtags")
        try:
            info = probe(it["path"])
            print(f"  {describe(info)}")
            with tempfile.TemporaryDirectory() as tmp:
                prepared = probe(prepare(it["path"], tmp))
            bad = problems(prepared)
            for b in bad:
                if b not in blocking(bad):
                    print(f"  note: {b}")
            issues += blocking(bad)
        except (RuntimeError, ValueError, OSError) as e:
            issues.append(str(e))
        first = it["caption"].splitlines()[0] if it["caption"] else ""
        more = "..." if len(first) > 90 or len(it["caption"].splitlines()) > 1 else ""
        print(f"  caption: {first[:90]}{more}")
        if issues:
            print("  PROBLEM: " + "; ".join(issues))
            blocked += 1
            continue
        print("  file and caption OK")
        ready.append(it)

    # 2. Account checks (read-only): token, trial count, quota.
    acct = instagram.account()
    trials_24h = recent_trial_count(ledger)
    batch_trials = sum(1 for it in ready if it["trial"] != "off")
    print(f"ledger: {trials_24h} trial reel(s) posted in the last 24 hours")
    if batch_trials and trials_24h + batch_trials > TRIAL_WARN_24H:
        print(f"WARNING: {trials_24h} in the last 24 h + {batch_trials} here is over {TRIAL_WARN_24H}. Meta's "
              "unpublished cap on API trial reels is often about 10 a day; the batch stops if Meta refuses one.")
    left = None
    if a.offline:
        print("account: not checked (--offline)")
    elif not acct:
        print(instagram.NOT_SET_UP)
        if a.publish:
            return 2
    else:
        try:
            st = instagram.token_status()
            warn = instagram.expiry_warning(st)
            if warn:
                print("WARNING: " + warn)
            if not st["valid"]:
                return 2
            q = instagram.call("GET", f"/{acct[1]}/content_publishing_limit",
                               fields="config,quota_usage")["data"][0]
            left = q["config"]["quota_total"] - q["quota_usage"]
            print(f"account: token OK; {left} API posts left in the last 24 hours")
        except (instagram.ApiError, KeyError, IndexError) as e:
            print(f"account: could not check with Meta: {e}")
            if a.publish:
                return 1

    if not a.publish:
        print(f"\nDry run done: {len(ready)} ready, {blocked} with problems. Nothing was uploaded or posted. "
              "To post, run the same command with --publish.")
        return 1 if blocked else 0
    if blocked:
        print(f"\nNot posting: {blocked} video(s) have problems. Fix them, or take them out of the plan, and run "
              "again.")
        return 1
    if not ready:
        print("Nothing left to post.")
        return 0
    if left is not None and len(ready) > left:
        print(f"Not posting: {len(ready)} videos but only {left} API posts left in the last 24 hours.")
        return 1

    # 3. Publish, one at a time.
    failed = 0
    for pos, it in enumerate(ready):
        print(f"[{pos + 1}/{len(ready)}] {it['path'].name}  posting ...", flush=True)
        try:
            post(it, acct[1])
        except NotATrial as e:
            print(f"  STOPPED: {e}")
            return 3
        except TrialCapReached as e:
            print(f"  STOPPED (trial cap): {e}\n  {len(ready) - pos} video(s) not posted. Run the same command "
                  "again in about a day; posted ones are skipped.")
            return 4
        except Exception as e:  # one bad video should not stop the rest
            if it["trial"] != "off" and is_trial_cap_error(e):
                print(f"  STOPPED (trial cap): {e}\n  {len(ready) - pos} video(s) not posted. Run the same "
                      "command again in about a day; posted ones are skipped.")
                return 4
            failed += 1
            print(f"  FAILED: {e}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
