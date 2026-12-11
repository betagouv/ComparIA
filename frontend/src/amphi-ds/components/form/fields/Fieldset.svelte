<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import { fieldClass } from './fields'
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
  const c = $derived(fieldClass({ size }))
</script>

<fieldset
  {...props}
  {disabled}
  id={ids.field}
  aria-labelledby={`${ids.legend} ${ids.messages}`}
  {hidden}
  class="disabled:(text-grey)"
>
  <!-- gap not working on fieldset -->
  <div class={c.container}>
    <legend class={[c.label, { 'sr-only': tiled }]} id={ids.legend}>
      <span>
        {#if icon}<Icon {icon} {size} />{/if}
        {label}
        {#if required}<Icon icon="i-lu-asterisk" size="xs" class={c.required} />{/if}
      </span>
      {#if help}
        <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
      {/if}
    </legend>

    {@render formItem?.(formItemProps, cleanErrors)}

    <div
      hidden={!error}
      id={ids.messages}
      aria-live="polite"
      class={[c.errors, { 'sr-only': tiled }]}
    >
      {#if error}
        <p class="ads-form-errors">{error}</p>
      {/if}
    </div>
  </div>
</fieldset>
