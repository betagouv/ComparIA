import type { Shortcut } from 'unocss'
import { BUTTON_BASE_CLASS, BUTTON_SIZES, BUTTON_VARIANTS } from './button'

const BASE_DISABLED = 'disabled:(bg-grey-400 border-grey-400 text-grey)'
const OUTLINE_DISABLED = 'disabled:(bg-grey-100 border-grey-400 text-grey)'

export const buttonShortcuts: Shortcut[] = [
  [
    BUTTON_BASE_CLASS,
    [
      'inline-flex items-center justify-center gap-1',
      'rounded-full font-medium text-sm',
      'cursor-pointer select-none',
      'focus-visible:(outline-2 outline-offset-2 outline-primary)',
      'disabled:(cursor-not-allowed)',
      'motion-safe:(transition-colors)'
    ].join(' ')
  ],
  ...BUTTON_VARIANTS.map((variant): [string, string] => [
    `${BUTTON_BASE_CLASS}-${variant}`,
    {
      primary: [
        'bg-primary text-[contrast-color(var(--color-primary))]',
        'not-disabled:hover:(bg-primary-600 text-[contrast-color(var(--color-primary-600))]!)',
        'not-disabled:active:(bg-primary-700! text-[contrast-color(var(--color-primary-700))]!)',
        BASE_DISABLED
      ],
      secondary: [
        'bg-black text-[contrast-color(var(--color-black))]',
        'not-disabled:hover:(bg-grey-700 text-[contrast-color(var(--color-grey-700))]!)',
        'not-disabled:active:(bg-grey-800! text-[contrast-color(var(--color-grey-800))]!)',
        BASE_DISABLED
      ],
      tertiary: [
        'bg-white text-primary border-1 border-primary',
        'not-disabled:hover:(bg-primary-50)',
        'not-disabled:active:(bg-primary-100! border-primary-700! text-primary-700)',
        OUTLINE_DISABLED
      ],
      expandable: [
        'bg-white border-1 border-grey-400 icon-primary',
        'not-disabled:hover:(bg-grey-100)',
        'not-disabled:aria-expanded:(bg-primary-100 text-primary)',
        'after:(content-[""] size-4 inline-block i-lu-chevron-down)',
        'aria-expanded:after:(i-lu-chevron-up size-4)',
        OUTLINE_DISABLED
      ]
    }[variant].join(' ')
  ]),
  ...BUTTON_SIZES.map((size): [string, string] => [
    `${BUTTON_BASE_CLASS}-${size}`,
    { sm: 'px-2 py-1', md: 'px-3 py-2', lg: 'px-4 py-3' }[size]
  ]),
  ...BUTTON_SIZES.map((size): [string, string] => [
    `${BUTTON_BASE_CLASS}-${size}-icon-only`,
    { sm: 'p-1.5', md: 'p-2.5', lg: 'p-3' }[size]
  ])
]

export default {
  shortcuts: buttonShortcuts,
  safelist: [
    BUTTON_BASE_CLASS,
    ...BUTTON_VARIANTS.map((variant) => `${BUTTON_BASE_CLASS}-${variant}`),
    ...BUTTON_SIZES.flatMap((size) => [
      `${BUTTON_BASE_CLASS}-${size}`,
      `${BUTTON_BASE_CLASS}-${size}-icon-only`
    ])
  ]
}
