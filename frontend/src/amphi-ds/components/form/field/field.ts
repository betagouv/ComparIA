import type { Snippet } from 'svelte'
import type { SvelteHTMLElements } from 'svelte/elements'
import type { BaseFormFieldProps, FormItemSnippetProps } from '../formItems'

export type FormFieldComponentProps = BaseFormFieldProps & {
  inner?: boolean
  formItem?: Snippet<[FormItemSnippetProps]>
}

export type FormFieldProps = SvelteHTMLElements['div'] & FormFieldComponentProps
