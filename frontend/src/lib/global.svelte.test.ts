import type { ToolPublic } from '$lib/generated/backend'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { _createToolsContext, getLocalesContext } from './global.svelte'

const webSearch: ToolPublic = { key: 'web_search', label: 'Recherche web', enabled: true }
const datagouv: ToolPublic = { key: 'datagouv', label: 'Données publiques', enabled: false }

describe('tools context', () => {
  it('picks the tools behind stored keys, in their order', () => {
    const tools = _createToolsContext(() => [webSearch, datagouv])

    expect(tools.pick(['datagouv', 'web_search']).map((tool) => tool.key)).toEqual([
      'datagouv',
      'web_search'
    ])
  })

  it('leaves out keys it does not know rather than failing', () => {
    // The arena loads the tools list with an empty fallback when /tools fails.
    expect(_createToolsContext(() => []).pick(['web_search'])).toEqual([])
    expect(_createToolsContext(() => [webSearch]).pick(['gone', 'web_search'])).toHaveLength(1)
  })
})

const config = { default_locale: 'en', enabled_locales: ['en', 'fr', 'nb-NO'] }

vi.mock('$lib/authContext.svelte', () => ({ getAuthContext: () => ({ config }) }))

describe('getLocalesContext().pickTranslation', () => {
  beforeEach(() => {
    config.default_locale = 'en'
    config.enabled_locales = ['en', 'fr', 'nb-NO']
  })

  it('takes the text written for the current locale', () => {
    const locales = getLocalesContext()

    expect(locales.pickTranslation({ en: 'Hello', fr: 'Bonjour' })).toBe('Bonjour')
  })

  it('falls back to the default locale, then to any enabled one', () => {
    const locales = getLocalesContext()

    expect(locales.pickTranslation({ en: 'Hello', 'nb-NO': 'Hei' })).toBe('Hello')
    expect(locales.pickTranslation({ 'nb-NO': 'Hei' })).toBe('Hei')
  })

  it('skips locales the instance does not offer', () => {
    config.enabled_locales = ['en', 'fr']
    const locales = getLocalesContext()

    expect(locales.pickTranslation({ da: 'Hej' })).toBeUndefined()
    expect(locales.pickTranslation({})).toBeUndefined()
  })
})
