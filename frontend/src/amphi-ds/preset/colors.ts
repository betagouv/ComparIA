import { fromEntries, getKeys, toEntries } from '../utils/object'

export const COLORS = [
  'primary',
  'grey',
  'red',
  'orange',
  'yellow',
  'green',
  'teal',
  'sky',
  'purple'
] as const
export type PaletteColor = (typeof COLORS)[number]
export type Color = PaletteColor | 'black' | 'white'

type HexColor = `#${string}`
type MixColor = `${string} ${number}%`
type ThemedColor = [HexColor | MixColor, HexColor | MixColor]
type PaletteColorDef = HexColor | ThemedColor
type ThemedPaletteColor = Record<number, PaletteColorDef> & { DEFAULT: number }

export function getColorMap(): Record<Color, [HexColor, HexColor] | ThemedPaletteColor> {
  return {
    black: ['#000', '#fff'],
    white: ['#fff', '#000'],
    // Primary with a color-mix palette values, customizable with one css variable
    primary: {
      DEFAULT: 500,
      50: ['white 95%', 'black 70%'],
      100: ['white 92%', 'black 60%'],
      200: ['white 75%', 'black 40%'],
      300: ['white 54%', 'black 21%'],
      400: ['white 30%', 'black 10%'],
      500: ['white 0%', 'white 0%'],
      600: ['black 10%', 'white 30%'],
      700: ['black 21%', 'white 54%'],
      800: ['black 40%', 'white 75%'],
      900: ['black 60%', 'white 92%'],
      950: ['black 70%', 'white 95%']
    },
    // Non customizable colors palettes
    grey: {
      DEFAULT: 800,
      50: '#FAFAFA',
      100: '#F5F6F8',
      200: '#EDEEF1',
      300: '#E5E7EB',
      400: '#D8DCE7',
      500: '#A0A5B1',
      600: '#858B9B',
      700: '#6C7185',
      800: '#5C606F',
      900: '#4C4F5A',
      950: '#333333'
    },
    red: {
      DEFAULT: 500,
      50: '#FFFCFC',
      100: '#FFF0F2',
      200: '#FFD7D9',
      300: '#F7B1B3',
      400: '#EA8687',
      500: '#FF696C',
      600: '#FF272A',
      700: '#CF2025',
      800: '#A61920',
      900: '#79151B',
      950: '#450D12'
    },
    orange: {
      DEFAULT: 500,
      50: '#FFF5F1',
      100: '#FFE8DC',
      200: '#FFD0B9',
      300: '#FFB794',
      400: '#FCA174',
      500: '#F98A55',
      600: '#E76D32',
      700: '#C45520',
      800: '#9D4219',
      900: '#893A17',
      950: '#753215'
    },
    yellow: {
      DEFAULT: 500,
      50: '#FFFDF3',
      100: '#FFF9E1',
      200: '#FCF3CD',
      300: '#FFE994',
      400: '#FFDB47',
      500: '#FFCC00',
      600: '#F19A1C',
      700: '#E17100',
      800: '#A65300',
      900: '#8F4803',
      950: '#783D06'
    },
    green: {
      DEFAULT: 500,
      50: '#F2FCF6',
      100: '#E0F8EA',
      200: '#B9EFD1',
      300: '#87E3B1',
      400: '#4DD68E',
      500: '#19C870',
      600: '#10A85C',
      700: '#098849',
      800: '#086C3B',
      900: '#07562F',
      950: '#064126'
    },
    teal: {
      DEFAULT: 500,
      50: '#EFF8F9',
      100: '#DDEFF2',
      200: '#C3E0E5',
      300: '#A8CED5',
      400: '#8CBCC5',
      500: '#71AAB3',
      600: '#5B929C',
      700: '#487B85',
      800: '#39636C',
      900: '#2E5159',
      950: '#234047'
    },
    sky: {
      DEFAULT: 500,
      50: '#F3FBFF',
      100: '#E7F7FF',
      200: '#CBEFFF',
      300: '#A4E0FA',
      400: '#73C9EE',
      500: '#3CAFE0',
      600: '#2695C5',
      700: '#207CA5',
      800: '#1B6588',
      900: '#17516D',
      950: '#124057'
    },
    purple: {
      DEFAULT: 500,
      50: '#F3F2FF',
      100: '#E9E6FF',
      200: '#D5CFFF',
      300: '#B9AEFA',
      400: '#9D8AF0',
      500: '#8066E0',
      600: '#6B50C7',
      700: '#5840AB',
      800: '#48358C',
      900: '#38296E',
      950: '#2B2056'
    }
  }
}

export function getThemeColors(): Record<
  Color | 'black' | 'white',
  string | (Record<number, string> & { DEFAULT: string })
> {
  const colors = getColorMap()
  return fromEntries(
    toEntries(colors).map(([color, values]) => {
      if (Array.isArray(values)) {
        return [color, `var(--color-${color})`]
      }
      const { DEFAULT, ...shades } = values
      return [
        color,
        fromEntries([
          ['DEFAULT', `var(--color-${color}-${DEFAULT})`],
          ...getKeys(shades).map((key) => [key, `var(--color-${color}-${key})`] as const)
        ])
      ]
    })
  )
}

export function getThemeColorsVariables(): Record<'light' | 'dark', string> {
  const flatVars: [string, ThemedColor][] = toEntries(getColorMap()).flatMap(([color, values]) => {
    // Simple [string, string] for black for example
    if (Array.isArray(values)) return [[color, values]]
    // Palettes { 500: string | [string, string], ... }
    return toEntries(values).map(([key, value]) => {
      function getColorValuesOrOpposite(value: PaletteColorDef, key: number): ThemedColor {
        if (Array.isArray(value)) return value
        // Get the opposite light color if dark alternative not given.
        const opposite = values[1000 - key]
        return Array.isArray(opposite) ? [value, opposite[0]] : [value, opposite]
      }
      if (key === 'DEFAULT') return [color, getColorValuesOrOpposite(values[value], value)]
      return [`${color}-${key}`, getColorValuesOrOpposite(value, key)]
    })
  })

  function toCss(variables: [string, ThemedColor][], kind: 'light' | 'dark'): string {
    return variables
      .map(([name, hexes]) => {
        let v: string = hexes[kind === 'light' ? 0 : 1]
        // If color is not a hex it is a mix value like 'white 30%'
        if (!v.startsWith('#')) {
          v = `color-mix(in oklch, ${v}, var(--base-color-${name.split('-')[0]}))`
        }
        return `--color-${name}: ${v};`
      })
      .join('\n')
  }

  return {
    light: toCss(flatVars, 'light'),
    dark: toCss(flatVars, 'dark')
  }
}
