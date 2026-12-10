import type { Snippet } from 'svelte'
import type { IconClass } from '../icon/icon'

export type Option = {
  label: string
  choice: string
  icon?: IconClass
  src?: string
  help?: string
}

export type FormItemSnippetProps = {
  id: string
  required?: boolean
  disabled?: boolean
  'aria-describedby'?: string
  'aria-invalid'?: 'true'
}

export type BaseFormFieldProps = {
  id: string
  label: string | Snippet<[FormItemSnippetProps]>
  required?: boolean
  disabled?: boolean
  hidden?: boolean
  help?: string
  icon?: IconClass
  size?: 'sm' | 'md'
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
  'errors'
] as const satisfies (keyof BaseFormFieldProps)[]
type MissingKeys = Exclude<keyof BaseFormFieldProps, (typeof baseFormFieldProps)[number]>
const _missingKeys: MissingKeys extends never ? false : MissingKeys = false
