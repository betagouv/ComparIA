import type { Shortcut } from 'unocss'
import { CHECKBOX_BASE_CLASS, CHECKBOX_SIZES } from './checkbox'

export const checkboxShortcuts: Shortcut[] = [
  [
    CHECKBOX_BASE_CLASS,
    [
      'inline-flex border items-center justify-center bg-white rounded-sm',
      'before:(content-[""] inline-block)',
      'not-hover:(border-grey-700)',
      'hover:peer-not-checked:peer-not-disabled:(border-primary bg-primary-50)',
      'peer-focus:(outline-2 outline-offset-2 outline-primary)',
      'peer-checked:(bg-primary border-primary)',
      'peer-checked:before:(i-lu-check bg-[contrast-color(var(--color-primary))])',
      'peer-checked:peer-disabled:before:bg-grey-800',
      'peer-disabled:(bg-grey-100 border-grey-300)'
    ].join(' ')
  ],
  [
    `${CHECKBOX_BASE_CLASS}-tiled`,
    [
      'flex items-center gap-2',
      'p-2 bg-white hover:(bg-grey-100)',
      'has-[.text-grey-700]:(border-b border-b-grey-200)',
      'has-focus:(outline-2 -outline-offset-2 outline-primary)',
      'first:rounded-t-xl last:(rounded-b-xl border-0)'
    ].join(' ')
  ],
  ...CHECKBOX_SIZES.map((size): [string, string] => [
    `${CHECKBOX_BASE_CLASS}-${size}`,
    { sm: 'size-4 before:size-3!', md: 'size-5 before:size-4!' }[size]
  ])
]

export default {
  shortcuts: checkboxShortcuts
}
