import type { BaseSelectorComponentProps } from '../formItems'

export const RADIO_BASE_CLASS = 'ads-radio'

type RadioGroupComponentProps = BaseSelectorComponentProps & {
  value?: string
}

export type RadioGroupProps = RadioGroupComponentProps

export function radioClass(
  options: Pick<RadioGroupComponentProps, 'size' | 'layout' | 'variant'> = {}
) {
  const { size = 'md', layout = 'form', variant = 'neutral' } = options
  return {
    label: [],
    container: {
      form: 'flex flex-col gap-2',
      selector: 'flex flex-col',
      chip: 'inline-flex gap-2'
    }[layout],
    item: {
      form: 'ads-radio-item-form',
      selector: 'ads-radio-item-selector',
      chip: [
        'ads-selector-item-chip',
        { sm: 'ads-selector-item-chip-sm', md: 'ads-selector-item-chip-md' }[size],
        {
          neutral: 'ads-selector-item-chip-neutral',
          positive: 'ads-selector-item-chip-positive',
          negative: 'ads-selector-item-chip-negative'
        }[variant]
      ]
    }[layout],
    checker:
      layout === 'form' ? ['ads-radio', { sm: 'ads-radio-sm', md: 'ads-radio-md' }[size]] : 'hidden'
  }
}
