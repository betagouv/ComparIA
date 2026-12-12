<script lang="ts">
  import { type DropdownSelectProps, Dropdown } from '.'
  import RadioGroup from '../form/radio/RadioGroup.svelte'

  let { value = $bindable(), id, options, selectorLabel, ...props }: DropdownSelectProps = $props()
</script>

<Dropdown {...props} disabledNavigation>
  <RadioGroup
    bind:value
    {id}
    {options}
    label={selectorLabel}
    size="sm"
    layout="selector"
    hideLabel
  />
</Dropdown>
