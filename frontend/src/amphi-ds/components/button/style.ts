import type { Shortcut } from 'unocss'
import { BUTTON_BASE_CLASS, BUTTON_SIZES, BUTTON_VARIANTS } from './button'

const BASE_DISABLED = 'disabled:(bg-grey-100 border-grey-100 text-grey-300)'

export const buttonShortcuts: Shortcut[] = [
  [
    BUTTON_BASE_CLASS,
    [
      'inline-flex items-center justify-center gap-1',
      'rounded-full font-medium',
      'cursor-pointer select-none',
      'focus-visible:(outline-offset-2 outline-primary-500)',
      'disabled:(cursor-not-allowed)',
      'motion-safe:(transition-colors)'
    ].join(' ')
  ],
  ...BUTTON_VARIANTS.map((variant): [string, string] => [
    `${BUTTON_BASE_CLASS}-${variant}`,
    {
      primary: [
        'bg-primary border-1 border-primary text-white',
        'not-disabled:hover:(bg-primary-600)',
        'not-disabled:active:(bg-primary-700! border-primary-700)',
        BASE_DISABLED
      ],
      secondary: [
        'bg-black border-1 border-black text-white',
        'not-disabled:hover:(bg-grey-700 border-grey-700)',
        'not-disabled:active:(bg-grey-800! border-grey-800)',
        BASE_DISABLED
      ],
      tertiary: [
        'bg-white text-primary border-1 border-primary',
        'not-disabled:hover:(bg-primary-50)',
        'not-disabled:active:(bg-primary-100! border-primary-700 text-primary-700)',
        'disabled:(bg-grey-50 border-grey-100 text-grey-200)'
      ]
    }[variant].join(' ')
  ]),
  ...BUTTON_SIZES.map((size): [string, string] => [
    `${BUTTON_BASE_CLASS}-${size}`,
    {
      sm: 'px-2 py-1 focus-visible:outline-2',
      md: 'px-3 py-2 focus-visible:outline-3'
    }[size]
  ]),
  ...BUTTON_SIZES.map((size): [string, string] => [
    `${BUTTON_BASE_CLASS}-${size}-icon-only`,
    {
      sm: 'p-1 focus-visible:outline-2',
      md: 'p-2 focus-visible:outline-3'
    }[size]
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
