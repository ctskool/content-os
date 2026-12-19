"""News from the creator's own RSS / Atom feeds (profile: intel.news_feeds).

Keeps posts from the last WINDOW_DAYS days. Each feed is {"name", "url"} or a
bare URL string. Status: ok when every feed parsed, stale when some failed,
error when all failed, off when the source is switched off or has no feeds.
"""
from __future__ import annotations

import html
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import get, http_get, load_profile, write_result  # noqa: E402

SOURCE = "news"
WINDOW_DAYS = 3
MAX_PER_FEED = 15
FEED_HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; content-os feed reader)",
                "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"}


def strip_html(text: str, limit: int = 300) -> str:
    text = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", text or "", flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()[:limit]


def local(tag: str) -> str:
    """'{http://www.w3.org/2005/Atom}entry' -> 'entry'."""
    return tag.rsplit("}", 1)[-1].lower()


def child(el: ET.Element, *names: str) -> ET.Element | None:
    for c in el:
        if local(c.tag) in names:
            return c
    return None


def text_of(el: ET.Element, *names: str) -> str:
    c = child(el, *names)
    return "".join(c.itertext()).strip() if c is not None else ""


def parse_date(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)  # RSS: "Tue, 05 Jan 2026 14:00:00 GMT"
    except Exception:
        try:  # Atom / dc:date: ISO 8601
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def parse_xml(raw: bytes) -> ET.Element:
    try:
        return ET.fromstring(raw)
    except ET.ParseError:
        # HTML entities such as &nbsp; are not legal XML; blank them and retry
        text = raw.decode("utf-8", "replace")
        text = re.sub(r"&(?!amp;|lt;|gt;|quot;|apos;|#)\w+;", " ", text)
        return ET.fromstring(text.encode("utf-8"))


def feed_items(name: str, url: str, cutoff: datetime) -> list[dict]:
    root = parse_xml(http_get(url, headers=FEED_HEADERS))
    entries = [e for e in root.iter() if local(e.tag) in ("item", "entry")]
    out = []
    for e in entries:
        when = parse_date(text_of(e, "pubdate", "published", "updated", "date"))
        if when is None or when < cutoff:
            continue
        link = text_of(e, "link")
        if not link:  # Atom: <link rel="alternate" href="..."/>
            links = [c for c in e if local(c.tag) == "link"]
            alt = next((c for c in links if c.get("rel", "alternate") == "alternate"), None)
            link = (alt if alt is not None else (links[0] if links else ET.Element("x"))).get("href", "")
        out.append({
            "feed": name,
            "title": strip_html(text_of(e, "title"), 200),
            "summary": strip_html(text_of(e, "description", "summary", "content", "encoded"), 300),
            "url": link.strip(),
            "date": when.astimezone(timezone.utc).strftime("%Y-%m-%d"),
        })
    out.sort(key=lambda i: i["date"], reverse=True)
    return out[:MAX_PER_FEED]


def main() -> None:
    profile = load_profile()
    if get(profile, "intel.sources.news", True) is False:
        write_result(SOURCE, "off", [], "switched off in profile (intel.sources.news)")
        return
    feeds = []
    for f in get(profile, "intel.news_feeds", []) or []:
        if isinstance(f, str):
            feeds.append((f, f))
        elif isinstance(f, dict) and f.get("url"):
            feeds.append((f.get("name") or f["url"], f["url"]))
    if not feeds:
        write_result(SOURCE, "off", [], "no feeds in profile (intel.news_feeds)")
        return
    cutoff = datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)
    items, errors = [], []
    for name, url in feeds:
        try:
            items += feed_items(name, url, cutoff)
        except Exception as e:
            errors.append(f"{name}: {str(e)[:100]}")
    items.sort(key=lambda i: i["date"], reverse=True)
    status = "ok" if not errors else ("error" if len(errors) == len(feeds) else "stale")
    write_result(SOURCE, status, items, "; ".join(errors))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        pass
    except Exception as e:
        write_result(SOURCE, "error", [], str(e)[:200])
    sys.exit(0)
