import { FileSystemIconLoader } from '@iconify/utils/lib/loader/node-loaders'
import {
  definePreset,
  presetIcons,
  presetTypography,
  presetWind4,
  transformerDirectives
} from 'unocss'
import { button } from '../components/styles'
import { fromEntries, getKeys } from '../utils/object'
import { getThemeColors } from './colors'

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
          customize(props) {
            props.width = '1.1428571428571428em'
            props.height = '1.1428571428571428em'
            return props
          }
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
    extendTheme: (theme) => {
      // Swap default theme size by 1 unit base => sm, etc.
      const textSizes = {
        xs: {
          fontSize: '0.625rem',
          lineHeight: '1rem'
        },
        sm: 'xs',
        base: 'sm',
        lg: 'base',
        xl: 'lg',
        '2xl': 'xl',
        '3xl': '2xl',
        '4xl': '3xl',
        '5xl': '4xl',
        '6xl': '5xl',
        '7xl': '6xl',
        '8xl': '7xl',
        '9xl': '8xl'
      }

      return {
        ...theme,
        text: fromEntries(
          getKeys(textSizes).map((bp) => [
            bp,
            typeof textSizes[bp] === 'string' ? theme.text![textSizes[bp]] : textSizes[bp]
          ])
        ),
        colors: getThemeColors()
      }
    },
    shortcuts: [...button.shortcuts],
    safelist: [...button.safelist]
  }
})
