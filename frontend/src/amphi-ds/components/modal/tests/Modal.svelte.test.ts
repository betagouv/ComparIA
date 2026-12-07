import { fireEvent, render } from '@testing-library/svelte'
import { describe, expect, it, vi } from 'vitest'
import Modal from './ModalTest.svelte'

function modalIsOpen(modal: HTMLDialogElement, open: boolean = true) {
  expect(modal.getAttribute('open')).toBe(open ? '' : null)
  expect(modal.open).toBe(open)
}

function getElements(getByTestId: (id: string) => HTMLElement) {
  return {
    modal: getByTestId('modal') as HTMLDialogElement,
    openBtn: getByTestId('modal-btn-open') as HTMLButtonElement,
    closeBtn: getByTestId('modal-btn-close') as HTMLButtonElement,
    cancelBtn: getByTestId('modal-btn-cancel') as HTMLButtonElement,
    okBtn: getByTestId('modal-btn-ok') as HTMLButtonElement
  }
}

describe('Modal', () => {
  it('opens and closes with prop', async () => {
    const { getByTestId, rerender } = render(Modal, { open: true })

    const modal = getByTestId('modal') as HTMLDialogElement
    modalIsOpen(modal)
    rerender({ open: false })
    modalIsOpen(modal, false)
  })

  it('renders content and is accessible', async () => {
    const { getByTestId, getAllByRole, getByRole } = render(Modal, { open: true })

    const modal = getByTestId('modal') as HTMLDialogElement
    expect(modal.id).toBe('modal')
    expect(modal).toHaveAttribute('aria-labelledby', 'modal-title')
    expect(modal).toHaveTextContent('Content')

    for (const btn of getAllByRole('button')) {
      expect(btn).toHaveAttribute('aria-controls', 'modal')
    }

    const title = getByRole('heading')
    expect(title).toHaveTextContent('Title')
    expect(title).toHaveAttribute('id', 'modal-title')
  })

  it('opens with a given trigger and closes with default close btn', async () => {
    const { getByTestId } = render(Modal)

    const { modal, openBtn, closeBtn } = getElements(getByTestId)
    modalIsOpen(modal, false)
    await fireEvent.click(openBtn)
    modalIsOpen(modal)
    await fireEvent.click(closeBtn)
    modalIsOpen(modal, false)
  })

  it('opens and closes with exported functions', async () => {
    const { getByTestId, component } = render(Modal)

    const { modal } = getElements(getByTestId)
    modalIsOpen(modal, false)
    component.show()
    modalIsOpen(modal)
    component.close()
    modalIsOpen(modal, false)
  })

  it('closes on backdrop click', async () => {
    const { getByTestId } = render(Modal, { open: true })

    const modal = getByTestId('modal') as HTMLDialogElement
    modalIsOpen(modal)
    await fireEvent.click(modal)
    modalIsOpen(modal, false)
  })

  it('does not closes on prevented cancel event', async () => {
    const onBeforeClose = vi.fn(() => false)

    const { getByTestId } = render(Modal, { open: true, onBeforeClose })

    const { modal, closeBtn } = getElements(getByTestId)
    modalIsOpen(modal)
    await fireEvent.click(closeBtn)
    expect(onBeforeClose).toHaveBeenCalledWith(undefined)
    modalIsOpen(modal, false)
  })

  it('returns a value with onClose prop', async () => {
    const onClose = vi.fn()

    const { getByTestId, rerender } = render(Modal, { open: true, onClose })

    const { modal, closeBtn, cancelBtn, okBtn } = getElements(getByTestId)
    modalIsOpen(modal)

    for (const triggerElem of [modal, closeBtn, cancelBtn]) {
      await fireEvent.click(triggerElem)
      expect(onClose).toHaveBeenCalledWith(undefined)
      modalIsOpen(modal, false)
      rerender({ open: true })
    }

    await fireEvent.click(okBtn)
    expect(onClose).toHaveBeenCalledWith('accepted')
    modalIsOpen(modal, false)
  })

  it('can be awaited for a response', async () => {
    const { getByTestId, component } = render(Modal)

    const { modal, okBtn } = getElements(getByTestId)
    modalIsOpen(modal, false)

    const ask = vi.fn()
    component.ask().then(ask)
    modalIsOpen(modal)
    expect(ask).not.toHaveBeenCalled()

    await fireEvent.click(okBtn)
    expect(ask).toHaveBeenCalledWith('accepted')
    modalIsOpen(modal, false)
  })

  it('throws when used with "register" and context is not available', async () => {
    expect(() => render(Modal, { register: true })).toThrow('missing_context')
  })

  it('throws with useModal and modal is not registered', async () => {
    const { getByTestId, component } = render(Modal, { provide: true, register: false })

    const modal = getByTestId('modal') as HTMLDialogElement
    modalIsOpen(modal, false)
    expect(component.use!.show).toThrow('modal_not_registered')
  })

  it('can be controlled with useModal', async () => {
    const { getByTestId, component } = render(Modal, { provide: true, register: true })

    const { modal, okBtn } = getElements(getByTestId)
    const use = component.use!
    modalIsOpen(modal, false)

    use.show()
    modalIsOpen(modal)
    use.close()
    modalIsOpen(modal, false)

    const ask = vi.fn()
    use.ask().then(ask)
    modalIsOpen(modal)
    expect(ask).not.toHaveBeenCalled()

    await fireEvent.click(okBtn)
    expect(ask).toHaveBeenCalledWith('accepted')
    modalIsOpen(modal, false)
  })
})
