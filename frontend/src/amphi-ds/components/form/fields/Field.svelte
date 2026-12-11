<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import type { FormFieldProps } from './field'
  import { fieldClass } from './fields'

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
  const c = $derived(fieldClass({ size, inner }))
</script>

<div {...props} id={ids.field} class={[c.container, props.class]}>
  {#if inner}
    <label class={c.label}>
      {@render formItem?.(formItemProps, cleanErrors)}
      {#if icon}<Icon {icon} {size} />{/if}
      <span class={['inline-flex flex-col']}>
        <span>
          {label}
          {#if required}<Icon icon="i-lu-asterisk" size="xs" class={c.required} />{/if}
        </span>
        {#if help}
          <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
        {/if}
      </span>
    </label>
  {:else}
    <label for={id} class={c.label}>
      {#if icon}<Icon {icon} {size} />{/if}
      {label}
      {#if required}<Icon icon="i-lu-asterisk" size="xs" class={c.required} />{/if}
    </label>
    {@render formItem?.(formItemProps, cleanErrors)}
    {#if help}
      <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
    {/if}
  {/if}

  <div hidden={!error} id={ids.messages} aria-live="polite" class={c.errors}>
    {#if error}
      <p class="ads-form-errors">{error}</p>
    {/if}
  </div>
</div>
