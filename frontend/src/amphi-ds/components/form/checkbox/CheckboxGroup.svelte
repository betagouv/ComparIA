<script lang="ts">
  import { extractFieldsetProps, Fieldset } from '../fieldset'
  import { type CheckboxGroupProps } from './checkbox'
  import Checkbox from './Checkbox.svelte'

  let {
    value = $bindable(),
    options,
    size = 'md',
    tiled = false,
    ...props_
  }: CheckboxGroupProps = $props()

  const [fieldProps, _props] = $derived(extractFieldsetProps(props_))

  function onToggle(option: string, checked: boolean) {
    value = checked ? [...(value ?? []), option] : (value ?? []).filter((v) => v !== option)
  }
</script>

<Fieldset {...fieldProps} {size} {tiled}>
  {#snippet formItem(itemProps)}
    <ul>
      {#each options as { choice, ...option }, i (choice)}
        <li class={{ 'ads-checkbox-tiled': tiled }}>
          <Checkbox
            {...itemProps}
            {...option}
            id="{fieldProps.id}-{i}"
            {size}
            value={value?.includes(choice)}
            onchange={(e) => onToggle(choice, e.currentTarget.checked)}
          />
        </li>
      {/each}
    </ul>
  {/snippet}
</Fieldset>
