import { INSTANCE_FONTS, type InstanceFonts } from '$lib/generated/constants'

// The files come from @fontsource, imported in app.css. A browser downloads a
// face only when a rule on the page uses it.
export const FONTS: Record<InstanceFonts, { label: string; family: string }> = {
  marianne: { label: 'Marianne', family: 'Marianne, arial, sans-serif' },
  inter: { label: 'Inter', family: 'Inter, arial, sans-serif' },
  source_sans_3: { label: 'Source Sans 3', family: "'Source Sans 3', arial, sans-serif" },
  atkinson_hyperlegible: {
    label: 'Atkinson Hyperlegible',
    family: "'Atkinson Hyperlegible', arial, sans-serif"
  },
  lora: { label: 'Lora', family: 'Lora, georgia, serif' },
  aleo: { label: 'Aleo', family: 'Aleo, georgia, serif' }
}

export const DEFAULT_FONT: InstanceFonts = 'inter'

export type FontConfig = {
  heading_font?: string | null
  text_font?: string | null
}

export function isInstanceFont(value: unknown): value is InstanceFonts {
  return INSTANCE_FONTS.some((font) => font === value)
}

export function fontFamily(value: string | null | undefined): string {
  return FONTS[isInstanceFont(value) ? value : DEFAULT_FONT].family
}

// Read by the rules in app.css. Left out, they fall back to Marianne, which
// is what the back office keeps.
export function createFontCss(config: FontConfig | null | undefined): string {
  return `:root{--instance-heading-font:${fontFamily(config?.heading_font)};--instance-text-font:${fontFamily(config?.text_font)}}`
}
