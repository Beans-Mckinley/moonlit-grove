// Moonlit grove, live: the still forest picture, gently moved on the GPU.
// The pines lean in a soft breeze, the northern lights ripple, two small flocks
// of birds glide past, fireflies drift and a shooting star crosses now and then.
// Under Reduce Motion, or where shaders don't play, the still Svg shows instead.
import {
  clamp, exp, fract, length, max, min, mix, picture, scene, shader, sin, size, smoothstep, still, time, vec2, vec3, vec4,
} from 'claude-code/shader'

const hash = (x: number, y: number) => fract(sin(x * 127.1 + y * 311.7) * 43758.5453)

// Distance from p to the segment a..b.
const seg = (px: number, py: number, ax: number, ay: number, bx: number, by: number) => {
  const vx = bx - ax
  const vy = by - ay
  const t = clamp(((px - ax) * vx + (py - ay) * vy) / max(vx * vx + vy * vy, 0.0001), 0, 1)
  return length(vec2(px - ax - vx * t, py - ay - vy * t))
}

const grove = picture((p): vec4 => {
  const go = 1 - still
  const t = time * go
  const x = p.point.x
  const y = p.point.y
  const u = p.uv.x
  const v = p.uv.y

  // The moon is pinned top right at a scale that fits the window (the scene's xMaxYMin meet).
  const m = min(size.x / 1600, size.y / 1000)
  const mx = size.x - 260 * m
  const my = size.y - 150 * m
  const moonDist = length(vec2(x - mx, y - my)) / max(m, 0.01)
  const offMoon = smoothstep(190, 240, moonDist)

  // Pines: a very gentle lean that grows with height, a slow gust rolling across.
  const forest = 1 - smoothstep(0.62, 0.8, v)
  const lean = v * v * (sin(t * 0.33 + u * 2.4) * 0.7 + sin(t * 0.21 + u * 5.1 + 1.3) * 0.3)
  const sway = 2.2 * lean * forest

  // Northern lights: a slow wavy ripple through the upper sky.
  const sky = smoothstep(0.5, 0.65, v) * offMoon
  const ripple = sky * (sin(v * 22 + t * 0.55 + sin(u * 3 + t * 0.2) * 1.4) * 3.2 + sin(u * 9 - t * 0.4) * 1.2)
  const bob = sky * sin(u * 6 + t * 0.35) * 1.6

  const su = (x + sway + ripple) / size.x
  const sv = (y + bob) / size.y
  const base = scene.sample(vec2(clamp(su, 0, 1), clamp(sv, 0, 1)))
  let col = vec3(base.r, base.g, base.b)

  // Birds: two flocks of small ASCII-like "v" marks gliding left to right, wings beating slowly.
  let bird = 0
  for (let k = 0; k < 2; k++) {
    const period = k === 0 ? 52 : 68
    const fx = fract(t / period + k * 0.47) * (size.x + 240) - 120
    const fy = size.y * (k === 0 ? 0.67 : 0.75) + sin(t * 0.25 + k * 2) * 10
    for (let i = 0; i < 4; i++) {
      const bx = fx - i * 22 - (i % 2) * 6
      const by = fy - (i % 2) * 10 - i * 3
      const flap = sin(t * 4.8 + i * 1.7 + k * 0.9)
      const wy = 1.5 + 2.4 * flap
      const d = min(seg(x, y, bx - 4.5, by + wy, bx, by), seg(x, y, bx, by, bx + 4.5, by + wy))
      bird = max(bird, 1 - smoothstep(0.5, 1.3, d))
    }
  }
  col = vec3(mix(col, vec3(0.66, 0.76, 0.72), bird * 0.8 * go))

  // Fireflies: soft yellow-green glows drifting low among the trees.
  let glow = 0
  for (let i = 0; i < 14; i++) {
    const hx = hash(i, 1.7)
    const hy = hash(i, 9.2)
    const fxp = hx * size.x + sin(t * (0.08 + hx * 0.06) + i) * 40
    const fyp = (0.08 + hy * 0.42) * size.y + sin(t * (0.07 + hy * 0.05) + i * 2.3) * 30
    const d = length(vec2(x - fxp, y - fyp))
    const flick = 0.45 + 0.55 * (0.5 + 0.5 * sin(t * (0.6 + hx * 0.5) + i * 4.1))
    glow = glow + exp(-d * d / 18) * flick
  }
  col = vec3(col + vec3(0.92, 0.97, 0.63) * min(glow, 1) * 0.6 * go)

  // A shooting star, about every 24 s, for a second and a bit.
  const cyc = fract(t / 24)
  const run = clamp((cyc - 0.9) / 0.05, 0, 1)
  const live = smoothstep(0.9, 0.905, cyc) * (1 - smoothstep(0.945, 0.95, cyc))
  const n = hash(1 + t / 24 - cyc, 3.3)
  const sx0 = size.x * (0.1 + 0.5 * n)
  const sy0 = size.y * (0.93 - 0.08 * n)
  const hx2 = sx0 + run * 300
  const hy2 = sy0 - run * 100
  const ds = seg(x, y, hx2 - 46, hy2 + 15, hx2, hy2)
  const along = clamp(1 - length(vec2(x - hx2, y - hy2)) / 50, 0, 1)
  col = vec3(col + vec3(0.95, 0.98, 1) * (1 - smoothstep(0.3, 1.2, ds)) * along * live * go)

  return vec4(col, 1)
})

export default shader({ fps: 30, passes: [grove] })
