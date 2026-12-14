import type { Shortcut } from 'unocss'
import { FORM_SIZES, SELECTOR_VARIANTS } from '../formItems'
import { RADIO_BASE_CLASS } from './radio'

export const baseFormItem = ['']
export const baseFormIcon = [
  'inline-flex border items-center justify-center bg-white',
  'before:(content-[""] inline-block)',
  'not-hover:(border-grey-700)',
  'hover:peer-not-checked:peer-not-disabled:(border-primary bg-primary-50)',
  'peer-focus:(outline-2 outline-offset-2 outline-primary)',
  'peer-checked:peer-disabled:before:bg-grey-800',
  'peer-disabled:(bg-grey-100 border-grey-300)'
]

export const baseSelectorItem = [
  'inline-flex items-center gap-2',
  'p-2 bg-white',
  'has-not-[:disabled]:hover:(bg-grey-100)',
  'has-[.text-grey-700]:(border-b border-b-grey-200)',
  'has-focus:(outline-2 -outline-offset-2 outline-primary)',
  'first:rounded-t-xl last:(rounded-b-xl border-0)'
]

export const baseChipItem: Shortcut[] = [
  [
    'ads-selector-item-chip',
    [
      'inline-flex gap-2',
      'has-focus:(outline-2 outline-offset-2 outline-primary)',
      // shared with BUTTON_BASE_CLASS
      'rounded-full text-sm',
      'cursor-pointer select-none',
      'has-disabled:(cursor-not-allowed)',
      'motion-safe:(transition-colors)',
      // share with dropdown button variant
      'bg-white border-1 border-grey-400',
      'hover:(bg-grey-100)',
      'has-disabled:(bg-grey-100 border-grey-300)'
    ].join(' ')
  ],
  ...FORM_SIZES.map((size): [string, string] => [
    `ads-selector-item-chip-${size}`,
    { sm: 'px-2 py-1', md: 'px-3 py-2' }[size]
  ]),
  ...SELECTOR_VARIANTS.map((variant): [string, string] => {
    const style = {
      neutral: 'bg-primary-100 text-primary border-primary',
      positive: 'bg-teal-100 text-teal-500 border-teal-500',
      negative: 'bg-red-100 text-red-400 border-red-400'
    }[variant]
    const iconColor = {
      neutral: 'icon-primary',
      positive: 'icon-teal',
      negative: 'icon-red-400'
    }[variant]
    return [
      `ads-selector-item-chip-${variant}`,
      `has-not-[:disabled]:has-checked:(${style}) has-not-[:disabled]:(${iconColor})`
    ]
  })
]

export const radioShortcuts: Shortcut[] = [
  // FORM
  [`${RADIO_BASE_CLASS}-item-form`, baseFormItem.join(' ')],
  [
    RADIO_BASE_CLASS,
    [
      ...baseFormIcon,
      'rounded-full',
      'before:(rounded-full)',
      'peer-checked:before:(bg-primary border-primary)',
      'peer-checked:peer-disabled:before:(bg-grey-400)'
    ].join(' ')
  ],
  ...FORM_SIZES.map((size): [string, string] => [
    `${RADIO_BASE_CLASS}-${size}`,
    { sm: 'size-4 before:size-2!', md: 'size-5 before:size-3!' }[size]
  ]),

  // SELECTOR
  [
    // share with tiled|selector checkbox
    `${RADIO_BASE_CLASS}-item-selector`,
    [
      ...baseSelectorItem,
      'after:(content-[""] inline-block size-4)',
      'after:has-checked:(i-lu-check bg-primary)'
    ].join(' ')
  ],

  // CHIP
  ...baseChipItem
]

export default {
  shortcuts: radioShortcuts
}
