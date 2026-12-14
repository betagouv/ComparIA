import { FileSystemIconLoader } from '@iconify/utils/lib/loader/node-loaders'
import presetWebFonts from '@unocss/preset-web-fonts'
import { createLocalFontProcessor } from '@unocss/preset-web-fonts/local'
import type { Theme } from '@unocss/preset-wind4'
import {
  definePreset,
  presetIcons,
  presetTypography,
  presetWind4,
  transformerDirectives,
  transformerVariantGroup
} from 'unocss'
import { button, checkbox, link, radio, text } from '../components/styles'
import { getThemeColors, getThemeColorsVariables } from './colors'
import { getThemeText } from './text'

const appRoot = process.cwd()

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
      }),
      presetWebFonts({
        // FIXME change provider? Do all by hand?
        provider: 'google',
        fonts: {
          sans: 'Inter:100..900',
          serif: 'Aleo:100..900'
        },
        // This will download the fonts and serve them locally
        processors: createLocalFontProcessor({
          // Directory to cache the fonts
          cacheDir: appRoot + '/node_modules/.cache/unocss/fonts',
          // Directory to save the fonts assets
          fontAssetsDir: appRoot + '/static/assets/fonts',
          // Base URL to serve the fonts from the client
          fontServeBaseUrl: '/assets/fonts'
        })
      })
    ],
    transformers: [transformerDirectives(), transformerVariantGroup()],
    preflights: [
      {
        getCSS: ({ theme }) => {
          const { light, dark } = getThemeColorsVariables()

          return `
          :root, .light {
            --base-color-primary: #4F4FFF;
            ${light}
            --color-icon: inherit;
          }
          .dark { ${dark} }
          @media (prefers-color-scheme:dark) {
            .system { ${dark} }
          }

          html {
            font-size: ${theme.text!.base?.fontSize};
            line-height: ${theme.text!.base?.lineHeight};
            background-color: var(--color-white);
            color: var(--color-black);
          }
      `
        }
      }
    ],
    extendTheme: (theme: Theme) => {
      return {
        ...theme,
        aria: {
          ...theme.aria,
          invalid: 'invalid="true"',
          current: 'current="true"'
        },
        data: {
          disabled: 'disabled="true"',
          invalid: 'invalid="true"'
        },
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
          // FIXME define opacity with var for light/dark
          none: '0 0 rgb(0 0 0 / 0)',
          DEFAULT: '0 4px 10px 0 rgb(from var(--color-black) r g b / 0.20)', // md
          xs: '0 1px 3px 0 rgb(from var(--color-black) r g b / 0.10)',
          md: '0 4px 10px 0 rgb(from var(--color-black) r g b / 0.20)',
          lg: '0 4px 25px 0 rgb(from var(--color-black) r g b / 0.10)',
          'primary-xs': '0 2px 1px 0 rgb(from var(--color-primary-400) r g b / 0.12)',
          'primary-md': '0 4px 10px 0 rgb(from var(--color-primary-400) r g b / 0.30)'
        }
      }
    },
    rules: [
      [
        /^icon-([a-z0-9-]+)$/,
        ([, color]) => ({
          '--color-icon': `var(--color-${color})`
        })
      ]
    ],
    shortcuts: [
      ['icon-color', 'text-[--color-icon]'],
      // FIXME rework
      [
        'focusable',
        'focus:(outline-2 outline-offset-2 outline-primary) focus:not-focus-visible:(outline-none) focus-visible:(outline-solid)]'
      ],
      [
        'focusable-has',
        'has-focus:(outline-2 outline-offset-2 outline-primary) has-not-[:focus-visible]:has-focus:(outline-none) has-focus-visible:(outline-solid)]'
      ],
      [
        'focusable-peer',
        'peer-focus:(outline-2 outline-offset-2 outline-primary) peer-focus:peer-not-focus-visible:(outline-none) peer-focus-visible:(outline-solid)]'
      ],
      ...link.shortcuts,
      ...button.shortcuts,
      ...checkbox.shortcuts,
      ...radio.shortcuts,
      ...text.shortcuts
    ],
    safelist: [...button.safelist],
    variants: [
      (matcher) => {
        const prefix = 'has-not-['
        if (!matcher.startsWith(prefix)) return

        const end = matcher.indexOf(']:', prefix.length)
        if (end < 0) return

        const innerSelector = matcher.slice(prefix.length, end)

        return {
          matcher: matcher.slice(end + 2),
          selector: (s) => `${s}:not(:has(${innerSelector}))`
        }
      }
    ]
  }
})
