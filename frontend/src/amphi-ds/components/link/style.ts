import type { Shortcut } from 'unocss'
import { LINK_BASE_CLASS } from './link'

const BASE = 'inline-flex items-center cursor-pointer'

export const textShortcuts: Shortcut[] = [
  [LINK_BASE_CLASS, [BASE, 'gap-1', 'underline decoration-1 hover:decoration-2'].join(' ')]
]

export default {
  shortcuts: textShortcuts
}
