import type { Placement } from '@floating-ui/dom'
import type { Snippet } from 'svelte'
import type { ClassValue, HTMLAnchorAttributes, SvelteHTMLElements } from 'svelte/elements'
import type { IconClass } from '../icon/icon'

export type DropdownComponentProps = {
  label: string | Snippet
  content?: string | Snippet<[close: (focusButton?: boolean) => void]>
  icon?: IconClass
  closeOnSelect?: boolean
  disabledNavigation?: boolean
  disabled?: boolean
  placement?: Placement
  maxHeight?: string
  maxWidth?: string
  buttonClass?: ClassValue
  onClose?: () => void
} & SvelteHTMLElements['div']

export type DropdownProps = HTMLAnchorAttributes & DropdownComponentProps
