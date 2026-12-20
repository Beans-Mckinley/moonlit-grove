// Moonlit grove, live: the still ASCII forest, moved on the GPU a row of letters at a time.
// Rows slide on their own (pines lean in a soft breeze, aurora rows ripple against each other) and
// each letter twinkles on its own. Birds, fireflies and the shooting star are drawn as chunky
// bitmap letters that hop in small steps, to keep the clunky ASCII feel.
// Under Reduce Motion, or where shaders don't play, the still Svg shows instead.
import {
  clamp, floor, fract, length, max, min, mod, picture, px, scene, shader, shapes, signed, sin, size, smoothstep, still, table, time, vec2, vec3, vec4, int,
} from 'claude-code/shader'

const hash = (x: number, y: number) => fract(sin(x * 127.1 + y * 311.7) * 43758.5453)

// The scene's text grid, in its own units (tools/gen_scene.py: FS, LH, CW).
const LH = 8.3
const CW = 4.5

// 5x7 bitmap letters, one int per row, the top row first: v, -, *, +, ., :
const FONT = table([
  0, 0, 17, 17, 10, 10, 4,
  0, 0, 0, 31, 0, 0, 0,
  0, 4, 21, 14, 21, 4, 0,
  0, 4, 4, 31, 4, 4, 0,
  0, 0, 0, 0, 12, 12, 0,
  0, 12, 12, 0, 12, 12, 0,
], 'int')

// Is the bit of letter g lit at the spot c (0..1 across an 8x8 box)?
const lit = (g: number, c: vec2) => {
  const col = floor(c.x * 8) - 1
  const row = floor(c.y * 8)
  const inside = col >= 0 && col < 5 && row < 7 ? 1 : 0
  const bits = FONT.at(g * 7 + clamp(row, 0, 6))
  return inside * signed((bits >> int(4 - clamp(col, 0, 4))) & 1)
}

// A spot in whole points, as the -1..1 place a shape wants.
const place = (x: number, y: number) => vec4(((floor(x) + 0.5) / size.x) * 2 - 1, ((floor(y) + 0.5) / size.y) * 2 - 1, 0, 1)

const grove = picture((p): vec4 => {
  const t = time * (1 - still)
  const x = p.point.x
  const y = p.point.y

  // Where this pixel falls on the scene's text grid (the root is xMidYMid slice of 1600x1000).
  const s = max(max(size.x / 1600, size.y / 1000), 0.01)
  const sx = (x - (size.x - 1600 * s) / 2) / s
  const sy = (size.y - y - (size.y - 1000 * s) / 2) / s
  const row = floor((sy - 2) / LH)
  const col = floor(sx / CW)
  const yc = (row + 0.5) * LH + 2

  // The moon is pinned top right at a scale that fits the window (the scene's xMaxYMin meet).
  const m = max(min(size.x / 1600, size.y / 1000), 0.01)
  const offMoon = smoothstep(190, 240, length(vec2(x - (size.x - 260 * m), y - (size.y - 150 * m))) / m)

  // Pines: each row leans a little more the higher it is, with a slow gust running up the rows.
  const h = clamp(1 - yc / 1000, 0, 1)
  const trees = smoothstep(250, 420, yc)
  const sway = trees * h * h * (2.6 * sin(t * 0.33) + 0.8 * sin(t * 0.9 - row * 0.35))

  // Northern lights: rows ripple, and neighbouring rows slide against each other.
  const sky = (1 - smoothstep(380, 470, yc)) * offMoon
  const ripple = sky * (3.5 * sin(t * 0.5 + row * 0.55) + 2 * (mod(row, 2) * 2 - 1) * sin(t * 0.37))

  const dx = (sway + ripple) * s

  // Sharpness test: the left half shifts by screen pixels, the right half by whole points
  // and samples the scene at its point centers.
  const left = p.uv.x < 0.5 ? 1 : 0
  const ax = x + floor(dx / px + 0.5) * px
  const bx = floor(x + floor(dx + 0.5)) + 0.5
  const by = floor(y) + 0.5
  const ux = left > 0 ? ax : bx
  const uy = left > 0 ? y : by
  const base = scene.sample(vec2(clamp(ux / size.x, 0, 1), clamp(uy / size.y, 0, 1)))

  // Each letter twinkles on its own: softly in the trees, more in the aurora.
  const amp = 0.08 * trees + 0.3 * sky
  const tw = 1 + amp * sin(t * (0.7 + hash(col, row) * 0.9) + hash(row, col) * 6.283)
  const lum = max(base.r, max(base.g, base.b))
  const f = 1 + (tw - 1) * smoothstep(0.1, 0.25, lum)
  return vec4(vec3(base.r, base.g, base.b) * f, 1)
})

// Steps a second for the hopping things: low on purpose, for the clunky feel.
const hop = (rate: number) => floor(time * (1 - still) * rate) / rate

// Fireflies: 16 letters (*, + and .) hopping about low among the trees.
const fireflies = shapes(
  { count: 16, draw: 'points', cover: 0.02, blend: 'add' },
  (i) => {
    const t = hop(6)
    const hx = hash(i, 1.7)
    const hy = hash(i, 9.2)
    const fx = hx * size.x + sin(t * (0.08 + hx * 0.06) + i) * 40
    const fy = (0.08 + hy * 0.42) * size.y + sin(t * (0.07 + hy * 0.05) + i * 2.3) * 30
    const glow = 0.35 + 0.65 * (0.5 + 0.5 * sin(t * (0.6 + hx * 0.5) + i * 4.1))
    return { at: place(fx, fy), size: min(8 / px, 64), a: vec4(2 + mod(i, 3), glow, 0, 0), hide: still > 0.5 }
  },
  (q) => {
    const g = lit(q.a.x, vec2(q.coord)) * q.a.y * 0.85
    return vec4(0.92 * g, 0.97 * g, 0.63 * g, g)
  },
)

// Birds: two flocks of four, each a "v" that flattens to "-" as it beats its wings.
const birds = shapes(
  { count: 8, draw: 'points', cover: 0.02 },
  (i) => {
    const t = hop(8)
    const k = i < 4 ? 0 : 1
    const j = i - k * 4
    const fx = fract(t / (k === 0 ? 52 : 68) + k * 0.47) * (size.x + 240) - 120
    const fy = size.y * (k === 0 ? 0.67 : 0.75) + sin(t * 0.25 + k * 2) * 10
    const bx = fx - j * 22 - (j % 2) * 6
    const by = fy - (j % 2) * 10 - j * 3
    const up = sin(t * 4.8 + j * 1.7 + k * 0.9) > 0 ? 0 : 1
    return { at: place(bx, by), size: min(8 / px, 64), a: vec4(up, 0, 0, 0), hide: still > 0.5 }
  },
  (q) => {
    const a = lit(q.a.x, vec2(q.coord)) * 0.85
    return vec4(0.66 * a, 0.76 * a, 0.72 * a, a)
  },
)

// A shooting star about every 24 s: a "*" head with a ": : . ." tail, hopping across.
const star = shapes(
  { count: 6, draw: 'points', cover: 0.01, blend: 'add' },
  (i) => {
    const t = hop(12)
    const cyc = fract(t / 24)
    const live = cyc > 0.9 && cyc < 0.95 ? 1 : 0
    const n = hash(1 + t / 24 - cyc, 3.3)
    const run = clamp((cyc - 0.9) / 0.05, 0, 1)
    const back = i * 9
    const hx = size.x * (0.1 + 0.5 * n) + run * 300 - back
    const hy = size.y * (0.93 - 0.08 * n) - run * 100 + back / 3
    const g = i === 0 ? 2 : i < 3 ? 5 : 4
    return { at: place(hx, hy), size: min(8 / px, 64), a: vec4(g, live * (1 - i / 7), 0, 0), hide: live < 0.5 }
  },
  (q) => {
    const g = lit(q.a.x, vec2(q.coord)) * q.a.y
    return vec4(0.95 * g, 0.98 * g, g, g)
  },
)

export default shader({ fps: 30, passes: [grove, fireflies, birds, star] })
