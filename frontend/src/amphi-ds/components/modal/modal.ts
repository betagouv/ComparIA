import type { Snippet } from 'svelte'
import type { HTMLDialogAttributes } from 'svelte/elements'

export const MODAL_SIZES = ['xs', 'sm', 'md', 'lg', 'xl'] as const
export type ModalSize = (typeof MODAL_SIZES)[number]

export type ModalComponentProps = {
  open?: boolean
  choice?: string
  size?: ModalSize
  onOpen?: () => void
  onClose?: (value?: string) => void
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
