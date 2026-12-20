#!/usr/bin/env python3
"""Moonlit grove: tiered ASCII pines in three depth layers under an eclipse moon with
a cracked-tile face, ASCII northern lights, shooting stars, warm lanterns and fireflies.
Original art. Writes `export const SCENE = "..."` to stdout."""
import json, math, random, sys

random.seed(11)
W, H = 1600, 1000
FS, LH, CW = 7.5, 8.3, 4.5
K = 10 / LH   # scale of the old 10-px grid
COLS, ROWS = int(W / CW) + 2, int(H / LH)

def esc(s):
    # no "/*" or "*/" pairs (the app reads them as CSS comments), no "--"
    while "/*" in s or "*/" in s or "--" in s:
        s = s.replace("/*", "/+").replace("*/", "+/").replace("--", "-=")
    # the app reads a backslash as an escape (it counts against a limit), and quotes, & and brackets grow or nest
    s = s.replace("\\", "^").replace("'", ",").replace("`", ".").replace('"', ":").replace("&", "+").replace("<", "^").replace(">", "^").replace("(", "^").replace(")", "^")
    return s

G = {}
def rnd(i, j, k=0):
    key = (i, j, k)
    if key not in G:
        G[key] = random.random()
    return G[key]
def noise(x, y, k=0):
    i, j = math.floor(x), math.floor(y); fx, fy = x - i, y - j
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = rnd(i, j, k) + (rnd(i + 1, j, k) - rnd(i, j, k)) * sx
    b = rnd(i, j + 1, k) + (rnd(i + 1, j + 1, k) - rnd(i, j + 1, k)) * sx
    return a + (b - a) * sy

# grids: per layer a dict (r, c) -> char
LAYERS = ["far", "mid", "near"]
grid = {L: {} for L in LAYERS}
DENSE = " .:-=+*#%$"

def put(L, r, c, ch):
    if 0 <= r < ROWS and 0 <= c < COLS and ch != " ":
        grid[L][(r, c)] = ch

def pine(L, cx, base_r, hp, w, lit=0.0, trunk=4, sparse=0.0):
    """Tiered pine. cx col, base_r row of the canopy foot, hp height in rows, w half-width at base."""
    top = base_r - hp
    tiers = max(3, int(hp // (7 * K)))
    tl = hp / tiers
    for y in range(hp):
        r = top + y
        t = (y % tl) / tl                       # position inside a tier, 0 top .. 1 bottom
        hw = (y / hp) * w * (0.45 + 0.55 * t) + 0.6
        hw += (noise(r * 0.7, cx * 0.1, 3) - 0.5) * 1.2
        for c in range(int(cx - hw), int(cx + hw) + 1):
            dx = (c - cx) / max(hw, 1)          # -1 left .. +1 right
            edge = 1 - min(1, (hw - abs(c - cx)) / 2.2)   # 1 at the outline
            shade = 0.35 + 0.35 * noise(c * 0.5, r * 0.8, 1) + 0.25 * max(0, dx) * lit + 0.25 * edge * (1 - t)
            shade -= 0.25 * (t > 0.85)          # dark band under each tier
            if random.random() < sparse:
                continue
            ch = DENSE[max(1, min(len(DENSE) - 1, int(shade * len(DENSE))))]
            if abs(c - cx) > hw - 1 and random.random() < 0.5:
                ch = random.choice("^/\\" if dx < 0 else "^\\/")
            put(L, r, c, ch)
    for y in range(trunk):
        put(L, base_r + y, int(cx), "|")
        if random.random() < 0.5:
            put(L, base_r + y, int(cx) + 1, "!")

# far layer: rolling ridge plus small pines, hazy
for c in range(COLS):
    h = (30 + 10 * noise(c * 0.025 / K, 1.7, 5)) * K
    for y in range(int(h)):
        r = ROWS - 1 - y
        if random.random() < 0.0:
            put("far", r, c, random.choice(".:-:."))
for _ in range(60):
    cx = random.randint(0, COLS)
    hp = int(random.randint(12, 22) * K)
    base = ROWS - int((26 + 10 * noise(cx * 0.025 / K, 1.7, 5)) * K)
    pine("far", cx, base, hp, hp * 0.35, lit=0.6, trunk=0, sparse=0.55)

# mid layer
for _ in range(44):
    cx = random.randint(10, COLS - 10)
    hp = int(random.randint(22, 38) * K)
    base = ROWS - int(random.randint(14, 22) * K)
    pine("mid", cx, base, hp, hp * 0.33, lit=0.8, trunk=3, sparse=0.08)

# near layer: tall pines framing the edges, away from the middle
for side in (0, 1):
    for _ in range(7):
        cx = random.randint(-8, int(52 * K)) if side == 0 else random.randint(COLS - int(52 * K), COLS + 8)
        hp = int(random.randint(48, 74) * K)
        base = ROWS - int(random.randint(5, 10) * K)
        pine("near", cx, base, hp, hp * 0.3, lit=1.0, trunk=int(5 * K))
# undergrowth band along the bottom
for c in range(COLS):
    h = (4 + 4 * noise(c * 0.08 / K, 7.3, 6)) * K
    for y in range(int(h)):
        put("near", ROWS - 1 - y, c, random.choice(",;'`|/\\" if y < 2 else ".,:'`"))

# pond under the moon, cleared from the trees
PC, PR, PRX, PRY = int(COLS * 0.72), ROWS - int(12 * K), 48 * K, 5.5 * K
MOONC = int(COLS * 0.79)
pond, glint = {}, {}
def shore(th):
    """Irregular shoreline: a wider left lobe, a small inlet, noisy edge (radius multiplier)."""
    return (1 + 0.20 * math.sin(2 * th + 0.7) + 0.12 * math.sin(3 * th + 1.9) + 0.07 * math.sin(7 * th + 0.4)
            + 0.22 * (noise(th * 1.3 + 5, 2.2, 9) - 0.5))
def in_pond(c, r):
    dx, dy = (c - PC) / PRX, (r - PR) / PRY
    return math.hypot(dx, dy) <= shore(math.atan2(dy, dx))
for r in range(0):  # pond removed
    for c in range(COLS):
        if in_pond(c, r):
            for L in LAYERS:
                grid[L].pop((r, c), None)
            spread = 2 + (r - (PR - PRY)) * 0.9
            if abs(c - MOONC) < spread and random.random() < 0.85:
                glint[(r, c)] = random.choice("|:!'")
            else:
                v = noise(c * 0.35, r * 1.7, 8)
                ch = "~" if v > 0.55 else "-" if v > 0.38 else "." if v > 0.22 else " "
                if ch != " ":
                    pond[(r, c)] = ch

# (pond removed)
for k in range(0):
    th = random.uniform(0, 2 * math.pi)
    if math.sin(th) < -0.2 and random.random() < 0.7:
        continue                                   # fewer on the far bank
    rr = shore(th) * random.uniform(1.0, 1.12)
    c, r = int(PC + rr * PRX * math.cos(th)), int(PR + rr * PRY * math.sin(th))
    if in_pond(c, r):
        continue
    ch = random.choice("||,;!:.oO")
    put("near", r, c, ch)
    if ch in "|!" and random.random() < 0.6:
        put("near", r - 1, c, random.choice("|,;"))

# occlusion: nearer layers hide farther ones
for (r, c) in list(grid["near"]):
    grid["mid"].pop((r, c), None); grid["far"].pop((r, c), None)
for (r, c) in list(grid["mid"]):
    grid["far"].pop((r, c), None)


# ASCII northern lights: curtains of streak characters along two wavy bands in the sky
au_g, au_v = {}, {}
for c in range(COLS):
    x = c / COLS
    for cells, base, amp, ph, hgt in ((au_g, 0.30, 0.07, 0.4, 11), (au_v, 0.20, 0.06, 2.1, 8)):
        yc = base + amp * math.sin(x * 6.3 + ph) + 0.035 * math.sin(x * 17 + ph * 2) + 0.04 * (noise(x * 9, ph, 11) - 0.5)
        top = int(yc * ROWS)
        h = int(hgt * (0.5 + noise(x * 14, ph + 3, 12)) * K)
        strength = 0.35 + 0.65 * noise(x * 7, ph + 7, 13)
        for y in range(h):
            r = top + y
            if r < 1 or r >= ROWS:
                continue
            t = y / max(1, h)                      # 0 top .. 1 bottom (curtains glow brightest low)
            p_on = strength * (0.25 + 0.75 * t) * (1 - 0.6 * (t > 0.85))
            if random.random() < p_on * 0.75:
                cells[(r, c)] = "|" if t > 0.55 and random.random() < 0.6 else (":" if t > 0.25 else ".")
# keep the aurora behind the trees and the moon
for (r, c) in list(au_g) + list(au_v):
    if any((r, c) in grid[L] for L in LAYERS):
        au_g.pop((r, c), None); au_v.pop((r, c), None)

# stars where nothing else is
stars = {}
for r in range(int(ROWS * 0.7)):
    for c in range(COLS):
        if any((r, c) in grid[L] for L in LAYERS):
            continue
        x = random.random()
        if x < 0.005:
            stars[(r, c)] = "."
        elif x < 0.0065:
            stars[(r, c)] = "`"
        elif x < 0.0072:
            stars[(r, c)] = "+"

def rows_of(cells):
    rows = {}
    for (r, c), ch in cells.items():
        rows.setdefault(r, {})[c] = ch
    out = {}
    for r, d in rows.items():
        m = max(d)
        out[r] = "".join(d.get(c, " ") for c in range(m + 1))
    return out

out = []
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
out.append("""<style>
text{font-family:ui-monospace,Menlo,Consolas,monospace;white-space:pre;font-size:7.5px}
.star{fill:#a8c4b4;fill-opacity:.45}
.far{fill:#4f8f80;fill-opacity:.42}
.mid{fill:url(#mid)}
.near{fill:url(#near)}
.ring{fill:#b4e2ff;font-size:8px}
.b1{animation:breathe 9s steps(54) infinite alternate}
.b2{animation:breathe 12s steps(72) infinite alternate-reverse}
@keyframes breathe{from{fill-opacity:.84}to{fill-opacity:1}}
.spin{transform-box:fill-box;transform-origin:50% 50%;animation:spin 240s steps(1440) infinite}
.lamp{fill:#ffc27a;font-size:11px;animation:shine 5s steps(30) infinite alternate}
.lglow{animation:shine 5s steps(30) infinite alternate}
.d1{animation-delay:-1.5s}
.d2{animation-delay:-3.5s}
.fly{fill:#eaf7a0;font-size:10px;animation:drift 18s steps(108) infinite alternate,flicker 5s steps(30) infinite alternate}
.v0{animation-duration:18s,5s;animation-timing-function:steps(108),steps(30);animation-delay:-4s,-1s}
.v1{animation-duration:23s,6.5s;animation-timing-function:steps(138),steps(39);animation-delay:-11s,-3s}
.v2{animation-duration:27s,7.5s;animation-timing-function:steps(162),steps(45);animation-delay:-7s,-5s}
.v3{animation-duration:20s,5.5s;animation-timing-function:steps(120),steps(33);animation-delay:-15s,-2s}
.mtex{fill:url(#mface);font-size:7px;font-weight:700;fill-opacity:.95;animation:mglow 14s steps(84) infinite alternate}
@keyframes mglow{from{fill-opacity:.8}to{fill-opacity:1}}
.aug{fill:url(#auc);animation:aur 26s steps(78) infinite alternate}
.auv{fill:url(#auc2);animation:aurv 33s steps(99) infinite alternate-reverse}
@keyframes aur{0%{transform:translateX(-24px);fill-opacity:.45}50%{fill-opacity:.75}100%{transform:translateX(30px);fill-opacity:.55}}
@keyframes aurv{0%{transform:translateX(-24px);fill-opacity:.35}50%{fill-opacity:.6}100%{transform:translateX(30px);fill-opacity:.45}}
.aw1,.aw2,.swn,.swm{transform-box:fill-box;transform-origin:50% 100%}
.aw1{animation:wig 8s steps(12) infinite alternate}
.aw2{animation:wig 12s steps(18) infinite alternate-reverse}
@keyframes wig{0%{transform:translateX(-7px) skewX(-3deg)}25%{transform:translateX(-3px) skewX(-1deg) scaleY(1.02)}50%{transform:translateX(1px) skewX(0deg) scaleY(1.04)}75%{transform:translateX(5px) skewX(1.5deg) scaleY(1.02)}100%{transform:translateX(8px) skewX(3deg)}}
.swn{animation:sway 16s steps(24) infinite alternate}
.swm{animation:sway 20s steps(30) infinite alternate-reverse}
@keyframes sway{0%{transform:skewX(-.3deg)}25%{transform:skewX(-.21deg)}50%{transform:skewX(0deg)}75%{transform:skewX(.21deg)}100%{transform:skewX(.3deg)}}
.flock{fill:#a9c2b8;fill-opacity:.75}
.k0{animation:fly 52s steps(156) infinite;animation-delay:-12s}
.k1{animation:fly 68s steps(204) infinite;animation-delay:-40s}
@keyframes fly{0%{transform:translate(0,0)}50%{transform:translate(860px,-26px)}100%{transform:translate(1760px,8px)}}
.wu{animation:flap 1s steps(1) infinite}
.wd{fill-opacity:0;animation:flap2 1s steps(1) infinite}
.f1{animation-delay:-.5s}
@keyframes flap{0%{fill-opacity:1}50%{fill-opacity:0}}
@keyframes flap2{0%{fill-opacity:0}50%{fill-opacity:1}}
.shoot{fill:#f2f8ff;font-size:9px;font-weight:700;fill-opacity:0}
.s0{animation:sh0 19s infinite;animation-delay:-3s}
@keyframes sh0{0%{fill-opacity:0;transform:translateX(0);animation-timing-function:steps(1)}94.73684%{fill-opacity:.95;transform:translateX(0);animation-timing-function:steps(4)}98.24561%{fill-opacity:0;transform:translateX(280px);animation-timing-function:steps(1)}100%{fill-opacity:0;transform:translateX(280px)}}
.s1{animation:sh1 27s infinite;animation-delay:-14s}
@keyframes sh1{0%{fill-opacity:0;transform:translateX(0);animation-timing-function:steps(1)}96.29630%{fill-opacity:.95;transform:translateX(0);animation-timing-function:steps(4)}98.76543%{fill-opacity:0;transform:translateX(280px);animation-timing-function:steps(1)}100%{fill-opacity:0;transform:translateX(280px)}}
.s2{animation:sh2 33s infinite;animation-delay:-24s}
@keyframes sh2{0%{fill-opacity:0;transform:translateX(0);animation-timing-function:steps(1)}96.96970%{fill-opacity:.95;transform:translateX(0);animation-timing-function:steps(4)}98.98990%{fill-opacity:0;transform:translateX(280px);animation-timing-function:steps(1)}100%{fill-opacity:0;transform:translateX(280px)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes shine{from{fill-opacity:.5}to{fill-opacity:.95}}
@keyframes flicker{from{fill-opacity:.12}to{fill-opacity:.6}}
@keyframes drift{from{transform:translate(0,0)}to{transform:translate(32px,-38px)}}
</style>""")
out.append('<defs>'
           '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#060c09"/><stop offset=".5" stop-color="#0b1711"/><stop offset="1" stop-color="#10201a"/></linearGradient>'
           f'<linearGradient id="mid" gradientUnits="userSpaceOnUse" x1="0" y1="{H*0.45:.0f}" x2="0" y2="{H}"><stop offset="0" stop-color="#6fae86"/><stop offset="1" stop-color="#2c5a40"/></linearGradient>'
           f'<linearGradient id="near" gradientUnits="userSpaceOnUse" x1="0" y1="{H*0.2:.0f}" x2="0" y2="{H}"><stop offset="0" stop-color="#8fcf9f"/><stop offset=".5" stop-color="#4f8f63"/><stop offset="1" stop-color="#1f4732"/></linearGradient>'
           '<radialGradient id="halo"><stop offset="0" stop-color="#9ad6ff" stop-opacity=".4"/><stop offset=".45" stop-color="#5aa7d6" stop-opacity=".13"/><stop offset="1" stop-color="#5aa7d6" stop-opacity="0"/></radialGradient>'
           '<radialGradient id="mface" gradientUnits="userSpaceOnUse" cx="1322" cy="132" r="80"><stop offset="0" stop-color="#d6dde2"/><stop offset=".6" stop-color="#9aa6ae"/><stop offset="1" stop-color="#5f6c75"/></radialGradient>'
           '<radialGradient id="warm"><stop offset="0" stop-color="#ffb35c" stop-opacity=".45"/><stop offset="1" stop-color="#ffb35c" stop-opacity="0"/></radialGradient>'
           '</defs>')
out.append(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')
# northern lights: soft bands that drift and breathe slowly; plus three occasional shooting stars
out.append('<defs><linearGradient id="au1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7cf0b4" stop-opacity="0"/><stop offset=".5" stop-color="#7cf0b4" stop-opacity=".22"/><stop offset="1" stop-color="#3fbf8f" stop-opacity="0"/></linearGradient>'
           '<linearGradient id="au2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a7cf0" stop-opacity="0"/><stop offset=".55" stop-color="#8f8cf5" stop-opacity=".16"/><stop offset="1" stop-color="#5aa7d6" stop-opacity="0"/></linearGradient>'
           f'<linearGradient id="auc" gradientUnits="userSpaceOnUse" x1="0" y1="{H*0.12:.0f}" x2="0" y2="{H*0.45:.0f}"><stop offset="0" stop-color="#f2a0b8"/><stop offset=".35" stop-color="#d98ad8"/><stop offset=".7" stop-color="#9b8cf2"/><stop offset="1" stop-color="#6f9ef2"/></linearGradient>'
           f'<linearGradient id="auc2" gradientUnits="userSpaceOnUse" x1="0" y1="{H*0.05:.0f}" x2="0" y2="{H*0.35:.0f}"><stop offset="0" stop-color="#e8788f"/><stop offset=".5" stop-color="#c58ce6"/><stop offset="1" stop-color="#7f8ff0"/></linearGradient>'
           '<linearGradient id="shoot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="1" stop-color="#f4fbff" stop-opacity=".9"/></linearGradient></defs>')
out.append(f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
for k, (x, y) in enumerate(((300, 90), (900, 60), (1150, 140))):
    out.append(f'<g transform="rotate(18 {x} {y})"><text class="shoot s{k}" x="{x}" y="{y}">.  .  : :+*</text></g>')
out.append('</svg>')


# eclipse moon pinned top-right (drawn first so the near pines can cover its foot)
cx, cy, R0 = 1340, 150, 60
out.append(f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="xMaxYMin meet">')
out.append(f'<circle cx="{cx}" cy="{cy}" r="200" fill="url(#halo)"/>')
out.append(f'<circle cx="{cx}" cy="{cy}" r="{R0 - 5}" fill="#11171b"/>')
ring = []
for k, (rad, n, chars) in enumerate(((R0 + 1, 60, "oO0Oo"),)):
    for i in range(n):
        a = 2 * math.pi * i / n
        ch = chars[i % len(chars)]
        if ch.strip():
            ring.append(f'<text x="{cx + rad * math.cos(a) - 2.4:.1f}" y="{cy + rad * math.sin(a) + 2.8:.1f}" opacity="{max(0.15, 0.95 - k * 0.15):.2f}">{ch}</text>')
# moon surface: cracked ASCII tiles (Voronoi cells); cracks are gaps that show the dark disc
tex = []
MCW, MLH = 4.2, 5.4
mr = random.Random(7)
RM = R0 - 6
seeds = []
for gy in range(-3, 4):
    for gx in range(-3, 4):
        sx = (gx + mr.uniform(-0.38, 0.38)) * RM / 3.1
        sy = (gy + mr.uniform(-0.38, 0.38)) * RM / 3.1
        if math.hypot(sx, sy) < RM + 6:
            seeds.append((sx, sy, mr.choice("##%%8*+")))
for j in range(-int(RM / MLH), int(RM / MLH) + 1):
    y = j * MLH
    row = []
    for i in range(-int(RM / MCW), int(RM / MCW) + 1):
        xx = i * MCW
        d = math.hypot(xx, y) / RM
        if d >= 1:
            row.append(" ")
            continue
        best = sorted(((sx - xx) ** 2 + (sy - y) ** 2, ch) for sx, sy, ch in seeds)[:2]
        d1, d2 = math.sqrt(best[0][0]), math.sqrt(best[1][0])
        if d2 - d1 < 2.7:
            row.append(" ")
        elif d > 0.93:
            row.append(":")
        else:
            row.append(best[0][1])
    line = "".join(row).rstrip()
    if line.strip():
        lead = len(line) - len(line.lstrip())
        tex.append(f'<text x="{cx - int(RM / MCW) * MCW + lead * MCW:.1f}" y="{cy + y + 1.6:.1f}">{line.strip()}</text>')
out.append('<g class="mtex">' + "".join(tex) + '</g>')
out.append('<g class="ring spin">' + "".join(ring) + "</g>")
for k, rr in enumerate((R0 + 24, R0 + 33, R0 + 44)):
    out.append(f'<circle class="spin" cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="#b4e2ff" stroke-width="1.4" stroke-dasharray="1.2 {4 + k * 3}" stroke-linecap="round" opacity="{0.55 - k * 0.15:.2f}"/>')
out.append("</svg>")

out.append(f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice">')
import re as _re
def emit(cells, cls, alt=False, gap=20, altn=("b1", "b2")):
    """Rows grouped by class: the class sits on a <g>, the <text> rows carry none (keeps style names few)."""
    groups = {}
    for r, s in sorted(rows_of(cells).items()):
        c2 = f"{cls} {altn[r % 2]}".strip() if alt else cls
        y = f"{(r + 1) * LH:.1f}".rstrip("0").rstrip(".")
        for m in _re.finditer(r"\S(?:.*?\S)?(?= {%d,}|$)" % gap, s):
            groups.setdefault(c2, []).append(f'<text x="{m.start() * CW:.1f}" y="{y}">{esc(m.group(0))}</text>')
    for c2, items in groups.items():
        out.append(f'<g class="{c2}">' + "".join(items) + "</g>")
for (r, c), ch in list(stars.items())[::3]:
    out.append(f'<circle cx="{c * CW:.0f}" cy="{r * LH:.0f}" r="{0.9 if ch == "." else 1.4}" fill="#a8c4b4" opacity=".5"/>')
out.append('<g class="auv">'); emit(au_v, "", True, gap=5, altn=("aw1", "aw2")); out.append('</g>')
out.append('<g class="aug">'); emit(au_g, "", True, gap=5, altn=("aw2", "aw1")); out.append('</g>')
# birds: two small ASCII flocks gliding across the sky, wings flapping slowly
for k, (y0, n) in enumerate(((330, 4), (250, 3))):
    birds = []
    for i in range(n):
        bx, by = -60 - i * 26 - (i % 2) * 8, y0 + (i % 2) * 12 + i * 4
        birds.append(f'<g transform="translate({bx} {by})"><text class="wu f{i % 2}">v</text><text class="wd f{i % 2}">-</text></g>')
    out.append(f'<g class="flock k{k}">' + "".join(birds) + '</g>')
emit(grid["far"], "far", gap=6)
out.append('<g class="swm">'); emit(grid["mid"], "mid", True); out.append('</g>')
pts = []
for i in range(48):
    th = 2 * math.pi * i / 48
    rr = shore(th) * 0.97
    pts.append(f"{(PC + rr * PRX * math.cos(th)) * CW:.0f},{(PR + 0.5 + rr * PRY * math.sin(th)) * LH:.0f}")

out.append('<g class="swn">'); emit(grid["near"], "near", True); out.append('</g>')
# lanterns: warm glow plus a bright mark, low among the near trees
for i in range(7):
    c = random.choice(list(range(18, 77)) + list(range(COLS - 77, COLS - 18)))
    r = random.randint(ROWS - int(24 * K), ROWS - int(9 * K))
    x, y = c * CW, (r + 1) * LH
    d = -random.uniform(0, 5)
    out.append(f'<circle class="lglow d{i % 3}" cx="{x + 3:.0f}" cy="{y - 3:.0f}" r="26" fill="url(#warm)"/>')
    out.append(f'<text class="lamp d{i % 3}" x="{x:.0f}" y="{y}">*</text>')
for _ in range(40):
    x, y = random.randint(60, W - 60), random.randint(int(H * 0.4), H - 60)
    d1, d2 = random.uniform(16, 28), random.uniform(4.5, 8)
    out.append(f'<text class="fly v{_ % 4}" x="{x}" y="{y}">{random.choice(["*", "+", "."])}</text>')
out.append("</svg>")
out.append("</svg>")

svg = "".join(out)

# Two layers: the forest as a still picture (drawn once), and a small moving picture on top holding
# only what animates. The app redraws a whole animated picture on every tick, so the 30,000 still
# letters must not be in the moving one.
import re as _re2
MOVING = [
    r'<g class="auv">(?:<g class="aw\d">.*?</g>)*</g>',
    r'<g class="aug">(?:<g class="aw\d">.*?</g>)*</g>',
    r'<g class="flock k\d">(?:<g transform="[^"]*">.*?</g>)*</g>',
    r'<g transform="rotate[^"]*"><text class="shoot[^"]*"[^>]*>.*?</text></g>',
    r'<circle class="lglow[^"]*"[^>]*/>',
    r'<text class="lamp[^"]*"[^>]*>.*?</text>',
    r'<text class="fly[^"]*"[^>]*>.*?</text>',
    r'<g class="ring spin">.*?</g>',
    r'<circle class="spin"[^>]*/>',
]
head_end = svg.index("</defs>", svg.index("<defs>")) + len("</defs>")
moving = {"sky": [], "moon": [], "forest": []}
def section_of(pos):
    # which nested svg a match sits in, by the last nested opening before it
    a = svg.rfind('preserveAspectRatio="xMaxYMin meet"', 0, pos)
    b = svg.rfind('preserveAspectRatio="xMidYMax slice"', 0, pos)
    c = svg.rfind('<svg width="100%" height="100%" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice"', 0, pos)
    best = max(a, b, c)
    return "moon" if best == a else "forest" if best == b else "sky"
spans = []
for pat in MOVING:
    for m in _re2.finditer(pat, svg, _re2.S):
        spans.append((m.start(), m.end()))
spans.sort()
still = []
last = 0
for a0, b0 in spans:
    moving[section_of(a0)].append(svg[a0:b0])
    still.append(svg[last:a0])
    last = b0
still.append(svg[last:])
still_svg = "".join(still).replace("</style>", "*{animation:none!important}\n</style>", 1)
root_open = svg[:svg.index(">") + 1]
style_defs = svg[svg.index("<style>"):svg.index("</style>") + 8] + "".join(_re2.findall(r"<defs>.*?</defs>", svg, _re2.S))
nest = {"sky": "xMidYMid slice", "moon": "xMaxYMin meet", "forest": "xMidYMax slice"}
moving_svg = root_open + style_defs + "".join(
    f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="{nest[k]}">' + "".join(v) + "</svg>"
    for k, v in moving.items() if v) + "</svg>"
sys.stderr.write(f"still length: {len(still_svg)}, moving length: {len(moving_svg)}, moving pieces: {len(spans)}\n")
sys.stdout.write("// Generated: moonlit ASCII grove (tiered pines in 3 depth layers, eclipse moon, northern lights, lanterns, fireflies).\n")
sys.stdout.write("// SCENE is the still forest; MOTION holds only what moves, drawn over it.\n")
sys.stdout.write("export const SCENE = " + json.dumps(still_svg) + "\n")
sys.stdout.write("export const MOTION = " + json.dumps(moving_svg) + "\n")
