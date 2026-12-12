import type { SvelteHTMLElements } from 'svelte/elements'
import { split } from '../../../utils/object'
import type { BaseFormFieldProps, FormItemSnippet } from '../formItems'
import { baseFormFieldProps } from '../formItems'

// FIELDSET

export type FormFieldsetComponentProps = {
  tiled?: boolean
} & BaseFormFieldProps

export type FormFieldsetProps = SvelteHTMLElements['fieldset'] &
  FormFieldsetComponentProps & {
    formItem: FormItemSnippet
  }

export const fieldsetProps = [
  ...baseFormFieldProps,
  'tiled'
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

export function fieldClass(options: Pick<BaseFormFieldProps, 'size'> & { inner?: boolean } = {}) {
  const { size = 'md', inner = false } = options
  const classes = inner
    ? {
        container: 'items-center',
        label: 'gap-2 inline-flex items-center',
        elem: []
      }
    : {
        label: ['font-600'],
        container: 'flex-col gap-1.5 has-disabled:text-grey'
      }
  return {
    ...classes,
    errors: ['text-red-700 text-xs'],
    label: [classes.label],
    required: 'text-red-700',
    elem: [],
    container: ['text-sm inline-flex', classes.container]
  }
}
