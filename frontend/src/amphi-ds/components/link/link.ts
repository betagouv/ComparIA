import type { ResolvedPathname } from '$app/types'
import type { HTMLAnchorAttributes } from 'svelte/elements'
import type { ButtonComponentProps } from '../button/button'

// FIXME ads update paths ExternalHref
export type ExternalHref = `https://${string}` | `http://${string}`

type NotButtonProps = { [K in Exclude<keyof ButtonComponentProps, 'text'>]?: never }
type LinkOwnProps<AsButton extends boolean = false> = {
  text?: string
  hideExternalIcon?: boolean
  href: ExternalHref | ResolvedPathname | `#${string}`
  button?: AsButton
}

type LinkComponentProps<AsButton extends boolean = false> = LinkOwnProps<AsButton> &
  (AsButton extends true ? ButtonComponentProps : NotButtonProps)

export type LinkProps<AsButton extends boolean = false> = HTMLAnchorAttributes &
  LinkComponentProps<AsButton>
