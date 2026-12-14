import { describe, expect, it } from 'vitest'
import { createFontCss, fontFamily } from './fonts'

describe('instance fonts', () => {
  it('names the chosen fonts for headings and text', () => {
    expect(createFontCss({ heading_font: 'lora', text_font: 'source_sans_3' })).toBe(
      ":root{--instance-heading-font:Lora, georgia, serif;--instance-text-font:'Source Sans 3', arial, sans-serif}"
    )
  })

  it('falls back to Inter for a missing or unknown font', () => {
    expect(fontFamily(undefined)).toBe('Inter, arial, sans-serif')
    expect(fontFamily('</style><script>')).toBe('Inter, arial, sans-serif')
  })
})
