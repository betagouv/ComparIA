<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import type { FormFieldsetProps } from './fields'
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
    tiled = false,
    formItem,
    ...props
  }: FormFieldsetProps = $props()

  const field = useField(() => ({
    kind: 'fieldset',
    id,
    required,
    disabled,
    errors,
    size
  }))
</script>

<fieldset
  {...props}
  {disabled}
  id={field.ids.field}
  aria-labelledby={`${field.ids.legend} ${field.ids.messages}`}
  {hidden}
  class="disabled:(text-grey)"
>
  <!-- gap not working on fieldset -->
  <div class={field.c.container}>
    <legend class={[field.c.label, { 'sr-only': tiled }]} id={field.ids.legend}>
      <span>
        {#if icon}<Icon {icon} {size} />{/if}
        {label}
        {#if required}<Icon icon="i-lu-asterisk" size="xs" class={field.c.required} />{/if}
      </span>
      {#if help}
        <span class={['text-xs', disabled ? 'text-grey-500' : 'text-grey-700']}>{help}</span>
      {/if}
    </legend>

    {@render formItem?.(field.formItemProps, field.cleanErrors)}

    <div
      hidden={!field.error}
      id={field.ids.messages}
      aria-live="polite"
      class={[field.c.errors, { 'sr-only': tiled }]}
    >
      {#if field.error}
        <p>{field.error}</p>
      {/if}
    </div>
  </div>
</fieldset>
