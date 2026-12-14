import type { SvelteHTMLElements } from 'svelte/elements'
import { split } from '../../../utils/object'
import type { BaseFormFieldProps, FormItemSnippet } from '../formItems'
import { baseFormFieldProps } from '../formItems'

// FIELDSET

export type FormFieldsetComponentProps = BaseFormFieldProps
export type FormFieldsetProps = SvelteHTMLElements['fieldset'] &
  FormFieldsetComponentProps & {
    formItem: FormItemSnippet
  }

export const fieldsetProps = [
  ...baseFormFieldProps
] as const satisfies (keyof FormFieldsetComponentProps)[]
type FieldsetMissingKeys = Exclude<keyof FormFieldsetComponentProps, (typeof fieldsetProps)[number]>
const _fieldsetMissingKeys: FieldsetMissingKeys extends never ? false : FieldsetMissingKeys = false

export function extractFieldsetProps<T extends FormFieldsetComponentProps>(props: T) {
  return split(props, fieldsetProps)
}

// FIELD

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
type FieldMissingKeys = Exclude<keyof FormFieldComponentProps, (typeof fieldProps)[number]>
const _fieldMissingKeys: FieldMissingKeys extends never ? false : FieldMissingKeys = false

export function extractFieldProps<T extends FormFieldComponentProps>(props: T) {
  return split(props, fieldProps)
}

// COMMON

export const FIELD_BASE_CLASS = 'ads-field'

export function fieldClass(
  options: Pick<BaseFormFieldProps, 'size' | 'hideLabel'> & { inner?: boolean } = {}
) {
  const { size = 'md', inner = false, hideLabel = false } = options
  const classes = inner
    ? {
        container: 'items-center',
        label: 'gap-2 inline-flex items-center'
      }
    : {
        container: 'flex-col gap-1.5',
        label: ['font-600', { 'sr-only': hideLabel }]
      }
  return {
    ...classes,
    errors: ['text-red-700 text-xs'],
    label: classes.label,
    required:
      'text-primary group-data-invalid/field:text-red-700 group-data-disabled/field:bg-grey',
    hint: ['text-xs text-grey-700 group-data-disabled/field:text-grey-500'],
    container: ['group/field text-sm inline-flex data-disabled:text-grey-800', classes.container]
  }
}
