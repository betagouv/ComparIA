<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import type { FormFieldProps } from './fields'
  import { useField } from './useField.svelte'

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

  const field = useField(() => ({
    kind: 'field',
    id,
    required,
    disabled,
    errors,
    size,
    inner
  }))
</script>

<div {...props} id={field.ids.field} class={[field.c.container, props.class]}>
  {#if inner}
    <!-- For checkbox and radio -->
    <label class={field.c.label}>
      {@render formItem?.(field.formItemProps, field.cleanErrors)}
      {#if icon}<Icon {icon} {size} />{/if}
      <span class={['inline-flex flex-col']}>
        <span>
          {label}
          {#if required}<Icon icon="i-lu-asterisk" size="xs" class={field.c.required} />{/if}
        </span>
        {#if help}
          <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
        {/if}
      </span>
    </label>
  {:else}
    <label for={id} class={field.c.label}>
      {#if icon}<Icon {icon} {size} />{/if}
      {label}
      {#if required}<Icon icon="i-lu-asterisk" size="xs" class={field.c.required} />{/if}
    </label>
    {@render formItem?.(field.formItemProps, field.cleanErrors)}
    {#if help}
      <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
    {/if}
  {/if}

  <div hidden={!field.error} id={field.ids.messages} aria-live="polite" class={field.c.errors}>
    {#if field.error}
      <p>{field.error}</p>
    {/if}
  </div>
</div>
