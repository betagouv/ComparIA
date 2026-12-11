import type { Shortcut } from 'unocss'
import { TEXT_BASE_CLASS } from './text'

export const textShortcuts: Shortcut[] = [
  [
    TEXT_BASE_CLASS,
    [
      'resize-none',
      'inline-flex gap-2 items-center px-3 py-2',
      'text-grey-950 border border-grey-400 radius-lg rounded-lg',
      'has-not-[:disabled]:(bg-white shadow-xs)',
      'has-disabled:(bg-grey-100)',
      'has-aria-invalid:(border-red!)',
      'has-focus-visible:(outline-2 outline-offset-2 outline-primary)'
    ].join(' ')
  ]
]

export default {
  shortcuts: textShortcuts
}
