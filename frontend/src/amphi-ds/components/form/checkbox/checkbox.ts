import type { SvelteHTMLElements } from 'svelte/elements'
import type { BaseSelectorComponentProps, Option } from '../formItems'

export const CHECKBOX_BASE_CLASS = 'ads-checkbox'

type CheckboxComponentProps = Omit<BaseSelectorComponentProps, 'options'> &
  Omit<Option, 'choice'> & {
    value?: boolean
  }

export type CheckboxProps = Pick<SvelteHTMLElements['input'], 'onchange'> & CheckboxComponentProps

type CheckboxGroupComponentProps = BaseSelectorComponentProps & {
  value?: string[]
}

export type CheckboxGroupProps = CheckboxGroupComponentProps

export function checkboxClass(
  options: Pick<CheckboxGroupComponentProps, 'size' | 'layout' | 'variant'> = {}
) {
  const { size = 'md', layout = 'form', variant = 'neutral' } = options
  return {
    label: [],
    container: {
      form: 'flex flex-col gap-1',
      selector: 'flex flex-col',
      chip: 'inline-flex gap-2'
    }[layout],
    item: {
      form: 'ads-checkbox-item-form',
      selector: 'ads-checkbox-item-selector',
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
      layout !== 'chip'
        ? ['ads-checkbox', { sm: 'ads-checkbox-sm', md: 'ads-checkbox-md' }[size]]
        : 'hidden'
  }
}
