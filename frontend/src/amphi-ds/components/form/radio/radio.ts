import type { BaseFormFieldProps, Option } from '../formItems'

export const RADIO_BASE_CLASS = 'ads-radio'
export const RADIO_SIZES = ['sm', 'md'] as const
export type RadioSize = (typeof RADIO_SIZES)[number]

type RadioGroupComponentProps = {
  value?: string
  options?: Option[] | Readonly<Option[]>
  size?: RadioSize
  tiled?: boolean
} & BaseFormFieldProps

export type RadioGroupProps = RadioGroupComponentProps

export function radioClass(options: Pick<RadioGroupComponentProps, 'size' | 'tiled'> = {}) {
  const { size = 'md', tiled = false } = options
  return {
    label: [],
    container: tiled ? 'ads-radio-tiled' : null,
    icon: ['ads-radio', { sm: 'ads-radio-sm', md: 'ads-radio-md' }[size]]
  }
}
