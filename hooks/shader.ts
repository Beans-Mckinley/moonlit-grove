// Moonlit grove, live: the still forest picture, gently moved on the GPU.
// The picture pass only bends the scene (pine sway, aurora ripple), so it stays cheap and sharp.
// Birds, fireflies and the shooting star are small points drawn on top, costing only where they are.
// Under Reduce Motion, or where shaders don't play, the still Svg shows instead.
import {
  clamp, exp, floor, fract, length, max, min, picture, px, scene, shader, shapes, sin, size, smoothstep, still, time, vec2, vec4,
} from 'claude-code/shader'

const hash = (x: number, y: number) => fract(sin(x * 127.1 + y * 311.7) * 43758.5453)

// A spot in points as the -1..1 place a shape wants.
const place = (x: number, y: number) => vec4((x / size.x) * 2 - 1, (y / size.y) * 2 - 1, 0, 1)

// Distance from p to the segment a..b.
const seg = (p: vec2, a: vec2, b: vec2) => {
  const ab = vec2(b - a)
  const t = clamp(((p.x - a.x) * ab.x + (p.y - a.y) * ab.y) / max(ab.x * ab.x + ab.y * ab.y, 0.0001), 0, 1)
  return length(vec2(p - a - ab * t))
}

const grove = picture((p): vec4 => {
  const t = time * (1 - still)
  const x = p.point.x
  const y = p.point.y
  const u = p.uv.x
  const v = p.uv.y

  // The moon is pinned top right at a scale that fits the window (the scene's xMaxYMin meet).
  const m = max(min(size.x / 1600, size.y / 1000), 0.01)
  const moonDist = length(vec2(x - (size.x - 260 * m), y - (size.y - 150 * m))) / m
  const offMoon = smoothstep(190, 240, moonDist)

  // Pines: a very gentle lean that grows with height, a slow gust rolling across.
  const forest = 1 - smoothstep(0.62, 0.8, v)
  const sway = 2.2 * forest * v * v * (sin(t * 0.33 + u * 2.4) * 0.7 + sin(t * 0.21 + u * 5.1 + 1.3) * 0.3)

  // Northern lights: a slow wavy ripple through the upper sky.
  const sky = smoothstep(0.5, 0.65, v) * offMoon
  const ripple = sky * (sin(v * 22 + t * 0.55 + sin(u * 3 + t * 0.2) * 1.4) * 3.2 + sin(u * 9 - t * 0.4) * 1.2)
  const bob = sky * sin(u * 6 + t * 0.35) * 1.6

  // Shift by whole pixels only, so the ASCII letters stay crisp instead of smearing between pixels.
  const dx = floor((sway + ripple) / px + 0.5) * px
  const dy = floor(bob / px + 0.5) * px
  const base = scene.sample(vec2(clamp((x + dx) / size.x, 0, 1), clamp((y + dy) / size.y, 0, 1)))
  return vec4(base.r, base.g, base.b, 1)
})

// Fireflies: 14 soft yellow-green glows drifting low among the trees.
const fireflies = shapes(
  { count: 14, draw: 'points', cover: 0.02, blend: 'add' },
  (i) => {
    const t = time * (1 - still)
    const hx = hash(i, 1.7)
    const hy = hash(i, 9.2)
    const fx = hx * size.x + sin(t * (0.08 + hx * 0.06) + i) * 40
    const fy = (0.08 + hy * 0.42) * size.y + sin(t * (0.07 + hy * 0.05) + i * 2.3) * 30
    const flick = 0.45 + 0.55 * (0.5 + 0.5 * sin(t * (0.6 + hx * 0.5) + i * 4.1))
    return { at: place(fx, fy), size: min(16 / px, 64), a: vec4(flick * (1 - still), 0, 0, 0), hide: still > 0.5 }
  },
  (s) => {
    const d = length(vec2(s.coord - 0.5)) * 2
    const g = exp(-d * d * 5) * s.a.x * 0.6
    return vec4(0.92 * g, 0.97 * g, 0.63 * g, g)
  },
)

// Birds: two flocks of four small "v" marks gliding left to right, wings beating slowly.
const birds = shapes(
  { count: 8, draw: 'points', cover: 0.02 },
  (i) => {
    const t = time * (1 - still)
    const k = i < 4 ? 0 : 1
    const j = i - k * 4
    const fx = fract(t / (k === 0 ? 52 : 68) + k * 0.47) * (size.x + 240) - 120
    const fy = size.y * (k === 0 ? 0.67 : 0.75) + sin(t * 0.25 + k * 2) * 10
    const bx = fx - j * 22 - (j % 2) * 6
    const by = fy - (j % 2) * 10 - j * 3
    const flap = sin(t * 4.8 + j * 1.7 + k * 0.9)
    return { at: place(bx, by), size: min(14 / px, 64), a: vec4(flap, 0, 0, 0), hide: still > 0.5 }
  },
  (s) => {
    const c = vec2(s.coord)
    const tip = 0.5 - 0.06 - 0.17 * s.a.x
    const d = min(seg(c, vec2(0.18, tip), vec2(0.5, 0.56)), seg(c, vec2(0.5, 0.56), vec2(0.82, tip)))
    const a = (1 - smoothstep(0.035, 0.09, d)) * 0.8
    return vec4(0.66 * a, 0.76 * a, 0.72 * a, a)
  },
)

// A shooting star, about every 24 s for a second and a bit: a bright head and a fading tail.
const star = shapes(
  { count: 8, draw: 'points', cover: 0.01, blend: 'add' },
  (i) => {
    const t = time * (1 - still)
    const cyc = fract(t / 24)
    const live = smoothstep(0.9, 0.905, cyc) * (1 - smoothstep(0.945, 0.95, cyc))
    const n = hash(1 + t / 24 - cyc, 3.3)
    const run = clamp((cyc - 0.9) / 0.05, 0, 1)
    const back = i * 6
    const hx = size.x * (0.1 + 0.5 * n) + run * 300 - back
    const hy = size.y * (0.93 - 0.08 * n) - run * 100 + back / 3
    return { at: place(hx, hy), size: min(5 / px, 64), a: vec4(live * (1 - i / 8), 0, 0, 0), hide: live < 0.01 }
  },
  (s) => {
    const d = length(vec2(s.coord - 0.5)) * 2
    const g = (1 - smoothstep(0.3, 1, d)) * s.a.x
    return vec4(0.95 * g, 0.98 * g, g, g)
  },
)

export default shader({ fps: 30, passes: [grove, fireflies, birds, star] })
