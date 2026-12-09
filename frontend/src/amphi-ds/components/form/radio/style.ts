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
  ...RADIO_SIZES.map((size): [string, string] => [
    `${RADIO_BASE_CLASS}-${size}`,
    { sm: 'size-4 before:size-2!', md: 'size-5 before:size-3!' }[size]
  ])
]

export default {
  shortcuts: radioShortcuts
}
