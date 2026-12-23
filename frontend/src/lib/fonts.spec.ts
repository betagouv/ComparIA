import { describe, expect, it } from 'vitest'
import { createFontCss, fontFamily } from './fonts'

describe('instance fonts', () => {
  it('names the chosen fonts for headings and text', () => {
    expect(createFontCss({ heading_font: 'lora', text_font: 'source_sans_3' })).toBe(
      ":root{--instance-heading-font:Lora, georgia, serif;--instance-text-font:'Source Sans 3', arial, sans-serif;--instance-heading-weight:700;--instance-button-weight:500}"
    )
  })

  it('asks for the heavier faces only where we ship them', () => {
    const css = createFontCss({ heading_font: 'aleo', text_font: 'inter' })
    expect(css).toContain('--instance-heading-weight:800')
    expect(css).toContain('--instance-button-weight:600')

    const marianne = createFontCss({ heading_font: 'marianne', text_font: 'marianne' })
    expect(marianne).toContain('--instance-heading-weight:700')
    expect(marianne).toContain('--instance-button-weight:500')
  })

  it('falls back to Inter for a missing or unknown font', () => {
    expect(fontFamily(undefined)).toBe('Inter, arial, sans-serif')
    expect(fontFamily('</style><script>')).toBe('Inter, arial, sans-serif')
  })
})
