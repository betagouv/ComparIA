import { fireEvent, render } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ModelSelector from './ModelSelector.svelte'

const toast = vi.hoisted(() => vi.fn())
vi.mock('$lib/helpers/useToast.svelte', () => ({ useToast: toast }))

// jsdom has no Web Animations API, which the picker's fade-in needs.
Element.prototype.animate ??= vi.fn(() => ({
  cancel: vi.fn(),
  finished: Promise.resolve()
})) as unknown as Element['animate']

const model = (id: string, name: string) => ({
  id,
  human_id: id,
  name,
  status: 'enabled',
  custom_selectable: true,
  lab: { id: 'lab', name: 'Lab', logo: 'x' },
  badges: {},
  search: name.toLowerCase()
})

describe('ModelSelector', () => {
  it('reopens the model picker when manual selection is clicked again', async () => {
    const view = render(ModelSelector, { models: [], mode: 'custom', modelsSelection: [] })
    expect(
      (view.container.ownerDocument.getElementById('modal-models-selection') as HTMLDialogElement)
        .open
    ).toBeFalsy()

    await fireEvent.click(view.getByRole('menuitem', { name: /Sélection manuelle/ }))
    expect(view.getByLabelText('Rechercher un modèle')).toBeInTheDocument()
  })

  it('falls back to random mode when the modal closes with no model picked', async () => {
    const view = render(ModelSelector, { models: [], mode: 'custom', modelsSelection: [] })

    await fireEvent(
      view.container.ownerDocument.getElementById('modal-models-selection')!,
      new Event('dsfr.conceal')
    )

    expect(view.getByRole('menuitem', { name: /Aléatoire/, hidden: true })).toBeChecked()
    expect(toast).toHaveBeenCalledWith(
      'Aucun modèle choisi : la comparaison se fera entre deux modèles aléatoires.',
      5000
    )
  })

  it('keeps manual mode when the modal closes with a model picked', async () => {
    const view = render(ModelSelector, { models: [], mode: 'custom', modelsSelection: ['a'] })

    await fireEvent(
      view.container.ownerDocument.getElementById('modal-models-selection')!,
      new Event('dsfr.conceal')
    )

    expect(view.getByRole('menuitem', { name: /Sélection manuelle/, hidden: true })).toBeChecked()
    expect(toast).not.toHaveBeenCalled()
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('drops the pending close of the modal when it goes away', async () => {
    vi.useFakeTimers()
    const conceal = vi.fn()
    vi.stubGlobal('dsfr', () => ({ modal: { conceal } }))
    const view = render(ModelSelector, {
      models: [model('gemma', 'Gemma 4 31B'), model('mistral', 'Mistral Small 4')],
      mode: 'custom',
      modelsSelection: ['gemma']
    })

    await fireEvent.click(view.getByRole('menuitem', { name: /Sélection manuelle/ }))
    await fireEvent.click(view.getByLabelText(/Mistral Small 4/, { selector: 'input' }))
    view.unmount()
    vi.runAllTimers()

    expect(conceal).not.toHaveBeenCalled()
  })
})
