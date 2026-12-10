import type { Shortcut } from 'unocss'
import { RADIO_BASE_CLASS, RADIO_SIZES } from './radio'

export const radioShortcuts: Shortcut[] = [
  [
    RADIO_BASE_CLASS,
    [
      'inline-flex border items-center justify-center bg-white rounded-full',
      'before:(content-[""] inline-block rounded-full)',
      'not-hover:(border-grey-700)',
      'hover:peer-not-checked:peer-not-disabled:(border-primary bg-primary-50)',
      'peer-focus:(outline-2 outline-offset-2 outline-primary)',
      'peer-checked:before:(bg-primary border-primary)',
      'peer-checked:peer-disabled:before:bg-grey-800',
      'peer-disabled:(bg-grey-100 border-grey-300)'
    ].join(' ')
  ],
  [
    `${RADIO_BASE_CLASS}-tiled`,
    [
      'flex items-center gap-2',
      'p-2 bg-white hover:(bg-grey-100)',
      'after:(content-[""] inline-block size-4)',
      'after:has-checked:(i-lu-check bg-primary)',
      'has-[.text-grey-700]:(border-b border-b-grey-200)',
      'has-focus:(outline-2 -outline-offset-2 outline-primary)',
      'first:rounded-t-xl last:(rounded-b-xl border-0)'
    ].join(' ')
  ],
  ...RADIO_SIZES.map((size): [string, string] => [
    `${RADIO_BASE_CLASS}-${size}`,
    { sm: 'size-4 before:size-2!', md: 'size-5 before:size-3!' }[size]
  ])
]

export default {
  shortcuts: radioShortcuts
}
