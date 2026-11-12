import { pickCurrentMode, type SelectionMode } from '$lib/selectionModes.svelte'
import { globalContext } from '$lib/testing/mockContexts'
import { fireEvent, render } from '@testing-library/svelte'
import { flushSync } from 'svelte'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ViewPrompt from './ViewPrompt.svelte'

const toast = vi.hoisted(() => vi.fn())
const fakes = vi.hoisted(() => ({ ctx: undefined as unknown }))
vi.mock('$lib/selectionModes.svelte', async (importOriginal) => ({
  ...(await importOriginal<typeof import('$lib/selectionModes.svelte')>()),
  getSelectionModesContext: () => fakes.ctx
}))
vi.mock('$lib/helpers/useToast.svelte', () => ({ useToast: toast }))
vi.mock('$lib/global.svelte', async (importOriginal) => globalContext(importOriginal))
vi.mock('$lib/authContext.svelte', () => ({
  getAuthContext: () => ({
    config: {
      default_locale: 'fr',
      enabled_locales: ['fr'],
      home_title: {},
      home_prompt_placeholder: {}
    }
  })
}))

const model = (id: string, human_id: string, name: string, lab: string) => ({
  id,
  human_id,
  name,
  status: 'enabled',
  custom_selectable: true,
  lab: { id: lab, name: lab, logo: 'x' },
  badges: {},
  search: [human_id, name, lab].join(' ').toLowerCase()
})

vi.mock('$lib/models', () => ({
  getModelsContext: () => ({
    models: [
      model('gemma', 'gemma-4-31b', 'Gemma 4 31B', 'Google'),
      model('mistral', 'mistral-small-4', 'Mistral Small 4', 'Mistral AI'),
      model('qwen', 'qwen-3-8', 'Qwen 3.8 27B', 'Alibaba')
    ]
  })
}))

// Element.animate is missing from jsdom and the model picker fades in with it.
Element.prototype.animate ??= vi.fn(() => ({
  cancel: vi.fn(),
  finished: Promise.resolve()
})) as unknown as Element['animate']

/**
 * A real click lets Svelte re-render between the click and the `change` event
 * it triggers, so a radio the click handler removes never fires `change`. A
 * script-driven click is synchronous and hides that, so flush the DOM at the
 * point a browser would.
 */
async function realClick(el: HTMLElement) {
  const flushLikeABrowser = () => flushSync()
  document.addEventListener('click', flushLikeABrowser, { once: true })
  el.click()
  await Promise.resolve()
}

const mode = (key: string, label: string, extra: Partial<SelectionMode> = {}): SelectionMode => ({
  key,
  label,
  short_label: label,
  description: null,
  icon: 'i-ri-dice-line',
  is_default: false,
  visitor_picks: 0,
  tools_policy: 'visitor',
  tool_keys: [],
  llm_ids: null,
  ...extra
})

const modes = [
  mode('random', 'Aléatoire', { is_default: true }),
  mode('small-models', 'Modèles frugaux'),
  mode('big-vs-small', 'Petit contre grand'),
  mode('custom', 'Sélection manuelle', { visitor_picks: 2, llm_ids: ['gemma', 'mistral', 'qwen'] })
]

/** Same rules as initSelectionModesContext, without the fetch. */
function fakeModesContext(stored: string) {
  const state = $state({ stored })
  return {
    modes,
    get current() {
      return pickCurrentMode(modes, state.stored)
    },
    get currentKey() {
      return pickCurrentMode(modes, state.stored).key
    },
    select: (key: string) => (state.stored = key)
  }
}

const props = { loading: false, suggestions: [] }

describe('manual model selection', () => {
  beforeEach(() => {
    localStorage.clear()
    toast.mockClear()
    vi.stubGlobal('dsfr', () => ({ modal: { conceal: vi.fn() } }))
    fakes.ctx = fakeModesContext('random')
  })

  it.each(['random', 'small-models', 'big-vs-small'])(
    'uses the chosen models when manual selection is picked from %s',
    async (start) => {
      fakes.ctx = fakeModesContext(start)
      const onPrompt = vi.fn()
      const view = render(ViewPrompt, { ...props, onPrompt })

      await realClick(view.getByRole('menuitem', { name: /Sélection manuelle/, hidden: true }))
      await fireEvent.click(view.getByLabelText(/Gemma 4 31B/, { selector: 'input' }))
      await fireEvent.click(view.getByLabelText(/Mistral Small 4/, { selector: 'input' }))

      await fireEvent.input(view.getByRole('textbox'), { target: { value: 'Bonjour' } })
      await fireEvent.click(view.getByRole('button', { name: 'Envoyer' }))

      expect(onPrompt).toHaveBeenCalledOnce()
      expect(onPrompt).toHaveBeenCalledWith(
        expect.objectContaining({ mode: 'custom', custom_models_selection: ['gemma', 'mistral'] })
      )
    }
  )

  it('keeps manual mode when one model is chosen and validated', async () => {
    const onPrompt = vi.fn()
    const view = render(ViewPrompt, { ...props, onPrompt })

    await realClick(view.getByRole('menuitem', { name: /Sélection manuelle/, hidden: true }))
    await fireEvent.click(view.getByLabelText(/Qwen 3.8 27B/, { selector: 'input' }))

    await fireEvent.input(view.getByRole('textbox'), { target: { value: 'Bonjour' } })
    await fireEvent.click(view.getByRole('button', { name: 'Envoyer' }))

    expect(onPrompt).toHaveBeenCalledWith(
      expect.objectContaining({ mode: 'custom', custom_models_selection: ['qwen'] })
    )
  })
})
