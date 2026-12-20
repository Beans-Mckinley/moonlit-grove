import type { Register, ThemeSetArgs } from 'claude-code'

import { makeColors } from './make-colors.js'
import { MOTION, SCENE } from './scene.js'

// Moonlit grove: deep forest greens. A dark scene, so dark mode only.
const { theme, problems } = makeColors({
  label: 'Moonlit grove',
  only: 'dark',
  roles: { accent: '#62bd88', danger: '#e2685f', success: '#7fcf9a', warning: '#e7aa62', pro: '#a88fd6' },
  dark: {
    gray: {
      anchors: {
        'surface-0': '#0e1a13',
        'surface-1': '#132219',
        'surface-2': '#17281e',
        'surface-3': '#1b2d22',
        'text-primary': '#e8efe9',
        'text-secondary': '#bccbc1',
        'text-muted': '#98aa9f',
      },
    },
  },
})

const BASE: ThemeSetArgs = {
  colors: theme,
  // No blur on the glass: blurring a moving backdrop costs work on every frame, and the app then freezes it.
  // Messages sit on near-solid cards (style below), so text stays readable without it.
  backdrop: { scene: 'moonlit-grove', glass: { blur: 0, tint: '#0b1510', opacity: 0.8 } },
}

// Each message sits on a near-solid dark card, so words never land on bare ASCII.
const card = { backgroundColor: '#0d1912f2', radius: 10, padding: 12, shadow: { y: 2, blur: 10, color: '#00000066' } } as const
const LOOK: ThemeSetArgs = {
  ...BASE,
  style: {
    Text: { color: '#e8efe9' },
    UserMessage: { ...card, backgroundColor: '#17281ef2', color: '#eef4ef' },
    AssistantMessage: { ...card, color: '#e8efe9' },
    ToolUse: { color: '#cfe0d4', backgroundColor: '#0d1912e6', radius: 6, paddingX: 8 },
  },
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const unpainted = problems.find(line => line.startsWith("Desktop won't paint"))
    if (unpainted !== undefined) {
      $.ui.toast(unpainted)
    }
    let set
    try {
      set = await $.theme.set(LOOK)
    } catch (error) {
      $.ui.log(String(error))
      set = await $.theme.set(BASE)
    }
    if (!set.isDrawn) {
      $.ui.status(set.reason)
    }
    return next(e)
  })

  on('ui.render', { component: 'Backdrop' }, ($, e, next) => {
    if (e.surface !== 'desktop' && e.surface !== 'mobile') {
      return next(e)
    }
    const { Box, Svg } = $.ui.resolve(e)
    // Two layers, each drawn as a plain image, as sharp as the app's own text.
    // SCENE is the still forest (no animation, so it is drawn once). MOTION holds only what moves
    // (aurora, birds, fireflies, lanterns, shooting stars, the moon's ring) and is laid over it,
    // so each tick redraws a small picture instead of all 30,000 letters.
    return (
      <Box width="100%" height="100%">
        <Svg source={SCENE} alt="ASCII pine forest under an eclipse moon, with lanterns" />
        <Box position="absolute" top={0} left={0} right={0} bottom={0}>
          <Svg source={MOTION} alt="Northern lights, birds, fireflies and shooting stars moving over the forest" />
        </Box>
      </Box>
    )
  })
}
