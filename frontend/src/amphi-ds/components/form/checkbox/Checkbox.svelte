<script lang="ts">
  import { extractFieldProps, Field } from '../field'
  import { checkboxClass, type CheckboxProps } from './checkbox'

  let { value = $bindable(), ...props_ }: CheckboxProps = $props()

  const [fieldProps, props] = $derived(extractFieldProps(props_))
  const c = $derived(checkboxClass({ size: fieldProps.size }))
</script>

<Field {...fieldProps} inner>
  {#snippet formItem(itemProps)}
    <input {...props} {...itemProps} type="checkbox" bind:checked={value} class="peer sr-only" />
    <span class={c.icon} aria-hidden="true"></span>
  {/snippet}
</Field>
