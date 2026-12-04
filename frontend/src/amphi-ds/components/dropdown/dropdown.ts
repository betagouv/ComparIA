import type { Placement } from '@floating-ui/dom'
import type { Snippet } from 'svelte'
import type { ClassValue, HTMLAnchorAttributes, SvelteHTMLElements } from 'svelte/elements'

export type DropdownComponentProps = {
  label: string | Snippet
  content?: string | Snippet<[close: (focusButton?: boolean) => void]>
  closeOnSelect?: boolean
  role?: 'menu' | null
  disabled?: boolean
  placement?: Placement
  maxHeight?: string
  maxWidth?: string
  buttonClass?: ClassValue
  onClose?: () => void
} & SvelteHTMLElements['div']

export type DropdownProps = HTMLAnchorAttributes & DropdownComponentProps
