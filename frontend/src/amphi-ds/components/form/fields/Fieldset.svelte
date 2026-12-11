<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import type { FormFieldsetProps } from './fieldset'

  let {
    id,
    label,
    help,
    required,
    disabled,
    hidden,
    errors = $bindable(),
    icon,
    size = 'md',
    tiled = false,
    formItem,
    ...props
  }: FormFieldsetProps = $props()

  const ids = $derived({
    field: `fieldset-${id}`,
    legend: `fieldset-legend-${id}`,
    messages: `fieldset-messages-${id}`
  })

  const error = $derived(errors?.[id])
  function cleanErrors() {
    if (errors && error) delete errors[id]
  }

  const formItemProps = $derived({
    id,
    required,
    disabled,
    'aria-invalid': error ? ('true' as const) : undefined
  })
</script>

<fieldset
  {...props}
  id={ids.field}
  aria-labelledby={`${ids.legend} ${ids.messages}`}
  class={['ads-fieldset', { 'ads-fieldset-error': !!error }]}
  {hidden}
>
  <legend
    class={[
      'text-grey-950 mb-2 font-bold inline-flex flex-col',
      { sm: 'text-sm', md: 'text-base' }[size],
      { 'sr-only': tiled }
    ]}
    id={ids.legend}
  >
    <span>
      {#if icon}<Icon {icon} {size} />{/if}
      {label}
      {#if required}<span class="text-red-600">*</span>{/if}
    </span>
    {#if help}
      <span class={['text-grey-700 text-xs']}>{help}</span>
    {/if}
  </legend>

  {@render formItem?.(formItemProps, cleanErrors)}

  <div
    hidden={!error}
    id={ids.messages}
    aria-live="polite"
    class={['ads-form-errors', { 'sr-only': tiled }]}
  >
    {#if error}
      <p class="ads-form-errors">{error}</p>
    {/if}
  </div>
</fieldset>
