import type { Snippet } from 'svelte'
import type { IconClass } from '../icon/icon'

export type Option = {
  label: string
  choice: string
  icon?: IconClass
  src?: string
  help?: string
  disabled?: boolean
}

export const FORM_SIZES = ['sm', 'md'] as const
export type FormSize = (typeof FORM_SIZES)[number]

export type FormItemSnippetProps = {
  id: string
  required?: boolean
  disabled?: boolean
  'aria-describedby'?: string
  'aria-invalid'?: 'true'
}
export type FormItemSnippet = Snippet<[FormItemSnippetProps, cleanErrors: () => void]>

export type BaseFormFieldProps = {
  id: string
  label: string
  required?: boolean
  disabled?: boolean
  hidden?: boolean
  help?: string
  icon?: IconClass
  size?: FormSize
  hideLabel?: boolean
  errors?: Record<string, string>
}

export const baseFormFieldProps = [
  'id',
  'label',
  'required',
  'disabled',
  'hidden',
  'help',
  'icon',
  'size',
  'hideLabel',
  'errors'
] as const satisfies (keyof BaseFormFieldProps)[]
type MissingKeys = Exclude<keyof BaseFormFieldProps, (typeof baseFormFieldProps)[number]>
const _missingKeys: MissingKeys extends never ? false : MissingKeys = false

// Selectors (radio + checkbox)
export const SELECTOR_LAYOUTS = ['form', 'selector', 'chip'] as const
export const SELECTOR_VARIANTS = ['neutral', 'positive', 'negative'] as const

export type SelectorLayout = (typeof SELECTOR_LAYOUTS)[number]
export type SelectorVariant = (typeof SELECTOR_VARIANTS)[number]
export type BaseSelectorComponentProps = BaseFormFieldProps & {
  size?: FormSize
  layout?: SelectorLayout
  variant?: SelectorVariant
  options: Option[] | Readonly<Option[]>
}
