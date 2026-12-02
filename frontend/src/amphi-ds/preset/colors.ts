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
