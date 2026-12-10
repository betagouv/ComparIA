import { m } from '$lib/i18n/messages'
import { globalContext } from '$lib/testing/mockContexts'
import { fireEvent, render, screen, within } from '@testing-library/svelte'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ToolPicker from './ToolPicker.svelte'

const mocks = vi.hoisted(() => ({
  tools: [
    {
      key: 'web_search',
      label: 'Recherche web',
      description: 'Chercher sur le web',
      enabled: true
    },
    {
      key: 'datagouv',
      label: 'Données publiques',
      description: 'Jeux de données publics',
      enabled: true
    }
  ]
}))

vi.mock('$env/dynamic/public', () => ({ env: {} }))
vi.mock('$lib/global.svelte', async (importOriginal) => globalContext(importOriginal, mocks))

// jsdom has no Web Animations API, which the dropdown's fade-in needs.
Element.prototype.animate ??= vi.fn(() => ({
  cancel: vi.fn(),
  finished: Promise.resolve()
})) as unknown as Element['animate']

describe('ToolPicker', () => {
  const offered = mocks.tools
  beforeEach(() => {
    mocks.tools = offered
  })

  it('starts with nothing selected', () => {
    const { container } = render(ToolPicker, { props: { selected: [] } })

    expect(container.querySelector('button')?.textContent).toContain('Outils 0')
    const toolTags = container.querySelectorAll<HTMLButtonElement>(
      '#dropdown-tools input[type="checkbox"]'
    )
    expect(toolTags.length).toBe(mocks.tools.length)
    for (const tag of toolTags) expect(tag).not.toBeChecked()
  })

  it('renders tools as toggle and toggles their selection', async () => {
    const { container } = render(ToolPicker, { props: { selected: [] } })
    const webSearch = container.querySelector<HTMLInputElement>('#tool-web_search-dropdown')

    expect(webSearch).not.toBeChecked()

    await fireEvent.click(webSearch!)
    expect(webSearch).toBeChecked()

    await fireEvent.click(webSearch!)
    expect(webSearch).not.toBeChecked()
  })

  it('shows each description next to its tool', () => {
    render(ToolPicker, { props: { selected: [] } })

    expect(screen.getAllByText('Chercher sur le web')).toHaveLength(2)
  })

  it('clears the selection in one click', async () => {
    const { container } = render(ToolPicker, {
      props: { selected: ['web_search', 'datagouv'] }
    })
    const dialog = within(container.ownerDocument.getElementById('fr-modal-tools')!)
    expect(dialog.getAllByRole('checkbox', { checked: true, hidden: true })).toHaveLength(2)
    await fireEvent.click(screen.getByText('Tout désélectionner'))
    expect(dialog.getAllByRole('checkbox', { checked: false, hidden: true })).toHaveLength(2)
  })

  it('shows the number of selected tools on the trigger', () => {
    const { container } = render(ToolPicker, { props: { selected: ['web_search'] } })

    expect(container.querySelector('button')?.textContent).toContain('Outils 1')
  })

  it('does not count a selected tool that is not on offer', () => {
    const { container } = render(ToolPicker, {
      props: { selected: ['datagouv', 'not_offered'] }
    })

    expect(container.querySelector('button')?.textContent).toContain('Outils 1')
  })

  it('counts the toggles of the modal as they change', async () => {
    const { container } = render(ToolPicker, { props: { selected: [] } })
    const dialog = within(container.ownerDocument.getElementById('fr-modal-tools')!)

    expect(dialog.getByText('Aucun outil')).toBeInTheDocument()
    await fireEvent.click(container.ownerDocument.getElementById('tool-datagouv-modal')!)
    expect(dialog.getByText('1 outils')).toBeInTheDocument()
  })

  it('keeps the same compact label with multiple selected tools', () => {
    const { container } = render(ToolPicker, {
      props: { selected: ['web_search', 'datagouv'] }
    })

    expect(container.querySelector('button')?.textContent).toContain('Outils 2')
  })

  it('states that both models are offered the tools and stay free to use them', () => {
    render(ToolPicker, { props: { selected: [] } })

    expect(screen.getByText(/libres de les utiliser ou non/)).toBeTruthy()
  })

  it('renders nothing when the instance has no enabled tool configured', () => {
    mocks.tools = [
      {
        key: 'web_search',
        label: 'Recherche web',
        description: 'Chercher sur le web',
        enabled: false
      }
    ]
    const { container } = render(ToolPicker, { props: { selected: [] } })

    expect(container.textContent?.trim()).toBe('')
  })

  it('renders nothing when the instance has no tool configured', () => {
    mocks.tools = []
    const { container } = render(ToolPicker, { props: { selected: [] } })

    expect(container.textContent?.trim()).toBe('')
  })

  it('applies the toggled tools when the visitor adds them', async () => {
    const { container } = render(ToolPicker, { props: { selected: [] } })

    await fireEvent.click(container.querySelector('#tool-web_search-dropdown')!)
    await fireEvent.click(
      screen.getAllByRole('button', { name: m['arenaHome.tools.add'](), hidden: true })[0]
    )

    expect(container.querySelector('button')?.textContent).toContain('Outils 1')
  })

  it('shows the tools a mode forces as always on, with nothing to change', () => {
    const { container } = render(ToolPicker, {
      props: { keys: ['web_search'], selected: ['web_search'], locked: true }
    })

    expect(screen.getByText('Recherche web')).toBeInTheDocument()
    expect(screen.getByText(/Toujours actif dans ce mode/)).toBeInTheDocument()
    expect(container.querySelector('button')).toBeNull()
    expect(container.querySelector('input')).toBeNull()
  })

  it('offers only the tools the mode allows', () => {
    const { container } = render(ToolPicker, { props: { keys: ['datagouv'], selected: [] } })

    expect(container.querySelector('#tool-web_search-dropdown')).toBeNull()
    expect(container.querySelector('#tool-datagouv-dropdown')).not.toBeNull()
  })

  it('renders nothing when the mode allows no tool', () => {
    const { container } = render(ToolPicker, { props: { keys: [], selected: [] } })

    expect(container.textContent?.trim()).toBe('')

    expect(container.textContent?.trim()).toBe('')
  })
})
