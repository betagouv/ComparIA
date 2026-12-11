import type { SvelteHTMLElements } from 'svelte/elements'
import { split } from '../../../utils/object'
import type { BaseFormFieldProps, FormItemSnippet } from '../formItems'
import { baseFormFieldProps } from '../formItems'

export type FormFieldComponentProps = BaseFormFieldProps & {
  inner?: boolean
}

export type FormFieldProps = SvelteHTMLElements['div'] &
  FormFieldComponentProps & {
    formItem: FormItemSnippet
  }

export const fieldProps = [
  ...baseFormFieldProps,
  'inner'
] as const satisfies (keyof FormFieldComponentProps)[]
type MissingKeys = Exclude<keyof FormFieldComponentProps, (typeof fieldProps)[number]>
const _missingKeys: MissingKeys extends never ? false : MissingKeys = false

export function extractFieldProps<T extends FormFieldComponentProps>(props: T) {
  return split(props, fieldProps)
}
