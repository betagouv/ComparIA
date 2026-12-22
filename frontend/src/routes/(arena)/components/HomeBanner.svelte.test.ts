import { render } from '@testing-library/svelte'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import HomeBanner from './HomeBanner.svelte'

const auth = {
  config: {
    default_locale: 'en',
    enabled_locales: ['en', 'fr'],
    home_banner: {} as Record<string, string>,
    home_banner_style: 'warning'
  }
}

vi.mock('$lib/authContext.svelte', () => ({ getAuthContext: () => auth }))

describe('HomeBanner', () => {
  beforeEach(() => {
    auth.config.home_banner = {}
    auth.config.home_banner_style = 'warning'
  })

  it('shows the banner written for the current locale, bold included', () => {
    auth.config.home_banner = {
      fr: '**Outil de sensibilisation.** Ne saisissez aucune donnée patient.',
      en: 'Awareness tool.'
    }
    const { getByRole } = render(HomeBanner)

    const note = getByRole('note')
    expect(note.textContent).toContain('Ne saisissez aucune donnée patient.')
    expect(note.querySelector('strong')?.textContent).toBe('Outil de sensibilisation.')
  })

  it('falls back to the banner of the default locale', () => {
    auth.config.home_banner = { en: 'Awareness tool.' }
    const { getByRole } = render(HomeBanner)

    expect(getByRole('note').textContent).toContain('Awareness tool.')
  })

  it('keeps the alert icon for warnings only', () => {
    auth.config.home_banner = { en: 'Awareness tool.' }
    const warning = render(HomeBanner)
    expect(warning.container.querySelector('.fr-icon-error-warning-line')).not.toBeNull()
    warning.unmount()

    auth.config.home_banner_style = 'info'
    const info = render(HomeBanner)
    expect(info.getByRole('note').textContent).toContain('Awareness tool.')
    expect(info.container.querySelector('.fr-icon-error-warning-line')).toBeNull()
  })

  it('shows nothing when the instance wrote no banner', () => {
    const { queryByRole } = render(HomeBanner)

    expect(queryByRole('note')).toBeNull()
  })
})
