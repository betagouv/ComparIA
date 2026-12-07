import { createContext } from 'svelte'
import type Modal from './Modal.svelte'

type ModalData = {
  show: Modal['show']
  close: Modal['close']
  ask: Modal['ask']
}
export type ModalsContext = Record<string, ModalData | undefined>

const [getModalsContext, setModalsContext] = createContext<ModalsContext>()

export function provideModalsContext() {
  const state = $state<ModalsContext>({})
  setModalsContext(state)
  return state
}

export { getModalsContext }

export function useModal(id_: () => string): ModalData {
  const modals = getModalsContext()
  const id = $derived(id_())

  function tryCall<T extends keyof ModalData>(method: T): ReturnType<ModalData[T]> {
    try {
      return modals[id]![method]() as ReturnType<ModalData[T]>
    } catch (e) {
      throw new Error('modal_not_registered', { cause: e })
    }
  }

  return {
    show: () => tryCall('show'),
    close: () => tryCall('close'),
    ask: () => tryCall('ask')
  }
}
