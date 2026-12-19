"""Turn a day's outlier-radar report into one readable page.

  python radar_page.py                today's report -> <workspace>/radar/YYYY-MM-DD.html
  python radar_page.py 2026-01-05     a given day
  python radar_page.py path/to/report.md

radar.py calls build() at the end of every run. The page is one file that opens from disk; the only thing it
loads from the internet is each video's thumbnail from YouTube. Standard library only.
"""
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

import common

LONG_RE = re.compile(
    r"^- \*\*\[(?P<title>.+)\]\((?P<url>https://youtu\.be/(?P<id>[\w-]+))\)\*\* — \*\*(?P<mult>>?[\d.]+)x\*\*"
    r"(?: \(vel (?P<vel>>?[\d.]+)x\))? \| (?P<views>[\d.]+[kM]?) views in (?P<age>\S+) \| "
    r"\[(?P<channel>.+)\]\((?P<curl>\S+)\) \((?P<subs>[\d.]+[kM]?) subs\) \| via (?P<via>.+)$")
SHORT_RE = re.compile(
    r"^- \[(?P<title>.+)\]\((?P<url>https://www\.youtube\.com/shorts/(?P<id>[\w-]+))\) \| \*\*(?P<mult>>?[\d.]+)x\*\* \| "
    r"(?P<views>[\d.]+[kM]?) views in (?P<age>\S+) \| "
    r"\[(?P<channel>.+)\]\((?P<curl>\S+)\) \((?P<subs>[\d.]+[kM]?) subs\) \| via (?P<via>.+)$")


def num(s):
    s = s.strip()
    k = {"k": 1e3, "M": 1e6}.get(s[-1])
    return float(s[:-1]) * k if k else float(s)


def hours(age):
    return float(age[:-1]) * (24 if age.endswith("d") else 1)


def english(title):
    """Rough test for an English title: Latin letters and at least one very common English word."""
    letters = [c for c in title if c.isalpha()]
    if not letters or sum(c.isascii() for c in letters) / len(letters) < 0.9:
        return False
    words = set(re.findall(r"[a-z']+", title.lower()))
    return bool(words & {"the", "a", "to", "is", "of", "and", "for", "with", "this", "my", "you", "your", "in", "i",
                         "how", "why", "it", "that", "on", "are", "vs", "free", "new", "now", "can", "just", "made",
                         "best", "at", "from", "what", "not", "do", "we", "be", "or", "an"})


def parse(text):
    rows, run = {}, ""
    for line in text.splitlines():
        if line.startswith("## Run "):
            run = line[7:].strip()
            continue
        m = LONG_RE.match(line) or SHORT_RE.match(line)
        if not m:
            continue
        d = m.groupdict()
        via = d["via"]
        paid = "possible paid views" in via
        via = via.split("⚠")[0].strip()
        cap = d["mult"].startswith(">")
        rows[d["id"]] = {
            "id": d["id"], "kind": "short" if "/shorts/" in d["url"] else "long", "title": d["title"],
            "url": d["url"], "mult": float(d["mult"].lstrip(">")), "cap": cap,
            "views": num(d["views"]), "viewsText": d["views"], "ageH": hours(d["age"]), "age": d["age"],
            "channel": d["channel"], "curl": d["curl"], "subs": num(d["subs"]), "subsText": d["subs"],
            "via": via, "watch": via.startswith("watchlist"), "paid": paid, "run": run, "en": english(d["title"]),
        }
    return list(rows.values())


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Outlier radar, __DAY__</title>
<style>
:root{--bg:#0d0d0c;--panel:#151513;--ink:#ebe8e0;--soft:#c9c5bb;--gray:#8f8b82;--dim:#5f5c55;--rule:#262522;--rule2:#34322e;--orange:#ff6a3d;
--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}html{background:var(--bg);color:var(--ink);font-family:var(--sans);-webkit-font-smoothing:antialiased}
body{margin:0;padding:0 clamp(20px,5vw,72px) 96px}
.wrap{max-width:1180px;margin-inline:auto}
a{color:inherit;text-decoration:none}a:hover .t{text-decoration:underline;text-underline-offset:3px}
header{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:22px 0;border-bottom:1px dashed var(--rule2);font:500 13px/1 var(--mono)}
header b{font-weight:600}header span{color:var(--gray)}
.hero{padding:clamp(40px,7vw,84px) 0 clamp(28px,4vw,44px)}
.meta{font:400 13px/1.5 var(--mono);color:var(--gray);margin:0 0 18px}
h1{margin:0;max-width:17em;font-size:clamp(32px,5vw,60px);font-weight:600;line-height:1.05;letter-spacing:-.03em;text-wrap:balance}
.lede{margin:20px 0 0;max-width:42em;font-size:18px;line-height:1.55;color:var(--gray)}
.lede b{color:var(--ink);font-weight:500}
.bar{position:sticky;top:0;z-index:5;display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;padding:14px 0;background:var(--bg);border-bottom:1px solid var(--rule)}
.seg{display:inline-flex}
.seg button{appearance:none;border:0;background:none;color:var(--soft);font:500 13px/1 var(--mono);padding:10px 13px;cursor:pointer}
.seg button:hover{color:var(--ink)}
.seg button[aria-pressed=true]{background:var(--orange);color:var(--bg)}
.seg button:focus-visible,.row a:focus-visible{outline:2px solid var(--orange);outline-offset:2px}
.seg small{font:inherit;opacity:.65;margin-left:6px}
.count{margin-left:auto;font:400 12.5px/1 var(--mono);color:var(--gray)}
.themes{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);margin:34px 0 8px}
.theme{background:var(--bg);padding:20px 22px}
.theme b{display:block;font-size:17px;font-weight:600;margin-bottom:6px}
.theme p{margin:0;color:var(--gray);font-size:14.5px;line-height:1.5}
.list{margin-top:14px}
.row{display:grid;grid-template-columns:34px 168px minmax(0,1fr) 232px;gap:20px;align-items:center;padding:16px 0;border-bottom:1px solid var(--rule)}
.rank{font:400 12.5px/1 var(--mono);color:var(--dim);text-align:right}
.thumb{position:relative;display:block;aspect-ratio:16/9;background:var(--panel);overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.thumb i{position:absolute;left:0;bottom:0;background:var(--bg);color:var(--ink);font:500 10.5px/1 var(--mono);font-style:normal;padding:5px 7px}
.t{font-size:17px;font-weight:600;line-height:1.3;letter-spacing:-.005em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.who{margin-top:7px;font:400 12.5px/1.5 var(--mono);color:var(--gray)}
.who a:hover{color:var(--ink)}
.tag{display:inline-block;margin-left:8px;padding:2px 6px;border:1px solid var(--rule2);color:var(--gray);font:400 11px/1.3 var(--mono)}
.tag.warn{border-color:var(--orange);color:var(--orange)}
.score{display:grid;grid-template-columns:1fr auto;align-items:baseline;gap:4px 12px}
.x{font-size:30px;font-weight:600;letter-spacing:-.03em;line-height:1;font-variant-numeric:tabular-nums}
.x small{font-size:15px;font-weight:500;color:var(--gray);margin-left:1px}
.v{font:400 12.5px/1.3 var(--mono);color:var(--gray);text-align:right;white-space:nowrap}
.v b{color:var(--ink);font-weight:500}
.track{grid-column:1/-1;height:6px;background:var(--rule);position:relative;margin-top:6px}
.track u{position:absolute;inset:0 auto 0 0;background:var(--orange)}
.row.weak .track u{background:var(--gray)}
.scale{display:grid;grid-template-columns:34px 168px minmax(0,1fr) 232px;gap:20px;padding:12px 0 0;font:400 11px/1 var(--mono);color:var(--dim)}
.scale div:last-child{display:flex;justify-content:space-between}
.empty{padding:56px 0;color:var(--gray);font-size:17px}
footer{margin-top:44px;font:400 12.5px/1.65 var(--mono);color:var(--gray);max-width:80ch}
@media (max-width:860px){.row,.scale{grid-template-columns:120px minmax(0,1fr)}.rank,.scale div:nth-child(-n+2){display:none}.score{grid-column:1/-1}.count{margin-left:0;width:100%}}
</style></head><body><div class="wrap">
<header><div><b>outlier radar</b> <span>__DAYLONG__</span></div><span>__RUNS__</span></header>
<section class="hero">
  <p class="meta">__SCOPE__</p>
  <h1 id="h1"></h1>
  <p class="lede" id="lede"></p>
</section>
<div class="bar">
  <div class="seg" id="kind"></div>
  <div class="seg" id="lang"></div>
  <div class="seg" id="sort"></div>
  <span class="count" id="count"></span>
</div>
<div class="themes" id="themes"></div>
<div class="scale"><div></div><div></div><div></div><div><span>1x</span><span>10x</span><span>100x+</span></div></div>
<div class="list" id="list"></div>
<footer>
  <p>The big number is views against that channel's own usual: for long videos, the middle lifetime views of its recent uploads; for Shorts, the middle of its other recent Shorts. The bar is on a log scale and stops at 100x. A grey bar means the channel is under 1,000 subscribers, where a big multiple says little.</p>
  <p>"watchlist" marks a channel the radar already follows because it produced an outlier before.</p>
</footer>
</div>
<script>
const DATA = __DATA__;
const state = {kind: 'long', lang: '__LANG__', sort: 'mult'};
const $ = id => document.getElementById(id);
const esc = s => s.replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fmt = n => n >= 1e6 ? (n/1e6).toFixed(1).replace(/\.0$/,'') + 'M' : n >= 1e3 ? (n/1e3).toFixed(n >= 1e5 ? 0 : 1).replace(/\.0$/,'') + 'K' : String(Math.round(n));
const age = h => h < 48 ? Math.round(h) + ' hours' : (h/24).toFixed(1).replace(/\.0$/,'') + ' days';
function seg(id, key, opts){
  $(id).innerHTML = opts.map(([v, label, n]) => `<button type="button" data-v="${v}" aria-pressed="${state[key] === v}">${label}${n == null ? '' : `<small>${n}</small>`}</button>`).join('');
  $(id).onclick = e => { const b = e.target.closest('button'); if (!b) return; state[key] = b.dataset.v; render(); };
}
function pick(){
  let r = DATA.filter(d => d.kind === state.kind && (state.lang === 'all' || d.en));
  const by = {mult: d => d.mult + (d.cap ? 1e6 : 0), views: d => d.views, new: d => -d.ageH};
  return r.sort((a, b) => by[state.sort](b) - by[state.sort](a) || b.views - a.views);
}
const STOP = new Set(('the a an to is of and for with this that my you your in i how why it on are vs new now can just made make best at from what not do we be or its into about than then them they was will have has more most all one out get got use using used video shorts short full when after before here over under only every really here\'s i\'m don\'t').split(' '));
function themes(rows){
  const seen = new Map();
  for (const d of rows){
    const words = new Set((d.title.toLowerCase().match(/[\p{L}][\p{L}\p{N}'.-]{2,}/gu) || []).map(w => w.replace(/[.'-]+$/, '')).filter(w => w.length > 2 && !STOP.has(w)));
    for (const w of words){ if (!seen.has(w)) seen.set(w, []); seen.get(w).push(d); }
  }
  const top = [...seen].filter(([, v]) => v.length >= 3 && new Set(v.map(d => d.channel)).size >= 2)
    .sort((a, b) => b[1].length - a[1].length || b[1].reduce((s, d) => s + d.views, 0) - a[1].reduce((s, d) => s + d.views, 0)).slice(0, 3);
  $('themes').innerHTML = top.map(([w, v]) => {
    const big = v.slice().sort((a, b) => b.views - a.views)[0];
    return `<div class="theme"><b>“${esc(w)}” in ${v.length} titles</b><p>From ${new Set(v.map(d => d.channel)).size} channels. Biggest: “${esc(big.title.length > 64 ? big.title.slice(0, 62) + '…' : big.title)}” at ${fmt(big.views)} views.</p></div>`;
  }).join('');
  $('themes').style.display = top.length ? '' : 'none';
}
function render(){
  const n = k => DATA.filter(d => d.kind === k && (state.lang === 'all' || d.en)).length;
  seg('kind', 'kind', [['long', 'Long videos', n('long')], ['short', 'Shorts', n('short')]]);
  seg('lang', 'lang', [['en', 'English'], ['all', 'Every language']]);
  seg('sort', 'sort', [['mult', 'Furthest above usual'], ['views', 'Most views'], ['new', 'Newest']]);
  const rows = pick();
  const one = rows.length === 1;
  const what = state.kind === 'long' ? (one ? 'long video' : 'long videos') : (one ? 'Short' : 'Shorts');
  $('h1').textContent = rows.length ? `${rows.length} ${what} from ${one ? 'a small channel' : 'small channels'} beat ${one ? 'its' : 'their'} own usual.` : `No ${what} to show.`;
  const top = rows.slice().sort((a, b) => b.views - a.views)[0];
  $('lede').innerHTML = top ? `Most watched: <b>“${esc(top.title)}”</b> by ${esc(top.channel)} (${top.subsText} subscribers), ${fmt(top.views)} views in ${age(top.ageH)}.` : '';
  $('count').textContent = `${rows.length} of ${DATA.filter(d => d.kind === state.kind).length} shown`;
  themes(rows);
  const w = m => Math.max(2, Math.min(100, Math.log10(Math.max(m, 1)) / 2 * 100));
  $('list').innerHTML = rows.length ? rows.map((d, i) => `
    <div class="row${d.subs < 1000 ? ' weak' : ''}">
      <div class="rank">${String(i + 1).padStart(2, '0')}</div>
      <a class="thumb" href="${d.url}" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true"><img loading="lazy" alt="" src="https://i.ytimg.com/vi/${d.id}/mqdefault.jpg">${d.kind === 'short' ? '<i>Short</i>' : ''}</a>
      <div>
        <a href="${d.url}" target="_blank" rel="noopener"><div class="t">${esc(d.title)}</div></a>
        <div class="who"><a href="${d.curl}" target="_blank" rel="noopener">${esc(d.channel)}</a>, ${d.subsText} subs${d.watch ? '<span class="tag">watchlist</span>' : ''}${d.paid ? '<span class="tag warn">possible paid views</span>' : ''}</div>
      </div>
      <div class="score">
        <div class="x">${d.cap ? '100' : (d.mult >= 10 ? Math.round(d.mult) : d.mult.toFixed(1))}<small>x${d.cap ? '+' : ''}</small></div>
        <div class="v"><b>${fmt(d.views)}</b> views<br>in ${age(d.ageH)}</div>
        <div class="track"><u style="width:${w(d.cap ? 100 : d.mult)}%"></u></div>
      </div>
    </div>`).join('') : '<p class="empty">Nothing in this view. Try "Every language".</p>';
}
if (!DATA.some(d => d.kind === 'long' && (state.lang === 'all' || d.en)) && DATA.some(d => d.kind === 'short')) state.kind = 'short';
render();
</script></body></html>
"""


def build(src: Path, out: Path | None = None) -> Path:
    src = Path(src)
    day = re.search(r"\d{4}-\d{2}-\d{2}", src.name).group(0)
    text = src.read_text(encoding="utf-8")
    rows = parse(text)
    runs = re.findall(r"^## Run (\S+)", text, flags=re.M)
    d = dt.date.fromisoformat(day)
    try:
        profile = common.load_profile()
    except SystemExit:
        profile = {}
    cap = common.get(profile, "radar.subs_max", 100_000)
    lang = "en" if common.get(profile, "radar.page_language", "all") == "en" else "all"
    niche = common.get(profile, "niche.one_line", "")
    scope = f"Small channels, under {cap:,} subscribers, last 7 days" + (f". {niche}" if niche else "")
    page = (PAGE.replace("__DAY__", day)
            .replace("__DAYLONG__", html.escape(f"{d:%A}, {d:%B} {d.day}"))
            .replace("__RUNS__", html.escape(f"{len(runs)} run{'s' if len(runs) != 1 else ''}: {', '.join(runs)}"))
            .replace("__SCOPE__", html.escape(scope)).replace("__LANG__", lang)
            .replace("__DATA__", json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")))
    out = Path(out) if out else src.with_suffix(".html")
    out.write_text(page, encoding="utf-8")
    return out


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else dt.date.today().isoformat()
    src = Path(arg) if arg.endswith(".md") else common.home() / "radar" / f"{arg}.md"
    if not src.exists():
        sys.exit(f"No radar report at {src}. Run the radar first.")
    print(build(src))


if __name__ == "__main__":
    main()
