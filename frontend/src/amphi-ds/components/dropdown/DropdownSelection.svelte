<script lang="ts">
  import CheckboxGroup from '../form/checkbox/CheckboxGroup.svelte'
  import type { DropdownSelectionProps } from './dropdown'
  import Dropdown from './Dropdown.svelte'

  let {
    value = $bindable(),
    id,
    options,
    selectorLabel,
    ...props
  }: DropdownSelectionProps = $props()
</script>

<Dropdown {...props}>
  {#snippet label()}
    {props.label}
    {#if value?.length}
      <span
        class="bg-primary text-white min-w-4 px-1 text-xs inline-block rounded-full text-center"
      >
        {value.length}
      </span>
    {/if}
  {/snippet}

  <CheckboxGroup
    bind:value
    {id}
    {options}
    label={selectorLabel}
    size="sm"
    layout="selector"
    hideLabel
  />
</Dropdown>
