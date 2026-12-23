import { INSTANCE_FONTS, type InstanceFonts } from '$lib/generated/constants'

// The files come from @fontsource, imported in app.css. A browser downloads a
// face only when a rule on the page uses it.
// headingWeight and buttonWeight are left out for a font that keeps the DSFR
// weights: asking for one we do not ship makes the browser pick a bolder face.
export const FONTS: Record<
  InstanceFonts,
  { label: string; family: string; headingWeight?: number; buttonWeight?: number }
> = {
  marianne: { label: 'Marianne', family: 'Marianne, arial, sans-serif' },
  inter: { label: 'Inter', family: 'Inter, arial, sans-serif', buttonWeight: 600 },
  source_sans_3: { label: 'Source Sans 3', family: "'Source Sans 3', arial, sans-serif" },
  atkinson_hyperlegible: {
    label: 'Atkinson Hyperlegible',
    family: "'Atkinson Hyperlegible', arial, sans-serif"
  },
  lora: { label: 'Lora', family: 'Lora, georgia, serif' },
  aleo: { label: 'Aleo', family: 'Aleo, georgia, serif', headingWeight: 800 }
}

export const DEFAULT_FONT: InstanceFonts = 'inter'

export type FontConfig = {
  heading_font?: string | null
  text_font?: string | null
}

export function isInstanceFont(value: unknown): value is InstanceFonts {
  return INSTANCE_FONTS.some((font) => font === value)
}

function getFont(value: string | null | undefined) {
  return FONTS[isInstanceFont(value) ? value : DEFAULT_FONT]
}

export function fontFamily(value: string | null | undefined): string {
  return getFont(value).family
}

export function headingWeight(value: string | null | undefined): number {
  return getFont(value).headingWeight ?? 700
}

export function buttonWeight(value: string | null | undefined): number {
  return getFont(value).buttonWeight ?? 500
}

// Read by the rules in app.css. Left out, they fall back to Marianne, which
// is what the back office keeps.
export function createFontCss(config: FontConfig | null | undefined): string {
  return `:root{--instance-heading-font:${fontFamily(config?.heading_font)};--instance-text-font:${fontFamily(config?.text_font)};--instance-heading-weight:${headingWeight(config?.heading_font)};--instance-button-weight:${buttonWeight(config?.text_font)}}`
}
