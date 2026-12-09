import type { BaseFormFieldProps, Option } from '../formItems'

export const RADIO_BASE_CLASS = 'ads-radio'
export const RADIO_SIZES = ['sm', 'md'] as const
export type RadioSize = (typeof RADIO_SIZES)[number]

type RadioGroupComponentProps = {
  value?: string
  options?: Option[] | Readonly<Option[]>
  size?: RadioSize
} & BaseFormFieldProps

export type RadioGroupProps = RadioGroupComponentProps

export function radioClass(options: Pick<RadioGroupComponentProps, 'size'> = {}) {
  const { size = 'md' } = options
  return {
    label: [],
    icon: ['ads-radio', { sm: 'ads-radio-sm', md: 'ads-radio-md' }[size]]
  }
}
