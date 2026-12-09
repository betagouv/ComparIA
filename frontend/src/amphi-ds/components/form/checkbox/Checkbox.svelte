<script lang="ts">
  import Field from '../field/Field.svelte'
  import { checkboxClass, type CheckboxProps } from './checkbox'

  let {
    id,
    value = $bindable(),
    label,
    icon,
    size = 'md',
    help,
    errors,
    required,
    disabled,
    hidden,
    ...props
  }: CheckboxProps = $props()

  const c = $derived(checkboxClass({ size }))
</script>

<Field {id} {label} {icon} {size} {help} {errors} {required} {disabled} {hidden} inner>
  {#snippet formItem(itemProps)}
    <input {...props} {...itemProps} type="checkbox" bind:checked={value} class="peer sr-only" />
    <span class={c.icon} aria-hidden="true"></span>
  {/snippet}
</Field>
