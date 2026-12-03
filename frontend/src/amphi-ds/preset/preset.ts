import { FileSystemIconLoader } from '@iconify/utils/lib/loader/node-loaders'
import type { Theme } from '@unocss/preset-wind4'
import {
  definePreset,
  presetIcons,
  presetTypography,
  presetWind4,
  transformerDirectives
} from 'unocss'
import { button } from '../components/styles'
import { getThemeColors } from './colors'
import { getThemeText } from './text'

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
        },
        customizations: {
          // customize(props) {
          //   props.width = '1.1428571428571428em'
          //   props.height = '1.1428571428571428em'
          //   return props
          // }
        }
      })
    ],
    transformers: [transformerDirectives()],
    preflights: [
      {
        getCSS: ({ theme }) => `
          :root {
            --color-primary: #4F4FFF;
          }

          body {
            font-size: ${theme.text!.base?.fontSize};
            line-height: ${theme.text!.base?.lineHeight};
          }
      `
      }
    ],
    extendTheme: (theme: Theme) => {
      return {
        ...theme,
        text: getThemeText(),
        colors: getThemeColors(),
        breakpoint: {
          sm: '36em',
          md: '48em',
          lg: '62em',
          xl: '78em',
          '2xl': '88em'
        },
        radius: {
          ...theme.radius,
          '3xl': '1.25rem',
          '4xl': '1.5rem'
        },
        shadow: {
          none: '0 0 rgb(0 0 0 / 0)',
          DEFAULT: '0 4px 10px 0 rgba(51, 51, 51, 0.20)', // md
          xs: '0 1px 3px 0 rgba(51, 51, 51, 0.10)',
          md: '0 4px 10px 0 rgba(51, 51, 51, 0.20)',
          lg: '0 4px 25px 0 rgba(51, 51, 51, 0.10)',
          'primary-xs': '0 2px 1px 0 rgba(122, 140, 255, 0.12)',
          'primary-md': '0 4px 10px 0 rgba(122, 140, 255, 0.30)'
        }
      }
    },
    shortcuts: [...button.shortcuts],
    safelist: [...button.safelist]
  }
})
