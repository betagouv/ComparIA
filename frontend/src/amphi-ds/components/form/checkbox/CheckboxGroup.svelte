<script lang="ts">
  import { extractFieldsetProps, Fieldset } from '../fieldset'
  import { checkboxClass, type CheckboxGroupProps } from './checkbox'
  import Checkbox from './Checkbox.svelte'

  let {
    value = $bindable(),
    options,
    size = 'md',
    layout = 'form',
    variant = 'neutral',
    ...props_
  }: CheckboxGroupProps = $props()

  const [fieldProps, _props] = $derived(extractFieldsetProps(props_))

  function onToggle(option: string, checked: boolean) {
    value = checked ? [...(value ?? []), option] : (value ?? []).filter((v) => v !== option)
  }
  const c = $derived(checkboxClass({ size, layout, variant }))
  const tiled = $derived(layout !== 'form')
</script>

<Fieldset {...fieldProps} {size} {tiled}>
  {#snippet formItem(itemProps)}
    <ul class={c.container}>
      {#each options as { choice, ...option }, i (choice)}
        <li class={c.item}>
          <Checkbox
            {...itemProps}
            {...option}
            id="{fieldProps.id}-{i}"
            {size}
            {layout}
            {variant}
            value={value?.includes(choice)}
            onchange={(e) => onToggle(choice, e.currentTarget.checked)}
          />
        </li>
      {/each}
    </ul>
  {/snippet}
</Fieldset>
