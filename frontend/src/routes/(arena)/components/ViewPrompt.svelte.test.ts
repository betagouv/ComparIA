import { globalContext } from '$lib/testing/mockContexts'
import { fireEvent, render } from '@testing-library/svelte'
import { tick } from 'svelte'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ViewPrompt from './ViewPrompt.svelte'

const nav = vi.hoisted(() => ({
  goto: vi.fn(),
  page: { url: new URL('http://localhost/fr/') }
}))

vi.mock('$app/navigation', () => ({ goto: nav.goto }))
// Served under the /fr Instance path, as on amphitheatre.ai
vi.mock('$app/paths', () => ({ resolve: (path: string) => `/fr${path}` }))
vi.mock('$app/state', () => ({ page: nav.page }))

vi.mock('$lib/models', () => ({
  getModelsContext: () => ({ models: [] })
}))

vi.mock('$lib/chatService.svelte', () => ({
  getModeInfos: () => [
    {
      value: 'random',
      icon: 'i-ri-dice-line',
      title: 'Aléatoire',
      label: 'Aléatoire',
      alt_label: 'Aléatoire',
      description: 'Deux modèles choisis au hasard'
    }
  ]
}))
vi.mock('$lib/global.svelte', async (importOriginal) => globalContext(importOriginal))

const auth = {
  config: {
    default_locale: 'en',
    enabled_locales: ['en', 'fr'],
    home_title: {} as Record<string, string>,
    home_prompt_placeholder: {} as Record<string, string>
  }
}

vi.mock('$lib/authContext.svelte', () => ({ getAuthContext: () => auth }))

const props = {
  loading: false,
  onPrompt: vi.fn(),
  suggestions: []
}

describe('ViewPrompt', () => {
  beforeEach(() => {
    nav.goto.mockReset()
    nav.page.url = new URL('http://localhost/fr/')
    auth.config.home_title = {}
    auth.config.home_prompt_placeholder = {}
    const values = new Map<string, string>()
    vi.stubGlobal('localStorage', {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
      removeItem: (key: string) => values.delete(key),
      clear: () => values.clear()
    })
  })

  it('shows the submitted prompt and loading status while the first turn is pending', async () => {
    const onPrompt = vi.fn(() => new Promise<void>(() => {}))
    const view = render(ViewPrompt, { ...props, onPrompt })
    const prompt = view.getByRole('textbox')

    await fireEvent.input(prompt, { target: { value: 'Pourquoi le ciel est-il bleu ?' } })
    await fireEvent.click(view.getByRole('button', { name: 'Envoyer' }))
    await fireEvent.click(view.getByRole('button', { name: 'Envoyer' }))

    expect(onPrompt).toHaveBeenCalledOnce()
    expect(onPrompt).toHaveBeenCalledWith(
      expect.objectContaining({ prompt_value: 'Pourquoi le ciel est-il bleu ?' })
    )

    await view.rerender({ ...props, onPrompt, loading: true })

    expect(view.getByText('Pourquoi le ciel est-il bleu ?')).toBeInTheDocument()
    expect(view.getByRole('status')).toHaveTextContent('Chargement des réponses')
    expect(view.queryByRole('button', { name: 'Envoyer' })).toBeNull()
  })

  it('sends random mode when manual mode has no model picked', async () => {
    localStorage.setItem('mode', 'custom')
    localStorage.setItem('customModelsSelection', '[]')
    const onPrompt = vi.fn()
    const view = render(ViewPrompt, { ...props, onPrompt })

    await fireEvent.input(view.getByRole('textbox'), { target: { value: 'Bonjour' } })
    await fireEvent.click(view.getByRole('button', { name: 'Envoyer' }))

    expect(onPrompt).toHaveBeenCalledWith(
      expect.objectContaining({ mode: 'random', custom_models_selection: [] })
    )
  })

  it('restores the populated form when loading stops before initialization', async () => {
    const view = render(ViewPrompt, props)

    await fireEvent.input(view.getByRole('textbox'), {
      target: { value: 'Une question à réessayer' }
    })
    await view.rerender({ ...props, loading: true })
    await view.rerender({ ...props, loading: false, promptError: 'Réessayez' })

    expect(view.getByRole('textbox')).toHaveValue('Une question à réessayer')
    expect(view.getByText('Réessayez')).toBeInTheDocument()
  })

  it('shows the home texts the instance set for the current locale', () => {
    auth.config.home_title = {
      fr: 'Posez votre question, deux IA vous répondent',
      en: 'Ask your question'
    }
    auth.config.home_prompt_placeholder = {
      fr: 'Posez votre question santé ici, sans donnée patient'
    }
    const { getByRole, container } = render(ViewPrompt, props)

    expect(getByRole('heading', { level: 2 }).textContent).toContain(
      'Posez votre question, deux IA vous répondent'
    )
    expect(container.querySelector('#initial-prompt')?.getAttribute('placeholder')).toBe(
      'Posez votre question santé ici, sans donnée patient'
    )
  })

  it('keeps the built-in title when the instance set none for the current locale', () => {
    auth.config.home_title = { en: 'Ask your question' }
    const { getByRole } = render(ViewPrompt, props)

    expect(getByRole('heading', { level: 2 }).textContent).not.toContain('Ask your question')
    expect(getByRole('heading', { level: 2 }).textContent).toContain(
      "Comment puis-je vous aider aujourd'hui ?"
    )
  })

  it('sends the question from ?prompt= at once, after dropping it from the URL', async () => {
    nav.page.url = new URL(
      'http://localhost/fr/?c=pix&prompt=%20Pourquoi%20le%20ciel%20est-il%20bleu%20%3F%20'
    )
    const order: string[] = []
    nav.goto.mockImplementation(async () => void order.push('goto'))
    const onPrompt = vi.fn(async () => void order.push('send'))
    render(ViewPrompt, { ...props, onPrompt })
    await vi.waitFor(() => expect(onPrompt).toHaveBeenCalledOnce())

    expect(onPrompt).toHaveBeenCalledWith(
      expect.objectContaining({ prompt_value: 'Pourquoi le ciel est-il bleu ?' })
    )
    expect(nav.goto).toHaveBeenCalledExactlyOnceWith('/fr/?c=pix', {
      replaceState: true,
      keepFocus: true
    })
    expect(order).toEqual(['goto', 'send'])
  })

  it('keeps the question in the box when it was not sent', async () => {
    nav.page.url = new URL('http://localhost/fr/?prompt=Bonjour')
    // The visitor closes the terms without accepting: nothing is sent
    const onPrompt = vi.fn(async () => {})
    const view = render(ViewPrompt, { ...props, onPrompt })
    await vi.waitFor(() => expect(onPrompt).toHaveBeenCalledOnce())
    await view.rerender({ ...props, onPrompt, loading: false })

    expect(view.getByRole('textbox')).toHaveValue('Bonjour')
  })

  it('drops ?prompt= and ?vs= from the URL in a single step', async () => {
    nav.page.url = new URL('http://localhost/fr/?vs=unknown-model&prompt=Bonjour')
    const onPrompt = vi.fn()
    render(ViewPrompt, { ...props, onPrompt })
    await vi.waitFor(() => expect(onPrompt).toHaveBeenCalledOnce())

    expect(nav.goto).toHaveBeenCalledExactlyOnceWith('/fr/', {
      replaceState: true,
      keepFocus: true
    })
  })

  it('leaves the question empty and sends nothing when ?prompt= is blank', async () => {
    nav.page.url = new URL('http://localhost/fr/?prompt=%20%20')
    const onPrompt = vi.fn()
    const view = render(ViewPrompt, { ...props, onPrompt })
    await tick()

    expect(view.getByRole('textbox')).toHaveValue('')
    expect(onPrompt).not.toHaveBeenCalled()
    expect(nav.goto).toHaveBeenCalledExactlyOnceWith('/fr/', {
      replaceState: true,
      keepFocus: true
    })
  })

  it('leaves the URL alone when it carries neither ?prompt= nor ?vs=', () => {
    nav.page.url = new URL('http://localhost/fr/?c=pix')
    render(ViewPrompt, props)

    expect(nav.goto).not.toHaveBeenCalled()
  })

  it('keeps the built-in home texts when the instance set none', () => {
    const { getByRole, container } = render(ViewPrompt, props)

    expect(getByRole('heading', { level: 2 }).textContent).toContain('Comment puis-je vous aider')
    expect(container.querySelector('#initial-prompt')?.getAttribute('placeholder')).toBe(
      'Écrivez votre première requête ici'
    )
  })
})
