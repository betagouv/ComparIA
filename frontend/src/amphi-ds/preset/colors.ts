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
export type Color = (typeof COLORS)[number]

export function colorMixPalette(variant: string) {
  return {
    DEFAULT: `var(--color-${variant})`,
    50: `color-mix(in oklch, white 95%, var(--color-${variant}))`,
    100: `color-mix(in oklch, white 92%, var(--color-${variant}))`,
    200: `color-mix(in oklch, white 75%, var(--color-${variant}))`,
    300: `color-mix(in oklch, white 54%, var(--color-${variant}))`,
    400: `color-mix(in oklch, white 30%, var(--color-${variant}))`,
    500: `var(--color-${variant})`,
    600: `color-mix(in oklch, black 10%, var(--color-${variant}))`,
    700: `color-mix(in oklch, black 21%, var(--color-${variant}))`,
    800: `color-mix(in oklch, black 40%, var(--color-${variant}))`,
    900: `color-mix(in oklch, black 60%, var(--color-${variant}))`,
    950: `color-mix(in oklch, black 70%, var(--color-${variant}))`
  }
}

export function getThemeColors(): Record<
  Color | 'black' | 'white',
  | string
  | (Record<number, string> & {
      DEFAULT?: string
    })
> {
  return {
    black: '#000',
    white: '#fff',
    // Primary as a color-mix palette, customizable with one css variable
    primary: colorMixPalette('primary'),
    // Non customizable colors palettes
    grey: {
      DEFAULT: '#5C606F', // 800 (secondary texts)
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
      DEFAULT: '#FF696C', // 500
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
      DEFAULT: '#F98A55', // 500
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
      DEFAULT: '#FFCC00', // 500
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
      DEFAULT: '#19C870', // 500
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
      DEFAULT: '#71AAB3', // 500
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
      DEFAULT: '#3CAFE0', // 500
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
      DEFAULT: '#8066E0', // 500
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
