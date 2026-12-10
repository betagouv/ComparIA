import type { SvelteHTMLElements } from 'svelte/elements'
import type { BaseFormFieldProps, Option } from '../formItems'

export const CHECKBOX_BASE_CLASS = 'ads-checkbox'
export const CHECKBOX_SIZES = ['sm', 'md'] as const
export type CheckboxSize = (typeof CHECKBOX_SIZES)[number]

type CheckboxComponentProps = BaseFormFieldProps &
  Omit<Option, 'choice'> & {
    value?: boolean
    size?: CheckboxSize
  }

export type CheckboxProps = Pick<SvelteHTMLElements['input'], 'onchange'> & CheckboxComponentProps

type CheckboxGroupComponentProps = BaseFormFieldProps & {
  value?: string[]
  options: Option[] | Readonly<Option[]>
  size?: CheckboxSize
  tiled?: boolean
}

export type CheckboxGroupProps = CheckboxGroupComponentProps

export function checkboxClass(options: Pick<CheckboxComponentProps, 'size'> = {}) {
  const { size = 'md' } = options
  return {
    label: [],
    icon: ['ads-checkbox', { sm: 'ads-checkbox-sm', md: 'ads-checkbox-md' }[size]]
  }
}
