"""One self-contained HTML report: the curve, the checks and every level with its solution."""

from __future__ import annotations

import json
from html import escape
from typing import Any

RATE = ("traps", "clear.")
STATUS = {"pass": ("✓", "pass"), "fail": ("✕", "fail"), "missing": ("?", "fail")}
MAX_FRAMES = 240


def fmt(name: str, v: float | None) -> str:
    if v is None:
        return "–"
    if any(w in name for w in RATE):
        return f"{100 * v:.0f}%"
    if float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:.2f}".rstrip("0").rstrip(".")


def band_text(name: str, lo: float | None, hi: float | None) -> str:
    if lo is None and hi is None:
        return "any"
    if lo is None:
        return f"≤ {fmt(name, hi)}"
    if hi is None:
        return f"≥ {fmt(name, lo)}"
    if lo == hi:
        return f"exactly {fmt(name, lo)}"
    return f"{fmt(name, lo)} – {fmt(name, hi)}"


CSS = """
:root{--bg:#f6f6f4;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--series:#257de0;--target:#9a9a9a;
--good:#0aac23;--goodink:#006c10;--crit:#dc3c3d;--critink:#b3261e;
--wall:#4a4f57;--floor:#ececea;--player:#257de0;--piece:#c98a1b;--goal:#0aac23;--done:#0aac23;--hazard:#dc3c3d;
--s1:#257de0;--s2:#e8590c;--s3:#0aac23;--s4:#9c36b5;--s5:#c98a1b;--s6:#0c8599;--s7:#d6336c;--s8:#5c6770}
@media (prefers-color-scheme:dark){:root{--bg:#111;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;
--series:#338ced;--target:#777;--goodink:#53c556;--critink:#f0706f;--wall:#6b727c;--floor:#262626;--player:#338ced;
--piece:#e0a030;--s1:#338ced;--s2:#ff7a33;--s3:#3ccb52;--s4:#c26bdb;--s5:#e0a030;--s6:#22a6bb;--s7:#ee5a8d;--s8:#8b96a0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1040px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}h2{font-size:18px;margin:36px 0 12px}.sub{color:var(--ink2);margin:0}
.card{background:var(--surface);border:1px solid var(--grid);border-radius:12px;padding:16px 18px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:20px}
.tile b{display:block;font-size:26px;font-variant-numeric:tabular-nums;line-height:1.2}.tile span{color:var(--ink2);font-size:13px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{font-weight:500;color:var(--ink2);font-size:12.5px;text-align:left;padding:6px 8px;border-bottom:1px solid var(--grid)}
td{padding:7px 8px;border-bottom:1px solid var(--grid)}tr:last-child td{border-bottom:0}td.num,th.num{text-align:right}
code{font:13px ui-monospace,SFMono-Regular,Menlo,monospace}
.pill{display:inline-flex;align-items:center;gap:5px;font-size:12.5px;font-weight:600;white-space:nowrap}
.pill i{font-style:normal;display:inline-grid;place-items:center;width:18px;height:18px;border-radius:50%;color:#fff;font-size:11px}
.pass{color:var(--goodink)}.pass i{background:var(--good)}.fail{color:var(--critink)}.fail i{background:var(--crit)}
svg{display:block;max-width:100%}svg text{fill:var(--ink2);font-size:11px}
.dot{fill:var(--series);stroke:var(--surface);stroke-width:2}.dot:hover{r:7}.tline{stroke:var(--target);stroke-width:2;fill:none;stroke-dasharray:5 4}
.mline{stroke:var(--series);stroke-width:2;fill:none;opacity:.45}.axis{stroke:var(--grid)}
.legend{display:flex;gap:16px;color:var(--ink2);font-size:12.5px;margin-top:8px;align-items:center}
.legend i{display:inline-block;width:18px;height:0;border-top:2px dashed var(--target);vertical-align:middle;margin-right:6px}
.legend b{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--series);margin-right:6px}
.levels{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}
.lv h3{font-size:15px;margin:0}.lv h3 span{display:block;color:var(--ink2);font-weight:400;font-size:12.5px;min-height:19px}
.lv .board{margin:10px auto;display:grid;place-items:center;min-height:120px}
.lv dl{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin:8px 0 0;font-size:12.5px;color:var(--ink2)}
.lv dd{margin:0;text-align:right;color:var(--ink);font-variant-numeric:tabular-nums}
.ctl{display:flex;align-items:center;gap:6px;font-size:12.5px;color:var(--ink2)}
.ctl button{font:inherit;border:1px solid var(--grid);background:var(--surface);color:var(--ink);border-radius:8px;padding:2px 9px;cursor:pointer;white-space:nowrap}
.ctl button:hover{border-color:var(--ink2)}.ctl .say{margin-left:auto;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.wall{fill:var(--wall)}.floor{fill:var(--floor)}.player{fill:var(--player)}.piece{fill:var(--piece)}.done{fill:var(--done)}
.hazard{fill:var(--hazard)}.goalring{fill:none;stroke:var(--goal);stroke-width:2.5}
.s1{fill:var(--s1)}.s2{fill:var(--s2)}.s3{fill:var(--s3)}.s4{fill:var(--s4)}.s5{fill:var(--s5)}.s6{fill:var(--s6)}.s7{fill:var(--s7)}.s8{fill:var(--s8)}
.board text{font-size:13px;font-weight:600;fill:var(--ink)}.board text.on{fill:#fff}
details{margin-top:28px;color:var(--ink2)}summary{cursor:pointer}footer{margin-top:40px;color:var(--ink2);font-size:13px}.scroll{overflow-x:auto}
"""

JS = """
const L=JSON.parse(document.getElementById('data').textContent),K=L.legend,C=22;
function draw(el,rows){let h=rows.length,w=rows[0].length,s=`<svg width="${w*C}" height="${h*C}" viewBox="0 0 ${w*C} ${h*C}" role="img">`;
for(let y=0;y<h;y++)for(let x=0;x<w;x++){const ch=rows[y][x],r=K[ch],X=x*C,Y=y*C,m=X+C/2,n=Y+C/2;
const tile=c=>`<rect x="${X+1}" y="${Y+1}" width="${C-2}" height="${C-2}" rx="4" class="${c}"/>`;
if(r==='wall'){s+=tile('wall');continue}
s+=tile('floor');
if(r==='floor'||ch===' ')continue;
if(r==='goal'||ch==='+')s+=`<circle cx="${m}" cy="${n}" r="6" class="goalring"/>`;
if(r==='player')s+=`<circle cx="${m}" cy="${n}" r="6.5" class="player"/>`;
else if(r==='piece'||r==='done'||r==='hazard')s+=`<rect x="${X+4}" y="${Y+4}" width="${C-8}" height="${C-8}" rx="3" class="${r}"/>`;
else if(typeof r==='number')s+=tile('s'+r)+`<text x="${m}" y="${n+4.5}" text-anchor="middle" class="on">${ch}</text>`;
else if(r!=='goal')s+=`<text x="${m}" y="${n+4.5}" text-anchor="middle">${ch}</text>`}
el.innerHTML=s+'</svg>'}
document.querySelectorAll('.lv').forEach(card=>{const d=L.levels[+card.dataset.i],b=card.querySelector('.board'),
say=card.querySelector('.say');let k=0,t=null;
const show=()=>{draw(b,d.frames[k]);say.textContent=k?`${k} / ${d.frames.length-1}: ${d.moves[k-1]}`:`${d.frames.length-1} moves`};
const stop=()=>{clearInterval(t);t=null;card.querySelector('.play').textContent='▶ play'};
card.querySelector('.prev').onclick=()=>{stop();k=Math.max(0,k-1);show()};
card.querySelector('.next').onclick=()=>{stop();k=Math.min(d.frames.length-1,k+1);show()};
card.querySelector('.play').onclick=e=>{if(t){stop();return}if(k>=d.frames.length-1)k=0;e.target.textContent='❚❚ pause';
show();t=setInterval(()=>{if(k>=d.frames.length-1){stop();return}k++;show()},380)};show()});
"""


def _pill(status: str) -> str:
    mark, cls = STATUS[status]
    return f'<span class="pill {cls}"><i>{mark}</i>{status}</span>'


def _curve(want: list[float], graded: list[dict[str, Any]]) -> str:
    n = len(want)
    w, h, left, top, bottom = 980, 300, 38, 12, 30
    px = lambda i: left + (w - left - 14) * (i / (n - 1) if n > 1 else 0.5)
    py = lambda v: top + (h - top - bottom) * (1 - v / 100)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Difficulty by level: target curve and measured levels">']
    for v in (0, 25, 50, 75, 100):
        out.append(f'<line class="axis" x1="{left}" x2="{w - 14}" y1="{py(v):.1f}" y2="{py(v):.1f}"/>'
                   f'<text x="{left - 8}" y="{py(v) + 4:.1f}" text-anchor="end">{v}</text>')
    step = max(1, n // 12)
    for i in range(0, n, step):
        out.append(f'<text x="{px(i):.1f}" y="{h - 10}" text-anchor="middle">{i + 1}</text>')
    out.append('<path class="tline" d="M' + " L".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(want)) + '"/>')
    pts = [(i, g["difficulty"]) for i, g in enumerate(graded) if g["status"] == "ok"]
    if pts:
        out.append('<path class="mline" d="M' + " L".join(f"{px(i):.1f},{py(v):.1f}" for i, v in pts) + '"/>')
    for i, g in enumerate(graded):
        if g["status"] == "ok":
            out.append(f'<circle class="dot" cx="{px(i):.1f}" cy="{py(g["difficulty"]):.1f}" r="5"><title>Level {i + 1}: '
                       f'difficulty {g["difficulty"]:g} (target {want[i]:g}), {g["length"]} moves</title></circle>')
        else:
            out.append(f'<text x="{px(i):.1f}" y="{py(0) - 6:.1f}" text-anchor="middle" style="fill:var(--critink)">✕'
                       f'<title>Level {i + 1}: {g["status"].replace("_", " ")}</title></text>')
    out.append("</svg>")
    return "".join(out)


def frames_for(puzzle_cls, graded_level: dict[str, Any]) -> tuple[list[list[str]], list[str]]:
    """The board after each move of the stored solution."""
    puzzle = puzzle_cls(**graded_level["params"])
    state = puzzle.start(graded_level["level"])
    frames, said = [puzzle.render(state)], []
    for move in graded_level.get("solution", [])[:MAX_FRAMES]:
        state = puzzle.apply(state, move)
        frames.append(puzzle.render(state))
        said.append(puzzle.describe(move))
    return frames, said


def render(cfg: dict[str, Any], puzzle_cls, graded: list[dict[str, Any]], metrics: dict[str, float],
           rows: list[dict[str, Any]], want: list[float], tally: dict[str, int] | None = None,
           evolved: dict[str, int] | None = None) -> str:
    failed = sum(r["status"] != "pass" for r in rows)
    verdict = "All checks pass" if not failed else f"{failed} check{'s' if failed != 1 else ''} failing"
    tiles = [
        (str(len(graded)), "levels"),
        (fmt("", metrics.get("pack.unsolvable")), "unsolvable"),
        (fmt("", metrics.get("pack.curve_error.mean")), "mean distance from the curve"),
        (fmt("", metrics.get("pack.length.mean")), "moves in the average solution"),
    ]
    if tally and tally["tried"]:
        wasted = tally["tried"] - tally["usable"]
        tiles.append((f"{100 * wasted / tally['tried']:.0f}%", f"of {tally['tried']:,} random levels thrown away"))
    body = [f"<h1>{escape(cfg['title'])}</h1><p class='sub'>{verdict} · seed {escape(str(cfg['seed']))} · "
            f"every level solved again from its data</p>"]
    body.append('<div class="tiles">' + "".join(f'<div class="card tile"><b>{escape(v)}</b><span>{escape(k)}</span></div>'
                                                for v, k in tiles) + "</div>")
    body.append('<h2>Difficulty curve</h2><div class="card">' + _curve(want, graded) +
                '<div class="legend"><span><i></i>target</span><span><b></b>measured</span>'
                '<span>Difficulty is the share of moves a player has to get right to clear the level half the time.</span></div></div>')
    tr = "".join(f"<tr><td>{_pill(r['status'])}</td><td><code>{escape(r['metric'])}</code></td>"
                 f"<td class='num'>{fmt(r['metric'], r['value'])}</td><td class='num'>{band_text(r['metric'], r['low'], r['high'])}</td></tr>"
                 for r in rows)
    body.append('<h2>Checks</h2><div class="card scroll"><table><tr><th>Status</th><th>Metric</th><th class="num">Measured</th>'
                f'<th class="num">Band</th></tr>{tr}</table></div>')
    if tally:
        made = [(tally, "random")] + ([(evolved, "mutated")] if evolved else [])
        cells = "".join("<tr>" + "".join(f"<td class='num'>{t[k]:,}{' ' + kind if evolved and k == 'tried' else ''}</td>" for k in (
            "tried", "unsolvable", "too_big", "duplicates", "outside_limits", "usable")) + "</tr>" for t, kind in made)
        body.append('<h2>What the random generator produced</h2><div class="card scroll"><table><tr><th class="num">Tried</th>'
                    '<th class="num">Unsolvable</th><th class="num">Too big to solve</th><th class="num">Duplicates</th>'
                    f'<th class="num">Outside limits</th><th class="num">Usable</th></tr>{cells}</table></div>')
    cards, data = [], []
    for i, g in enumerate(graded):
        frames, said = frames_for(puzzle_cls, g)
        data.append({"frames": frames, "moves": said})
        if g["status"] == "ok":
            facts = (f"<dt>Difficulty</dt><dd>{g['difficulty']:g} <span style='color:var(--ink2)'>/ {want[i]:g}</span></dd>"
                     f"<dt>Solution</dt><dd>{g['length']} moves</dd>"
                     f"<dt>Positions</dt><dd>{g['states']:,}</dd>"
                     f"<dt>Dead ends</dt><dd>{100 * g['traps']:.0f}%</dd>"
                     f"<dt>New players clear</dt><dd>{100 * g['clear.new']:.0f}%</dd>"
                     f"<dt>Experts clear</dt><dd>{100 * g['clear.expert']:.0f}%</dd>")
        else:
            facts = f"<dt>Status</dt><dd style='color:var(--critink)'>{g['status'].replace('_', ' ')}</dd>"
        cards.append(f'<div class="card lv" data-i="{i}"><h3>Level {i + 1}<span>{escape(_shape(g))}</span></h3>'
                     '<div class="board"></div><div class="ctl"><button class="prev" aria-label="Previous move">‹</button>'
                     '<button class="play">▶ play</button><button class="next" aria-label="Next move">›</button>'
                     f'<span class="say"></span></div><dl>{facts}</dl></div>')
    body.insert(3, '<h2>Levels</h2><div class="levels">' + "".join(cards) + "</div>")
    body.append("<details><summary>Table view</summary><div class='card scroll' style='margin-top:10px'><table><tr><th class='num'>Level</th>"
                "<th class='num'>Target</th><th class='num'>Difficulty</th><th class='num'>Moves</th><th class='num'>Positions</th>"
                "<th class='num'>Dead ends</th><th class='num'>New</th><th class='num'>Regular</th><th class='num'>Expert</th></tr>"
                + "".join(_table_row(i, g, want[i]) for i, g in enumerate(graded)) + "</table></div></details>")
    body.append("<footer>Made with Puzzle-Anything. Each level's full state space was explored, so solvability and "
                "solution lengths are exact; difficulty comes from simulated players on that map.</footer>")
    payload = json.dumps({"legend": puzzle_cls.legend, "levels": data}, separators=(",", ":")).replace("</", "<\\/")
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{escape(cfg['title'])} · level report</title><style>{CSS}</style><main>{''.join(body)}</main>"
            f"<script type='application/json' id='data'>{payload}</script><script>{JS}</script></html>")


def _shape(g: dict[str, Any]) -> str:
    return ", ".join(f"{k} {v}" for k, v in g["params"].items()) if len(g["params"]) <= 3 else ""


def _table_row(i: int, g: dict[str, Any], want: float) -> str:
    if g["status"] != "ok":
        return f"<tr><td class='num'>{i + 1}</td><td class='num'>{want:g}</td><td colspan='7'>{g['status'].replace('_', ' ')}</td></tr>"
    return (f"<tr><td class='num'>{i + 1}</td><td class='num'>{want:g}</td><td class='num'>{g['difficulty']:g}</td>"
            f"<td class='num'>{g['length']}</td><td class='num'>{g['states']:,}</td><td class='num'>{100 * g['traps']:.0f}%</td>"
            f"<td class='num'>{100 * g['clear.new']:.0f}%</td><td class='num'>{100 * g['clear.regular']:.0f}%</td>"
            f"<td class='num'>{100 * g['clear.expert']:.0f}%</td></tr>")
