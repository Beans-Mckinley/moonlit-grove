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

TOPS = {L: {} for L in LAYERS}      # (r, c) -> tree number, for the top rows that sway
TOP_ROWS = {"far": 0, "mid": 0, "near": 4}
TREES = [0]

def pine(L, cx, base_r, hp, w, lit=0.0, trunk=4, sparse=0.0):
    """Tiered pine. cx col, base_r row of the canopy foot, hp height in rows, w half-width at base."""
    top = base_r - hp
    TREES[0] += 1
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
            if y < TOP_ROWS[L] and 0 <= r < ROWS and 0 <= c < COLS:
                TOPS[L][(r, c)] = TREES[0]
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


# ---------------------------------------------------------------------------------------------
# Output: ONE Svg. The app plays motion only when the backdrop is a single Svg, and holds it
# still for good when one draw of it takes over about 6 ms (tools/weigh_scene.py measures this).
# A draw costs about 2 microseconds per separate text piece, plus more for gradient-filled
# letters, so: solid colors per row, long merged rows, and only small things move.
# Every animation steps on one shared clock of 8 ticks a second (durations, delays and step
# lengths are whole ticks), so the picture changes at most 8 times a second.
# ---------------------------------------------------------------------------------------------
import re as _re
TICK = 0.125
fx = random.Random(23)      # new choices (twinkles, sparkles, sway phases) without disturbing the forest's seed

def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")

def mix(stops, t):
    t = min(1.0, max(0.0, t))
    for (o0, c0), (o1, c1) in zip(stops, stops[1:]):
        if t <= o1:
            u = 0 if o1 == o0 else (t - o0) / (o1 - o0)
            a = [int(c0[i:i + 2], 16) for i in (1, 3, 5)]
            b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
            return "#" + "".join(f"{round(x + (y - x) * u):02x}" for x, y in zip(a, b))
    return stops[-1][1]

def banded(stops, y0, y1, levels):
    """A vertical gradient as one solid color per row (quantized), the way a terminal colors rows."""
    return lambda r: mix(stops, round(((r + 0.5) * LH - y0) / (y1 - y0) * levels) / levels)

FRAGS = [0]
def rows_out(cells, color_of, gap, phase_of=None):
    """cells -> <text> pieces: one per run of letters (runs closer than `gap` spaces are merged),
    grouped by phase class (for motion) and then by fill color."""
    tree = {}
    for r, line in sorted(rows_of(cells).items()):
        y = num((r + 1) * LH)
        ph = phase_of(r) if phase_of else ""
        for m in _re.finditer(r"\S(?:.*?\S)?(?= {%d,}|$)" % gap, line):
            tree.setdefault(ph, {}).setdefault(color_of(r), []).append(f'<text x="{num(m.start() * CW)}" y="{y}">{esc(m.group(0))}</text>')
            FRAGS[0] += 1
    html = []
    for ph, by_color in tree.items():
        inner = "".join(f'<g fill="{col}">' + "".join(t) + "</g>" for col, t in by_color.items())
        html.append(f'<g class="{ph}">{inner}</g>' if ph else inner)
    return "".join(html)

def close_gaps(cells, most, ch="."):
    """fill gaps of up to `most` blanks between letters in a row with a faint letter (haze, not a break)"""
    out_ = dict(cells)
    for r, line in rows_of(cells).items():
        for m in _re.finditer(r"(?<=\S)( {1,%d})(?=\S)" % most, line):
            for c in range(m.start(), m.end()):
                out_[(r, c)] = ch
    return out_

def drop_specks(cells, least):
    """leave out runs shorter than `least` letters that stand alone (stray specks of haze)"""
    out_ = dict(cells)
    for r, line in rows_of(cells).items():
        for m in _re.finditer(r"\S+", line):
            if len(m.group(0)) < least and line[max(0, m.start() - 3):m.start()].strip() == "" and line[m.end():m.end() + 3].strip() == "":
                for c in range(m.start(), m.end()):
                    out_.pop((r, c), None)
    return out_

NEAR = banded([(0, "#8fcf9f"), (0.5, "#4f8f63"), (1, "#1f4732")], 200, 1000, 24)
MID = banded([(0, "#6fae86"), (1, "#2c5a40")], 450, 1000, 16)
FAR = lambda r: "#2a4d43"       # the old #4f8f80 at 42% over the night sky, as one solid color
AUV = banded([(0, "#e8788f"), (0.5, "#c58ce6"), (1, "#7f8ff0")], 50, 350, 12)
AUG = banded([(0, "#f2a0b8"), (0.35, "#d98ad8"), (0.7, "#9b8cf2"), (1, "#6f9ef2")], 120, 450, 12)

CSS = """text{font-family:ui-monospace,Menlo,Consolas,monospace;white-space:pre;font-size:7.5px}
.ring{fill:#b4e2ff;font-size:8px}
.spin{transform-box:fill-box;transform-origin:50% 50%;animation:spin 240s steps(1920) infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.mtex{fill:url(#mface);font-size:7px;font-weight:700;animation:mglow 14s steps(28) infinite alternate}
@keyframes mglow{from{fill-opacity:.8}to{fill-opacity:1}}
.au1{animation:au1 12s steps(24) infinite alternate}
.au2{animation:au2 15s steps(30) infinite alternate-reverse}
@keyframes au1{from{fill-opacity:.45}to{fill-opacity:.75}}
@keyframes au2{from{fill-opacity:.35}to{fill-opacity:.6}}
.r0,.r1,.r2,.r3,.r4,.r5{animation:hop 8s step-end infinite}
.r1{animation-duration:9.5s;animation-delay:-2.25s}
.r2{animation-duration:7s;animation-delay:-4.5s}
.r3{animation-duration:10.5s;animation-delay:-1.125s}
.r4{animation-duration:8.5s;animation-delay:-6.375s}
.r5{animation-duration:11s;animation-delay:-3.625s}
@keyframes hop{0%{transform:translateX(0)}25%{transform:translateX(4.5px)}50%{transform:translateX(0)}75%{transform:translateX(-4.5px)}100%{transform:translateX(0)}}
.sp{fill:#f4b8dc;fill-opacity:0;animation:spk 5s step-end infinite}
@keyframes spk{0%{fill-opacity:0}60%{fill-opacity:.85}75%{fill-opacity:0}}
.t0,.t1,.t2{animation:tip 9s step-end infinite}
.t1{animation-duration:11s;animation-delay:-3s}
.t2{animation-duration:13s;animation-delay:-7.5s}
@keyframes tip{0%{transform:translateX(0)}50%{transform:translateX(4.5px)}100%{transform:translateX(0)}}
.tw{fill:#cfe6dc}
.ta{animation:twa 6s step-end infinite}
.tb{fill-opacity:0;animation:twb 6s step-end infinite}
@keyframes twa{0%{fill-opacity:.75}70%{fill-opacity:0}85%{fill-opacity:.75}}
@keyframes twb{0%{fill-opacity:0}70%{fill-opacity:.95}85%{fill-opacity:0}}
.flock{fill:#a9c2b8;fill-opacity:.75}
.k0{animation:fly 49s steps(196) infinite;animation-delay:-12s}
.k1{animation:fly 64s steps(256) infinite;animation-delay:-40s}
@keyframes fly{0%{transform:translate(0,0)}50%{transform:translate(882px,-26px)}100%{transform:translate(1764px,8px)}}
.wu{animation:flap 1s step-end infinite}
.wd{fill-opacity:0;animation:flap2 1s step-end infinite}
.f1{animation-delay:-.5s}
@keyframes flap{0%{fill-opacity:1}50%{fill-opacity:0}}
@keyframes flap2{0%{fill-opacity:0}50%{fill-opacity:1}}
.lamp{fill:#ffc27a;font-size:11px}
.lamp,.lglow{animation:shine 5s steps(10) infinite alternate}
@keyframes shine{from{fill-opacity:.5}to{fill-opacity:.95}}
.d1{animation-delay:-1.5s}
.d2{animation-delay:-3.5s}
.fly{fill:#eaf7a0;font-size:10px;animation:drift 18s steps(36) infinite alternate,flicker 5s steps(10) infinite alternate}
.v1{animation-duration:23s,6.5s;animation-timing-function:steps(46),steps(13);animation-delay:-11s,-3s}
.v2{animation-duration:27s,7.5s;animation-timing-function:steps(54),steps(15);animation-delay:-7s,-5s}
.v3{animation-duration:20s,5.5s;animation-timing-function:steps(40),steps(11);animation-delay:-15s,-2s}
.v0{animation-delay:-4s,-1s}
@keyframes flicker{from{fill-opacity:.12}to{fill-opacity:.6}}
@keyframes drift{from{transform:translate(0,0)}to{transform:translate(32px,-38px)}}
.shoot{fill:#f2f8ff;font-size:9px;font-weight:700;fill-opacity:0}
.s0{animation:sh0 19s infinite;animation-delay:-3s}
.s1{animation:sh1 27s infinite;animation-delay:-14s}
.s2{animation:sh2 33s infinite;animation-delay:-24s}
"""
# shooting stars: dark until the streak, which crosses in 4 hops of one tick each, then gone
for k, period in enumerate((19, 27, 33)):
    a, b = (period - 1) / period * 100, (period - 0.5) / period * 100
    CSS += (f"@keyframes sh{k}{{0%{{fill-opacity:0;transform:translateX(0);animation-timing-function:step-end}}"
            f"{a:.6f}%{{fill-opacity:.95;transform:translateX(0);animation-timing-function:steps(4)}}"
            f"{b:.6f}%{{fill-opacity:0;transform:translateX(280px);animation-timing-function:step-end}}"
            f"100%{{fill-opacity:0;transform:translateX(280px)}}}}\n")
# reduced motion: the app takes animation out; every moving thing above has a resting place and look.

out = []
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
out.append("<style>" + CSS + "</style>")
out.append('<defs>'
           '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#060c09"/><stop offset=".5" stop-color="#0b1711"/><stop offset="1" stop-color="#10201a"/></linearGradient>'
           '<radialGradient id="halo"><stop offset="0" stop-color="#9ad6ff" stop-opacity=".4"/><stop offset=".45" stop-color="#5aa7d6" stop-opacity=".13"/><stop offset="1" stop-color="#5aa7d6" stop-opacity="0"/></radialGradient>'
           '<radialGradient id="mface" gradientUnits="userSpaceOnUse" cx="1322" cy="132" r="80"><stop offset="0" stop-color="#d6dde2"/><stop offset=".6" stop-color="#9aa6ae"/><stop offset="1" stop-color="#5f6c75"/></radialGradient>'
           '<radialGradient id="warm"><stop offset="0" stop-color="#ffb35c" stop-opacity=".45"/><stop offset="1" stop-color="#ffb35c" stop-opacity="0"/></radialGradient>'
           '</defs>')
out.append(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

# sky layer (fills the screen): stars as dots in two paths, a few twinkling star letters, shooting stars
out.append(f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
dots = {0.9: [], 1.4: []}
for (r, c), ch in list(stars.items())[::3]:
    dots[0.9 if ch == "." else 1.4].append(f"M{c * CW:.0f} {r * LH:.0f}h0")
for rad, d in dots.items():
    out.append(f'<path d="{"".join(d)}" stroke="#a8c4b4" stroke-opacity=".5" stroke-width="{num(rad * 2)}" stroke-linecap="round" fill="none"/>')
tw = [rc for rc, ch in list(stars.items())[1::3] if ch != "."]
fx.shuffle(tw)
for i, (r, c) in enumerate(tw[:8]):
    dl = -fx.randrange(0, 48) * TICK
    x, y = num(c * CW), num((r + 1) * LH)
    out.append(f'<g class="tw"><text class="ta" x="{x}" y="{y}" style="animation-delay:{num(dl)}s">+</text>'
               f'<text class="tb" x="{x}" y="{y}" style="animation-delay:{num(dl)}s">*</text></g>')
    FRAGS[0] += 2
for k, (x, y) in enumerate(((300, 90), (900, 60), (1150, 140))):
    out.append(f'<g transform="rotate(18 {x} {y})"><text class="shoot s{k}" x="{x}" y="{y}">.  .  : :+*</text></g>')
    FRAGS[0] += 1
out.append('</svg>')

# eclipse moon pinned top-right: glow, dark disc, cracked-tile face, turning ring, dotted halos (as before)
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
            ring.append(f'<text x="{cx + rad * math.cos(a) - 2.4:.1f}" y="{cy + rad * math.sin(a) + 2.8:.1f}" fill-opacity="{max(0.15, 0.95 - k * 0.15):.2f}">{ch}</text>')
            FRAGS[0] += 1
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
        FRAGS[0] += 1
out.append('<g class="mtex">' + "".join(tex) + '</g>')
out.append('<g class="ring spin">' + "".join(ring) + "</g>")
for k, rr in enumerate((R0 + 24, R0 + 33, R0 + 44)):
    out.append(f'<circle class="spin" cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="#b4e2ff" stroke-width="1.4" stroke-dasharray="1.2 {4 + k * 3}" stroke-linecap="round" stroke-opacity="{0.55 - k * 0.15:.2f}"/>')
out.append("</svg>")

# the grove, pinned to the foot of the screen
out.append(f'<svg width="100%" height="100%" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice">')
# northern lights: rows of streak letters; each row hops a letter left or right on its own clock,
# the two curtains breathe brighter and dimmer, and a few letters flash on like sparks
hop = lambda r: f"r{(r * 7 + r // 3) % 6}"
out.append('<g class="au2">' + rows_out(close_gaps(au_v, 3), AUV, 30, hop) + '</g>')
out.append('<g class="au1">' + rows_out(close_gaps(au_g, 3), AUG, 30, hop) + '</g>')
cells = sorted(set(au_g) | set(au_v))
fx.shuffle(cells)
for (r, c) in cells[:12]:
    out.append(f'<text class="sp" x="{num(c * CW)}" y="{num((r + 1) * LH)}" style="animation-delay:-{num(fx.randrange(0, 40) * TICK)}s">{fx.choice("|!:")}</text>')
    FRAGS[0] += 1
# birds: two small ASCII flocks gliding across, one letter-width a tick, wings flapping "v" to "-"
for k, (y0, n) in enumerate(((330, 4), (250, 3))):
    birds = []
    for i in range(n):
        bx, by = -60 - i * 26 - (i % 2) * 8, y0 + (i % 2) * 12 + i * 4
        birds.append(f'<g transform="translate({bx} {by})"><text class="wu f{i % 2}">v</text><text class="wd f{i % 2}">-</text></g>')
        FRAGS[0] += 2
    out.append(f'<g class="flock k{k}">' + "".join(birds) + '</g>')

def split_tops(L):
    """the forest layer without its swaying treetops, and the treetops by sway phase"""
    body, tops = {}, {}
    for rc, ch in grid[L].items():
        t = TOPS[L].get(rc)
        if t is None:
            body[rc] = ch
        else:
            tops.setdefault(t % 3, {})[rc] = ch
    return body, tops

out.append(rows_out(close_gaps(drop_specks(grid["far"], 3), 4), FAR, 30))
for L, color in (("mid", MID), ("near", NEAR)):
    body, tops = split_tops(L)
    out.append(rows_out(body, color, 40))
    for ph, cells_ in sorted(tops.items()):
        out.append(f'<g class="t{ph}">' + rows_out(cells_, color, 40) + '</g>')
# lanterns: warm glow plus a bright mark, low among the near trees
for i in range(7):
    c = random.choice(list(range(18, 77)) + list(range(COLS - 77, COLS - 18)))
    r = random.randint(ROWS - int(24 * K), ROWS - int(9 * K))
    x, y = c * CW, (r + 1) * LH
    d = -random.uniform(0, 5)
    out.append(f'<circle class="lglow d{i % 3}" cx="{x + 3:.0f}" cy="{y - 3:.0f}" r="26" fill="url(#warm)"/>')
    out.append(f'<text class="lamp d{i % 3}" x="{x:.0f}" y="{num(y)}">*</text>')
    FRAGS[0] += 1
for _ in range(40):
    x, y = random.randint(60, W - 60), random.randint(int(H * 0.4), H - 60)
    d1, d2 = random.uniform(16, 28), random.uniform(4.5, 8)
    ch = random.choice(["*", "+", "."])
    if _ < 24:
        out.append(f'<text class="fly v{_ % 4}" x="{x}" y="{y}">{ch}</text>')
        FRAGS[0] += 1
out.append("</svg>")
out.append("</svg>")
svg = "".join(out)

# checks: the shared clock, and the limits that fail with no error
for m in _re.finditer(r"(-?[\d.]+)s\b", CSS):
    v = float(m.group(1))
    assert abs(v / TICK - round(v / TICK)) < 1e-6, f"off the clock: {m.group(0)}"
for m in _re.finditer(r"animation:\w+ ([\d.]+)s steps\((\d+)\)", CSS):
    seg = float(m.group(1)) / int(m.group(2))
    assert abs(seg / TICK - round(seg / TICK)) < 1e-6 or m.group(0).startswith("animation:fly"), f"step off the clock: {m.group(0)}"
for bad in ("\\", "/*", "*/", "--", "@"):
    body_text = svg.replace(CSS, "")
    assert bad not in body_text, f"forbidden text: {bad}"
assert "@" not in CSS.replace("@keyframes", ""), "stray at-sign"
spaces = sum(t.count(" ") for t in _re.findall(r">([^<]*)</text>", svg))
sys.stderr.write(f"length {len(svg)}, spaces in text {spaces}, length + 5 x spaces {len(svg) + 5 * spaces}, text pieces {FRAGS[0]}\n")
assert len(svg) + 5 * spaces < 126000, "too long for the still-picture rewrite"
sys.stdout.write("// Generated by tools/gen_scene.py: moonlit ASCII grove (tiered pines in 3 depth layers, eclipse moon,\n")
sys.stdout.write("// northern lights, birds, lanterns, fireflies). One Svg; every animation steps on a shared 8-a-second clock.\n")
sys.stdout.write("export const SCENE = " + json.dumps(svg) + "\n")
