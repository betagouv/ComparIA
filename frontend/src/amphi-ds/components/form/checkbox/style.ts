import type { Shortcut } from 'unocss'
import { FORM_SIZES } from '../formItems'
import { baseChipItem, baseFormIcon, baseFormItem, baseSelectorItem } from '../radio/style'
import { CHECKBOX_BASE_CLASS } from './checkbox'

export const checkboxShortcuts: Shortcut[] = [
  // FORM
  [`${CHECKBOX_BASE_CLASS}-item-form`, baseFormItem.join(' ')],
  [
    CHECKBOX_BASE_CLASS,
    [
      ...baseFormIcon,
      'rounded-sm',
      'peer-checked:(bg-primary border-primary)',
      'peer-checked:before:(i-lu-check bg-[contrast-color(var(--color-primary))])'
    ].join(' ')
  ],
  ...FORM_SIZES.map((size): [string, string] => [
    `${CHECKBOX_BASE_CLASS}-${size}`,
    { sm: 'size-4 before:size-3!', md: 'size-5 before:size-4!' }[size]
  ]),

  // SELECTOR
  [`${CHECKBOX_BASE_CLASS}-item-selector`, baseSelectorItem],

  // CHIP
  ...baseChipItem
]

export default {
  shortcuts: checkboxShortcuts
}
