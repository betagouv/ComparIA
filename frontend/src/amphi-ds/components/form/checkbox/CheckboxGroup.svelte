<script lang="ts">
  import Fieldset from '../fieldset/Fieldset.svelte'
  import { type CheckboxGroupProps } from './checkbox'
  import Checkbox from './Checkbox.svelte'

  let { value = $bindable(), options, size = 'md', ...props }: CheckboxGroupProps = $props()

  function onToggle(option: string, checked: boolean) {
    value = checked ? [...(value ?? []), option] : (value ?? []).filter((v) => v !== option)
  }
</script>

<Fieldset {...props}>
  {#snippet formItem(itemProps)}
    {#each options as { choice, ...option }, i (choice)}
      <Checkbox
        {...itemProps}
        {...option}
        id="{props.id}-{i}"
        {size}
        value={value?.includes(choice)}
        onchange={(e) => onToggle(choice, e.currentTarget.checked)}
      />
    {/each}
  {/snippet}
</Fieldset>
