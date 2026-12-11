import type { BaseFormFieldProps } from '../formItems'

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
