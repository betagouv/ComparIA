<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import type { FormFieldProps } from './field'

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
    inner = false,
    formItem,
    ...props
  }: FormFieldProps = $props()

  const ids = $derived({
    field: `field-${id}`,
    messages: `field-messages-${id}`
  })
  const error = $derived(errors?.[id])

  function cleanErrors() {
    console.log('change')
    if (errors && error) {
      delete errors[id]
    }
  }

  const formItemProps = $derived({
    id,
    required,
    disabled,
    'aria-invalid': error ? ('true' as const) : undefined,
    'aria-describedby': `${ids.messages}`
  })
</script>

<div {...props} id={ids.field} class={['ads-field', props.class]}>
  <label class="gap-2 inline-flex items-center" for={!inner ? id : undefined}>
    {#if inner}
      {@render formItem?.(formItemProps, cleanErrors)}
    {/if}
    {#if icon}<Icon {icon} {size} />{/if}
    <span class={['inline-flex flex-col', { sm: 'text-sm', md: 'text-base' }[size]]}>
      <span>
        {label}
        {#if required}<span class="text-red-600">*</span>{/if}
      </span>
      {#if help}
        <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
      {/if}
    </span>
  </label>

  {#if !inner}
    {@render formItem?.(formItemProps, cleanErrors)}
  {/if}

  <div hidden={!error} id={ids.messages} aria-live="polite" class="ads-form-errors">
    {#if error}
      <p class="ads-form-errors">{error}</p>
    {/if}
  </div>
</div>
