import type { Shortcut } from 'unocss'
import { LINK_BASE_CLASS } from './link'

const BASE = 'inline-flex items-center cursor-pointer'

export const textShortcuts: Shortcut[] = [
  [LINK_BASE_CLASS, [BASE, 'gap-1', 'underline decoration-1 hover:decoration-2'].join(' ')],
  [
    `${LINK_BASE_CLASS}-nav`,
    [
      BASE,
      'p-2 gap-2 rounded-lg text-sm text-grey-950',
      'hover:(bg-grey-100)',
      'aria-current:(bg-primary-100 text-primary)',
      'focus-visible:(outline-2 outline-offset-2 outline-primary)',
      'motion-safe:(transition-colors)'
    ].join(' ')
  ]
]

export default {
  shortcuts: textShortcuts
}
