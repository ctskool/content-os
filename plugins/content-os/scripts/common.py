"""Shared helpers for every Content OS script. Standard library only.

Where things live
  Workspace  the folder the creator works in. Holds profile.json, hook-bank.md,
             briefs/, radar/, cache/ and state/. Found in this order: the
             CONTENT_OS_HOME environment variable, ~/.content-os/home.txt
             (written by setup), the current folder if it has a profile.json,
             else ~/content-os-workspace.
  Keys       ~/.content-os/.env, one NAME=value per line. Never in the workspace,
             so a creator can share or back up the workspace safely.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CONFIG_DIR = Path.home() / ".content-os"
ENV_FILE = CONFIG_DIR / ".env"
HOME_FILE = CONFIG_DIR / "home.txt"
USER_AGENT = "content-os/0.1 (+https://github.com/ctskool/content-os)"

for _stream in (sys.stdout, sys.stderr):  # Windows consoles choke on non-ASCII titles
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def home() -> Path:
    if os.environ.get("CONTENT_OS_HOME"):
        return Path(os.environ["CONTENT_OS_HOME"]).expanduser()
    if HOME_FILE.exists():
        text = HOME_FILE.read_text(encoding="utf-8").strip()
        if text:
            return Path(text).expanduser()
    if (Path.cwd() / "profile.json").exists():
        return Path.cwd()
    return Path.home() / "content-os-workspace"


def env(name: str) -> str | None:
    """A key: the process environment first, then ~/.content-os/.env."""
    if os.environ.get(name):
        return os.environ[name]
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith(f"{name}="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
                return value or None
    return None


def load_profile() -> dict:
    path = home() / "profile.json"
    if not path.exists():
        print(f"No profile found at {path}. Run the setup skill first (/content-os:setup).")
        sys.exit(2)
    return json.loads(path.read_text(encoding="utf-8"))


def get(profile: dict, dotted: str, default=None):
    """get(profile, 'radar.queries', []) -> the value, or the default when missing or empty."""
    node = profile
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return default if node in (None, "", [], {}) else node


def radar_enabled(profile: dict) -> bool:
    """The standalone module and its inclusion in the morning brief are separate choices."""
    return (get(profile, "modules.outlier_radar", True) is not False
            and get(profile, "intel.sources.radar", True) is not False)


def today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def cache_dir(day: str | None = None) -> Path:
    d = home() / "cache" / (day or today())
    d.mkdir(parents=True, exist_ok=True)
    return d


def state_dir() -> Path:
    d = home() / "state"
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_result(source: str, status: str, items: list, error: str = "") -> Path:
    """Every fetcher ends here. status: ok | stale | error | off."""
    out = cache_dir() / f"{source}.json"
    out.write_text(json.dumps({
        "source": source,
        "status": status,
        "error": error,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "items": items,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{source}: {status} ({len(items)} items)" + (f" - {error}" if error else ""))
    return out


def load_cache(source: str, day: str | None = None) -> dict:
    path = cache_dir(day) / f"{source}.json"
    if not path.exists():
        return {"source": source, "status": "missing", "error": "", "items": []}
    return json.loads(path.read_text(encoding="utf-8"))


def http_get(url: str, headers: dict | None = None, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


def http_json(url: str, headers: dict | None = None, timeout: int = 30):
    return json.loads(http_get(url, headers, timeout).decode("utf-8"))
