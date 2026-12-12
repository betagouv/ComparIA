import { pick } from '../../../utils/object'
import type { BaseFormFieldProps } from '../formItems'
import { fieldClass } from './fields'

type FieldState = Pick<BaseFormFieldProps, 'id' | 'required' | 'disabled' | 'errors' | 'size'> & {
  inner?: boolean
  kind: 'field' | 'fieldset'
}

export function useField(data: () => FieldState) {
  const state = $derived(data())
  const ids = $derived({
    field: `${state.kind}-${state.id}`,
    legend: `${state.kind}-legend-${state.id}`,
    messages: `${state.kind}-messages-${state.id}`
  })

  const error = $derived(state.errors?.[state.id])

  function cleanErrors() {
    console.log('change')
    if (state.errors && error) {
      delete state.errors[state.id]
    }
  }

  const itemProps = $derived({
    ...pick(state, ['id', 'required', 'disabled']),
    'aria-invalid': error ? ('true' as const) : undefined,
    'aria-describedby': state.kind === 'field' ? `${ids.messages}` : undefined
  })
  const c = $derived(fieldClass(pick(state, ['size', 'inner'])))

  const dataset = $derived({
    'data-disabled': state.disabled || undefined,
    'data-invalid': !!error || undefined
  })

  return {
    get ids() {
      return ids
    },
    get error() {
      return error
    },
    get formItemProps() {
      return itemProps
    },
    get c() {
      return c
    },
    get dataset() {
      return dataset
    },
    cleanErrors
  }
}
