import type { Snippet } from 'svelte'
import type { SvelteHTMLElements } from 'svelte/elements'
import type { LinkComponentProps } from './link'

export type NavLink = LinkComponentProps & {
  isCurrent?: () => boolean
}
export type NavComponentProps<T extends NavLink = NavLink> = {
  links: T[] | Readonly<T[]>
  inline?: boolean
  iconOnly?: boolean
  content?: Snippet<[T]>
}

export type NavProps = SvelteHTMLElements['nav'] & NavComponentProps
