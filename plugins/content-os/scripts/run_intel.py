"""Fetch everything the morning brief needs. Works the same on Windows, macOS and Linux.

  python run_intel.py           radar, collect.py (own posts' numbers), then the fetchers side by side, then memory.py build
  python run_intel.py --where   print the workspace path and whether it has a profile

Prints one line per source and always exits 0: a dead source shows up as
status error in its cache file, it never stops the brief.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import cache_dir, get, home, radar_enabled, write_result  # noqa: E402

RADAR = HERE / "radar.py"
INTEL = HERE / "intel"
RADAR_TIMEOUT = 180
FETCH_TIMEOUT = 360
COLLECT = HERE / "collect.py"
COLLECT_TIMEOUT = 180
FETCHERS = {  # script -> the cache files it writes
    "fetch_news.py": ["news"],
    "fetch_hn.py": ["hn"],
    "fetch_youtube.py": ["youtube"],
    "fetch_github.py": ["github"],
    "fetch_outliers.py": ["outliers", "shorts"],
}
CHILD_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run(script: Path, args: list[str], timeout: int) -> tuple[int | None, str]:
    """(exit code or None on timeout, combined output)."""
    try:
        p = subprocess.run([sys.executable, str(script), *args], capture_output=True,
                           timeout=timeout, env=CHILD_ENV, cwd=str(HERE))
        out = (p.stdout + p.stderr).decode("utf-8", "replace")
        return p.returncode, out
    except subprocess.TimeoutExpired as e:
        return None, ((e.stdout or b"") + (e.stderr or b"")).decode("utf-8", "replace")
    except Exception as e:
        return 1, str(e)


def last_line(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return lines[-1][:160] if lines else ""


def run_radar(profile: dict) -> None:
    if not radar_enabled(profile):
        print("radar: off in profile")
        return
    if not RADAR.exists():
        print("radar: skipped - scripts/radar.py not found")
        return
    start = time.time()
    code, out = run(RADAR, [], RADAR_TIMEOUT)
    if code is None:
        print(f"radar: timed out after {RADAR_TIMEOUT}s")
    elif code != 0:
        print(f"radar: failed (exit {code}) - {last_line(out)}")
    else:
        print(f"radar: ran in {time.time() - start:.0f}s - {last_line(out)}")


def run_collect() -> None:
    """Snapshot the numbers of the creator's own posts (collect.py). Never stops the brief."""
    if not COLLECT.exists():
        return
    code, out = run(COLLECT, [], COLLECT_TIMEOUT)
    if code is None:
        print(f"stats: timed out after {COLLECT_TIMEOUT}s")
    for line in out.splitlines():
        if line.strip():
            print(line.strip()[:200])


def run_fetcher(script: str, sources: list[str], start: float) -> tuple[list[str], dict[str, str]]:
    """(the fetcher's status lines, {source: why} for any cache file it failed to write)."""
    code, out = run(INTEL / script, [], FETCH_TIMEOUT)
    lines = [l.strip() for l in out.splitlines() if any(l.startswith(f"{s}: ") for s in sources)]
    failed = {}
    for s in sources:
        f = cache_dir() / f"{s}.json"
        if not (f.exists() and f.stat().st_mtime >= start - 1):
            failed[s] = (f"timed out after {FETCH_TIMEOUT}s" if code is None
                         else f"crashed (exit {code}): {last_line(out)}")
    return lines, failed


def main() -> None:
    ws = home()
    profile_path = ws / "profile.json"
    if "--where" in sys.argv:
        print(f"workspace: {ws}")
        print(f"profile: {'found' if profile_path.exists() else 'missing - run /content-os:setup'}")
        return
    if not profile_path.exists():
        print(f"No profile found at {profile_path}. Run /content-os:setup first.")
        return
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    print(f"workspace: {ws}")
    if get(profile, "modules.morning_intel", True) is False:
        print("morning intel: off (modules.morning_intel)")
        return
    run_radar(profile)
    run_collect()
    start = time.time()
    with ThreadPoolExecutor(max_workers=len(FETCHERS)) as pool:
        futures = [pool.submit(run_fetcher, s, srcs, start) for s, srcs in FETCHERS.items()]
        results = [f.result() for f in futures]
    for lines, failed in results:
        for line in lines:
            print(line)
        for source, why in failed.items():  # a fetcher that died or hung still leaves an honest cache file
            write_result(source, "error", [], why)
    code, out = run(INTEL / "memory.py", ["build"], 120)
    print(last_line(out) if code is not None else "memory: error - timed out")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"run_intel: error - {str(e)[:200]}")
    sys.exit(0)
