import type { Snippet } from 'svelte'
import type { SvelteHTMLElements } from 'svelte/elements'
import type { BaseFormFieldProps, FormItemSnippetProps } from '../formItems'

export type FormFieldsetComponentProps = {
  formItem: Snippet<[FormItemSnippetProps]>
} & BaseFormFieldProps

export type FormFieldsetProps = SvelteHTMLElements['fieldset'] & FormFieldsetComponentProps
