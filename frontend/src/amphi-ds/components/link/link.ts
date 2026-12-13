import type { ResolvedPathname } from '$app/types'
import type { Snippet } from 'svelte'
import type { HTMLAnchorAttributes } from 'svelte/elements'
import type { ButtonComponentProps } from '../button/button'

export const LINK_BASE_CLASS = 'ads-link'

// FIXME ads update paths ExternalHref
export type ExternalHref = `https://${string}` | `http://${string}`

type NotButtonProps = { [K in Exclude<keyof ButtonComponentProps, 'text'>]?: never }
export type LinkComponentProps<AsButton extends boolean = false> = {
  text?: string | Snippet
  hideExternalIcon?: boolean
  href: ExternalHref | ResolvedPathname | `#${string}`
  button?: AsButton
  nav?: boolean
}

type LinkButtonProps<AsButton extends boolean = false> = LinkComponentProps<AsButton> &
  (AsButton extends true ? ButtonComponentProps : NotButtonProps)

export type LinkProps<AsButton extends boolean = false> = HTMLAnchorAttributes &
  LinkButtonProps<AsButton>
