import type { Placement } from '@floating-ui/dom'
import type { Snippet } from 'svelte'
import type { HTMLAnchorAttributes } from 'svelte/elements'

export type TooltipComponentProps = {
  content?: string | Snippet
  label?: string
  placement?: Placement
  maxWidth?: string
  maxHeight?: string
}

export type TooltipProps = HTMLAnchorAttributes & TooltipComponentProps
