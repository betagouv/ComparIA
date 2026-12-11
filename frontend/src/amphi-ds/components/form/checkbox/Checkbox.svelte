<script lang="ts">
  import { extractFieldProps, Field } from '../fields'
  import { checkboxClass, type CheckboxProps } from './checkbox'

  let {
    value = $bindable(),
    layout = 'form',
    variant = 'neutral',
    ...props_
  }: CheckboxProps = $props()

  const [fieldProps, props] = $derived(extractFieldProps(props_))
  const c = $derived(checkboxClass({ size: fieldProps.size, layout, variant }))
</script>

<Field {...fieldProps} inner class="inline-flex items-center">
  {#snippet formItem(itemProps)}
    <input {...props} {...itemProps} type="checkbox" bind:checked={value} class="peer sr-only" />
    <span class={c.checker} aria-hidden="true"></span>
  {/snippet}
</Field>
