import type { Snippet } from 'svelte'
import type { SvelteHTMLElements } from 'svelte/elements'
import { split } from '../../../utils/object'
import type { BaseFormFieldProps, FormItemSnippetProps } from '../formItems'
import { baseFormFieldProps } from '../formItems'

export type FormFieldsetComponentProps = {
  tiled?: boolean
} & BaseFormFieldProps

export type FormFieldsetProps = SvelteHTMLElements['fieldset'] &
  FormFieldsetComponentProps & {
    formItem: Snippet<[FormItemSnippetProps]>
  }

export const fieldsetProps = [
  ...baseFormFieldProps,
  'tiled'
] as const satisfies (keyof FormFieldsetComponentProps)[]
type MissingKeys = Exclude<keyof FormFieldsetComponentProps, (typeof fieldsetProps)[number]>
const _missingKeys: MissingKeys extends never ? false : MissingKeys = false

export function extractFieldsetProps<T extends FormFieldsetComponentProps>(props: T) {
  return split(props, fieldsetProps)
}
