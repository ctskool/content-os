"""The one module that talks to Meta (Instagram Graph API, Facebook Login path). Standard library only.

  import instagram
  instagram.account()                                        # (token, user_id), or None when not set up
  instagram.call("GET", "/<id>/media", fields="id,caption")  # dict; raises instagram.ApiError

Command line (both read-only except --renew, which only rewrites ~/.content-os/.env):
  python instagram.py --check     is Instagram connected? Token valid, days left, account name, posts left today
  python instagram.py --renew     turn the user token in IG_ACCESS_TOKEN into a Page token that does not expire,
                                  and fill IG_USER_ID if it is empty

Keys, in ~/.content-os/.env (the creator pastes them in; nothing here ever prints one):
  IG_ACCESS_TOKEN   a Page access token for the Facebook Page linked to the Instagram account
  IG_USER_ID        the Instagram account's id (a number, not the @handle)
  META_APP_ID       the Meta app's id         } only for --renew, to swap a short-lived user token
  META_APP_SECRET   the Meta app's secret     } for a long-lived one

The token goes only to graph.facebook.com. Every error keeps Meta's message and codes and never the token.

The Page token made from a long-lived user token has no expiry date, but Meta stops its data access about 90 days
after the user granted it. token_status() reads that date; ig_post.py warns 14 days ahead. To renew: make a new
user token in Graph API Explorer, paste it over IG_ACCESS_TOKEN, run --renew.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

API_VERSION = "v26.0"
GRAPH = f"https://graph.facebook.com/{API_VERSION}"
WARN_DAYS = 14
TIMEOUT = 60

NOT_SET_UP = ("Instagram is not connected: IG_ACCESS_TOKEN and IG_USER_ID are not both in ~/.content-os/.env. "
              "Run /content-os:setup and choose Instagram.")


class ApiError(RuntimeError):
    """A refused or failed Meta call. Carries Meta's message and codes, never the token."""

    def __init__(self, message: str, *, http_code: int | None = None, code: int | None = None,
                 subcode: int | None = None, kind: str | None = None, fbtrace_id: str | None = None):
        super().__init__(message)
        self.http_code = http_code
        self.code = code
        self.subcode = subcode
        self.kind = kind            # Meta's error "type", e.g. OAuthException
        self.fbtrace_id = fbtrace_id


def account() -> tuple[str, str] | None:
    """(token, user_id) from the keys file or the environment, or None when either is missing."""
    token, user_id = common.env("IG_ACCESS_TOKEN"), common.env("IG_USER_ID")
    if not token or not user_id:
        return None
    return token, user_id


def _scrub(text: str, *secrets: str | None) -> str:
    text = re.sub(r"(access_token|input_token|fb_exchange_token|client_secret)=[^&\s\"']+", r"\1=***", text)
    for s in secrets:
        if s:
            text = text.replace(s, "***")
    return text


def _request(method: str, path: str, token: str, params: dict) -> dict:
    method = method.upper()
    if not path.startswith("/"):
        path = "/" + path
    sent = {k: v for k, v in params.items() if v is not None}
    sent["access_token"] = token
    body = urllib.parse.urlencode(sent)
    headers = {"User-Agent": common.USER_AGENT}
    if method == "GET":
        req = urllib.request.Request(f"{GRAPH}{path}?{body}", method="GET", headers=headers)
    else:
        req = urllib.request.Request(f"{GRAPH}{path}", data=body.encode("utf-8"), method=method, headers=headers)
    hidden = [token, sent.get("client_secret"), sent.get("fb_exchange_token"), sent.get("input_token")]
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            raw = res.read()
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8", errors="replace")).get("error", {})
        except (ValueError, AttributeError):
            err = {}
        if not isinstance(err, dict):
            err = {}
        msg = err.get("message") or f"HTTP {e.code}"
        user_msg = err.get("error_user_msg")
        if user_msg and user_msg not in msg:
            msg = f"{msg} ({user_msg})"
        raise ApiError(_scrub(f"{method} {path} -> HTTP {e.code}: {msg}", *hidden),
                       http_code=e.code, code=err.get("code"), subcode=err.get("error_subcode"),
                       kind=err.get("type"), fbtrace_id=err.get("fbtrace_id")) from None
    except (urllib.error.URLError, OSError) as e:
        reason = getattr(e, "reason", None) or e
        raise ApiError(_scrub(f"{method} {path} -> could not reach Meta: {type(e).__name__}: {reason}", *hidden)) from None
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        raise ApiError(f"{method} {path} -> Meta sent something that is not JSON") from None


def call(method: str, path: str, **params) -> dict:
    """GET or POST graph.facebook.com/<version><path> with the creator's token. Raises ApiError."""
    acct = account()
    if not acct:
        raise ApiError(NOT_SET_UP)
    return _request(method, path, acct[0], params)


# ---- token ----------------------------------------------------------------------------------------------------------

def token_status() -> dict:
    """{'valid': bool, 'type': 'PAGE'|'USER'|..., 'data_access_days': int|None, 'expires_days': int|None,
    'scopes': [...]} from Meta's token debugger. Raises ApiError when Meta can't be asked."""
    acct = account()
    if not acct:
        raise ApiError(NOT_SET_UP)
    d = call("GET", "/debug_token", input_token=acct[0]).get("data", {})
    now = datetime.now(timezone.utc).timestamp()

    def days(ts):
        return int((ts - now) // 86400) if ts else None

    return {"valid": bool(d.get("is_valid")), "type": d.get("type"),
            "data_access_days": days(d.get("data_access_expires_at")),
            "expires_days": days(d.get("expires_at")),   # 0 / missing = never expires
            "scopes": d.get("scopes", [])}


def expiry_warning(status: dict) -> str | None:
    """A sentence to show the creator, or None when the token is fine for at least WARN_DAYS more days."""
    if not status.get("valid"):
        return ("Meta says the Instagram token is no longer valid. Renew it: the steps are under "
                "\"When the token runs out\" in skills/setup/accounts/instagram.md.")
    left = [d for d in (status.get("data_access_days"), status.get("expires_days")) if d is not None]
    if left and min(left) < WARN_DAYS:
        return (f"The Instagram token stops working in about {max(min(left), 0)} days. Renew it soon: see "
                "\"When the token runs out\" in skills/setup/accounts/instagram.md.")
    return None


def _set_env(name: str, value: str) -> None:
    """Write NAME=value into ~/.content-os/.env, replacing the line if it is there. Never prints the value."""
    common.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    lines = common.ENV_FILE.read_text(encoding="utf-8").splitlines() if common.ENV_FILE.exists() else []
    for i, line in enumerate(lines):
        if line.strip().startswith(f"{name}="):
            lines[i] = f"{name}={value}"
            break
    else:
        lines.append(f"{name}={value}")
    common.ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def renew() -> int:
    """User token in IG_ACCESS_TOKEN -> long-lived (with META_APP_ID/SECRET) -> Page token for the Page linked
    to the Instagram account. Writes IG_ACCESS_TOKEN (and IG_USER_ID if it was empty). Returns an exit code."""
    token = common.env("IG_ACCESS_TOKEN")
    if not token:
        print("IG_ACCESS_TOKEN is empty. Make a user token in Graph API Explorer and paste it after "
              "IG_ACCESS_TOKEN= in ~/.content-os/.env, then run this again.")
        return 2
    try:
        d = _request("GET", "/debug_token", token, {"input_token": token}).get("data", {})
    except ApiError as e:
        print(f"Meta refused the token in IG_ACCESS_TOKEN: {e}")
        return 1
    if not d.get("is_valid"):
        print("Meta says the token in IG_ACCESS_TOKEN is not valid (expired or copied wrong). Make a new one in "
              "Graph API Explorer and paste it in again.")
        return 1
    if d.get("type") == "PAGE":
        print("IG_ACCESS_TOKEN already holds a Page token, so there is nothing to swap. To renew it, paste a NEW "
              "user token from Graph API Explorer over it and run this again.")
        return 0
    app_id, secret = common.env("META_APP_ID"), common.env("META_APP_SECRET")
    if app_id and secret:
        try:
            token = _request("GET", "/oauth/access_token", token, {
                "grant_type": "fb_exchange_token", "client_id": app_id,
                "client_secret": secret, "fb_exchange_token": token})["access_token"]
            print("swapped the user token for a long-lived one")
        except (ApiError, KeyError) as e:
            print(f"Could not swap for a long-lived token (check META_APP_ID and META_APP_SECRET): {e}")
            return 1
    else:
        print("META_APP_ID / META_APP_SECRET are not set, so the user token is used as it is. If it is the "
              "short-lived kind (about an hour), the Page token made from it stops working when it does.")
    try:
        pages = _request("GET", "/me/accounts", token,
                         {"fields": "name,access_token,instagram_business_account{id,username}"}).get("data", [])
    except ApiError as e:
        print(f"Meta would not list your Facebook Pages (the token needs pages_show_list): {e}")
        return 1
    linked = [p for p in pages if p.get("instagram_business_account", {}).get("id")]
    want = common.env("IG_USER_ID")
    if want:
        page = next((p for p in linked if p["instagram_business_account"]["id"] == want), None)
        if not page:
            print("None of your Pages is linked to the Instagram account in IG_USER_ID. Pages with a linked "
                  "Instagram account: " + (", ".join(f"{p.get('name')} -> @{p['instagram_business_account'].get('username')}"
                                                    f" (id {p['instagram_business_account']['id']})" for p in linked) or "none"))
            return 1
    elif len(linked) == 1:
        page = linked[0]
        _set_env("IG_USER_ID", page["instagram_business_account"]["id"])
        print(f"IG_USER_ID set to the account linked to the Page \"{page.get('name')}\"")
    elif not linked:
        print("None of the Pages this token can see has an Instagram professional account linked. Link one in "
              "the Page's settings (Linked accounts), or tick that Page when Graph API Explorer asks which "
              "Pages to allow, then make a new token.")
        return 1
    else:
        print("Several Pages have a linked Instagram account. Put the right id after IG_USER_ID= in the keys "
              "file and run this again:")
        for p in linked:
            ig = p["instagram_business_account"]
            print(f"  {p.get('name')}: @{ig.get('username')}  IG_USER_ID={ig['id']}")
        return 2
    _set_env("IG_ACCESS_TOKEN", page["access_token"])
    print(f"IG_ACCESS_TOKEN now holds the Page token for \"{page.get('name')}\". Run --check to confirm.")
    return 0


# ---- check ----------------------------------------------------------------------------------------------------------

def check() -> list[dict]:
    """Read-only checks, one dict per line: {'check', 'status' (ok|warn|missing|error), 'note'}."""
    out: list[dict] = []

    def add(name, status, note):
        out.append({"check": name, "status": status, "note": note})

    for key in ("IG_ACCESS_TOKEN", "IG_USER_ID", "META_APP_ID", "META_APP_SECRET"):
        found = bool(common.env(key))
        optional = key.startswith("META_")
        add(key, "ok" if found else ("warn" if optional else "missing"),
            "found" if found else ("not set (only needed to renew the token)" if optional else "missing"))
    if not account():
        return out
    try:
        st = token_status()
    except ApiError as e:
        add("token", "error", str(e))
        return out
    warn = expiry_warning(st)
    if not st["valid"]:
        add("token", "error", warn)
        return out
    left = [d for d in (st["data_access_days"], st["expires_days"]) if d is not None]
    add("token", "warn" if warn else "ok",
        f"valid, {st['type'] or 'unknown'} token" + (f", about {min(left)} days left" if left else ", no end date"))
    if st["type"] and st["type"] != "PAGE":
        add("token type", "warn", "this is a user token; run --renew to turn it into a Page token that lasts")
    need = {"instagram_basic", "instagram_content_publish", "instagram_manage_insights"}
    missing = sorted(need - set(st["scopes"])) if st["scopes"] else []
    if missing:
        add("permissions", "warn", "the token lacks " + ", ".join(missing))
    uid = account()[1]
    try:
        me = call("GET", f"/{uid}", fields="username,media_count")
        add("account", "ok", f"@{me.get('username')}, {me.get('media_count')} posts")
    except ApiError as e:
        add("account", "error", str(e))
        return out
    try:
        q = call("GET", f"/{uid}/content_publishing_limit", fields="config,quota_usage")["data"][0]
        add("posting", "ok", f"{q['config']['quota_total'] - q['quota_usage']} API posts left in the last 24 hours")
    except (ApiError, KeyError, IndexError) as e:
        add("posting", "warn", f"could not read the posting limit (needs instagram_content_publish): {e}")
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--renew" in argv:
        return renew()
    if "--check" in argv:
        rows = check()
        if "--json" in argv:
            print(json.dumps(rows, indent=2))
        else:
            for r in rows:
                print(f"{r['status']:>7}  {r['check']}: {r['note']}")
        return 1 if any(r["status"] in ("missing", "error") for r in rows) else 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
