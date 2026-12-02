import { FileSystemIconLoader } from '@iconify/utils/lib/loader/node-loaders'
import {
  definePreset,
  presetIcons,
  presetTypography,
  presetWind4,
  transformerDirectives
} from 'unocss'

export default definePreset(() => {
  return {
    name: 'amphi-ds',
    presets: [
      presetWind4({
        preflights: {
          reset: true
        }
      }),
      presetTypography(),
      presetIcons({
        // https://unocss.dev/presets/icons
        collections: {
          lu: () => import('@iconify-json/lucide/icons.json').then((i) => i.default),
          ai: FileSystemIconLoader('./node_modules/@lobehub/icons-static-svg/icons')
        }
      })
    ],
    transformers: [transformerDirectives()],
    shortcuts: [],
    safelist: []
  }
})
