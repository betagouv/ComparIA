import type { Snippet } from 'svelte'
import type { HTMLDialogAttributes } from 'svelte/elements'

export const MODAL_SIZES = ['xs', 'sm', 'md', 'lg', 'xl'] as const
export type ModalSize = (typeof MODAL_SIZES)[number]

export type ModalComponentProps = {
  open?: boolean
  /** Bindable dialog.returnValue, do not set it */
  choice?: string
  size?: ModalSize
  /** Ask to register the modal to be available with `useModal(modalId)` */
  register?: boolean
  onOpen?: () => void
  onClose?: (value?: string) => void
  /** Return `true` in hook to prevent closing */
  onBeforeClose?: (value?: string) => boolean | void
  trigger?: Snippet<[btnProps: { 'aria-controls': string; onclick: () => void }]>
  body: Snippet<
    [
      props: { id: string; titleId: string },
      btnProps: { 'aria-controls': string; onclick: () => void },
      close: (returnValue?: string) => void
    ]
  >
}

export type ModalProps = HTMLDialogAttributes & ModalComponentProps
