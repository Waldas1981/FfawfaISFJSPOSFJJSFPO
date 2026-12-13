"""Reports: JSON, interactive HTML freecam-style map, PNG minimap.

The HTML map is the offline "freecam": pan / zoom / click any chunk,
filter by signs, farms, containers, ores, players, stashes and
bedrock-hidden bases.  Single file, no network, no dependencies.
"""

from __future__ import annotations

import html
import json
import os

from .png import write_png
from .scanner import ScanResult


def write_json(result: ScanResult, path: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result.to_dict(), fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def _esc(s: object) -> str:
    return html.escape(str(s), quote=True)


def write_html(result: ScanResult, path: str, title: str = "LessLag map") -> None:
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    data = json.dumps(result.to_dict(), ensure_ascii=False)
    findings = result.sorted_scores()
    rows = []
    for s in findings[:200]:
        rows.append(
            f"<tr><td>{s.score}</td><td>{_esc(s.verdict)}</td>"
            f"<td>{s.chunk_x}, {s.chunk_z}</td><td>{_esc(s.dimension)}</td>"
            f"<td>{_esc(', '.join(s.reasons[:3]))}</td></tr>"
        )
    players = result.players or []
    player_rows = "".join(
        f"<tr><td>{_esc(p.get('name','?'))}</td>"
        f"<td>{p.get('x','?')}, {p.get('y','?')}, {p.get('z','?')}</td></tr>"
        for p in players
    ) or "<tr><td colspan='2'>No playerdata found</td></tr>"
    errors = "".join(f"<li>{_esc(e)}</li>" for e in result.errors[:20]) or "<li>None</li>"

    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>
body{{font-family:system-ui,sans-serif;margin:0;background:#0f1419;color:#e6edf3}}
header{{padding:12px 16px;background:#161b22;border-bottom:1px solid #30363d}}
h1{{font-size:18px;margin:0 0 4px}} .sub{{color:#8b949e;font-size:13px}}
main{{display:flex;gap:0;height:calc(100vh - 70px)}}
#mapwrap{{flex:1;position:relative;background:#0d1117}}
canvas{{position:absolute;inset:0;width:100%;height:100%;cursor:grab}}
aside{{width:340px;overflow:auto;padding:12px;border-left:1px solid #30363d;background:#161b22}}
table{{border-collapse:collapse;width:100%;font-size:12px}}
td,th{{border-bottom:1px solid #30363d;padding:4px 6px;text-align:left;vertical-align:top}}
.filters label{{display:inline-block;margin:2px 8px 2px 0;font-size:13px}}
button{{background:#21262d;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:4px 10px;cursor:pointer}}
#info{{position:absolute;left:10px;bottom:10px;background:#161b22ee;border:1px solid #30363d;border-radius:8px;padding:8px 10px;font-size:12px;max-width:420px}}
</style></head><body>
<header><h1>LessLag &mdash; {_esc(title)}</h1>
<div class="sub">World: {_esc(result.world)} &middot; {result.chunks_scanned} chunks scanned
&middot; {len(findings)} findings &middot; {result.duration_s:.1f}s
&middot; offline scan, nothing sent to any server</div></header>
<main><div id="mapwrap"><canvas id="map"></canvas><div id="info">Drag to pan, scroll to zoom, click a marker.</div></div>
<aside>
<div class="filters">
<label><input type="checkbox" id="f-base" checked> Bases</label>
<label><input type="checkbox" id="f-sign" checked> Signs</label>
<label><input type="checkbox" id="f-farm" checked> Farms</label>
<label><input type="checkbox" id="f-ore" checked> Ores</label>
<label><input type="checkbox" id="f-player" checked> Players</label>
<label><input type="checkbox" id="f-stash" checked> Stashes</label>
<label><input type="checkbox" id="f-bedrock" checked> Bedrock-hidden</label>
</div>
<h2 style="font-size:14px">Top findings</h2>
<table><tr><th>Score</th><th>Verdict</th><th>Chunk</th><th>Dim</th><th>Why</th></tr>
{''.join(rows) or '<tr><td colspan="5">No findings above the threshold. Try --min-score 0.</td></tr>'}
</table>
<h2 style="font-size:14px">Players (offline)</h2>
<table><tr><th>Name</th><th>Last pos</th></tr>{player_rows}</table>
<h2 style="font-size:14px">Scan notes</h2><ul>{errors}</ul>
<p style="font-size:12px;color:#8b949e">Scores are hints from block evidence, not guarantees.
Always go and look. Use only on worlds you own or have permission to analyse.</p>
</aside></main>
<script>
const DATA = {data};
const canvas = document.getElementById('map'), ctx = canvas.getContext('2d');
let view = {{x:0, z:0, scale:2}}; // world blocks -> px
function resize(){{canvas.width=canvas.clientWidth*devicePixelRatio;canvas.height=canvas.clientHeight*devicePixelRatio;draw();}}
function w2s(x,z){{return [(x-view.x)*view.scale+canvas.width/2, (z-view.z)*view.scale+canvas.height/2];}}
function on(id){{return document.getElementById(id).checked;}}
function draw(){{
  ctx.fillStyle='#0d1117';ctx.fillRect(0,0,canvas.width,canvas.height);
  // chunk grid (only visible range)
  const step=16*view.scale; if(step>8){{
    ctx.strokeStyle='#21262d';ctx.lineWidth=1;ctx.beginPath();
    const [cx,cz]=w2s(0,0);
    for(let x=cx%step;x<canvas.width;x+=step){{ctx.moveTo(x,0);ctx.lineTo(x,canvas.height);}}
    for(let z=cz%step;z<canvas.height;z+=step){{ctx.moveTo(0,z);ctx.lineTo(canvas.width,z);}}
    ctx.stroke();
  }}
  for(const f of DATA.findings){{
    const real = f.verdict==='likely base'||f.verdict==='possible base';
    const noise = f.verdict==='natural/terrain';
    // Cave/terrain noise is hidden unless the user asks for ores.
    if(noise && !(on('f-ore') && f.score>=25)) continue;
    if(!noise && !real && f.score<25 && !on('f-base')) continue;
    const [sx,sz]=w2s(f.center_x,f.center_z);
    if(sx<-40||sz<-40||sx>canvas.width+40||sz>canvas.height+40) continue;
    let color='#8b949e';
    if(f.is_hidden_bedrock) color='#f85149';
    else if(f.is_stash) color='#d29922';
    else if(f.verdict==='likely base') color='#3fb950';
    else if(f.verdict==='possible base') color='#58a6ff';
    else if(noise) color='#484f58';
    if(f.is_hidden_bedrock && !on('f-bedrock')) continue;
    if(f.is_stash && !on('f-stash')) continue;
    if(!f.is_stash && !f.is_hidden_bedrock && !real && !on('f-base')) continue;
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(sx,sz,Math.max(4,Math.min(14,f.score/6)),0,7);ctx.fill();
    ctx.fillStyle='#e6edf3';ctx.font='11px system-ui';ctx.fillText(f.score,sx+8,sz+4);
    if(f.signs.length && on('f-sign')){{ctx.fillStyle='#f778ba';ctx.fillRect(sx-3,sz-16,6,6);}}
    if(f.farm_blocks>=10 && on('f-farm')){{ctx.fillStyle='#3fb950';ctx.fillRect(sx+4,sz-16,6,6);}}
    if(Object.keys(f.ores).length && on('f-ore')){{ctx.fillStyle='#79c0ff';ctx.fillRect(sx-10,sz-16,6,6);}}
  }}
  if(on('f-player')) for(const p of DATA.players){{
    const [sx,sz]=w2s(p.x,p.z);
    if(sx<-20||sz<-20||sx>canvas.width+20||sz>canvas.height+20) continue;
    ctx.fillStyle='#ff7b72';ctx.beginPath();ctx.arc(sx,sz,5,0,7);ctx.fill();
    ctx.fillStyle='#e6edf3';ctx.font='11px system-ui';ctx.fillText(p.name,sx+7,sz+4);
  }}
}}
let drag=null;
canvas.addEventListener('mousedown',e=>{{drag=[e.clientX,e.clientY];canvas.style.cursor='grabbing';}});
window.addEventListener('mouseup',()=>{{drag=null;canvas.style.cursor='grab';}});
window.addEventListener('mousemove',e=>{{if(!drag)return;view.x-=(e.clientX-drag[0])/view.scale;view.z-=(e.clientY-drag[1])/view.scale;drag=[e.clientX,e.clientY];draw();}});
canvas.addEventListener('wheel',e=>{{e.preventDefault();view.scale=Math.max(0.2,Math.min(20,view.scale*(e.deltaY<0?1.15:0.87)));draw();}},{{passive:false}});
canvas.addEventListener('click',e=>{{
  const r=canvas.getBoundingClientRect();
  const wx=view.x+(e.clientX-r.left-canvas.width/2/devicePixelRatio)*devicePixelRatio/view.scale;
  const wz=view.z+(e.clientY-r.top-canvas.height/2/devicePixelRatio)*devicePixelRatio/view.scale;
  let best=null,bd=1e9;
  for(const f of DATA.findings){{const d=(f.center_x-wx)**2+(f.center_z-wz)**2;if(d<bd){{bd=d;best=f;}}}}
  const info=document.getElementById('info');
  if(best&&bd<900) info.innerHTML='<b>Chunk '+best.chunk_x+', '+best.chunk_z+' ('+best.dimension+')</b><br>Score '+best.score+' &middot; '+best.verdict+'<br>'+best.reasons.join('<br>');
  else info.textContent='No finding near click. Drag to pan, scroll to zoom.';
}});
document.querySelectorAll('.filters input').forEach(el=>el.addEventListener('change',draw));
window.addEventListener('resize',resize); resize();
</script></body></html>
"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)


def write_png_minimap(result: ScanResult, path: str, cell: int = 8) -> None:
    """Top-down minimap: one cell per chunk, green->red by score."""
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    findings = result.sorted_scores()
    if not findings:
        write_png(path, 16, 16, bytes([13, 17, 23] * 256))
        return
    xs = [f.chunk_x for f in findings]; zs = [f.chunk_z for f in findings]
    min_x, max_x = min(xs), max(xs); min_z, max_z = min(zs), max(zs)
    w_chunks = max_x - min_x + 1; h_chunks = max_z - min_z + 1
    width, height = w_chunks * cell, h_chunks * cell
    pixels = bytearray([13, 17, 23] * width * height)
    for f in findings:
        cx = (f.chunk_x - min_x) * cell; cz = (f.chunk_z - min_z) * cell
        t = max(0, min(100, f.score)) / 100.0
        r = int(63 + 188 * t); g = int(166 - 100 * t); b = 80
        for dy in range(cell):
            for dx in range(cell):
                i = ((cz + dy) * width + (cx + dx)) * 3
                pixels[i], pixels[i + 1], pixels[i + 2] = r, g, b
    write_png(path, width, height, bytes(pixels))
