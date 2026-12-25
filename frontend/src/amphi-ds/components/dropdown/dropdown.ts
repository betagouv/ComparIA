import type { Placement } from '@floating-ui/dom'
import type { Snippet } from 'svelte'
import type { ClassValue, HTMLAnchorAttributes, SvelteHTMLElements } from 'svelte/elements'
import type { Option } from '../form/formItems'
import type { IconClass } from '../icon/icon'
import type { LinkComponentProps } from '../link/link'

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
  teleport?: boolean
  buttonClass?: ClassValue
  onClose?: () => void
} & SvelteHTMLElements['div']

export type DropdownProps = HTMLAnchorAttributes & DropdownComponentProps

type BaseDropdownSelect = DropdownComponentProps & {
  id: string
  options: Option[] | Readonly<Option[]>
  selectorLabel: string
}
// DropdownSelect (radio group)
export type DropdownSelectProps = BaseDropdownSelect & {
  value?: string
}

// DropdownSelection (checkbox group)
export type DropdownSelectionProps = BaseDropdownSelect & {
  value?: string[]
}

// Nav
export type DropdownNavComponentProps = DropdownComponentProps & {
  links: LinkComponentProps[] | Readonly<LinkComponentProps[]>
}
export type DropdownNavProps = DropdownNavComponentProps
