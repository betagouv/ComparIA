<script lang="ts">
  import { onMount } from 'svelte'
  import { m } from '../../utils/i18n'
  import DropdownSelect from '../dropdown/DropdownSelect.svelte'
  import type { Option } from '../form/formItems'

  type Theme = 'light' | 'dark' | 'system'
  let theme: Theme = $state('system')
  const options = [
    { label: m['components.theme.options.light'](), choice: 'light', icon: 'i-lu-sun' },
    { label: m['components.theme.options.dark'](), choice: 'dark', icon: 'i-lu-moon' },
    {
      label: m['components.theme.options.system'](),
      help: m['components.theme.options.systemSub'](),
      choice: 'system',
      icon: 'i-lu-sun-moon'
    }
  ] satisfies (Option & { choice: Theme })[]
  const currentLabel = $derived(options.find((opt) => opt.choice === theme)!.label)

  onMount(() => {
    const classList = document.documentElement.classList
    if (classList.contains('light')) theme = 'light'
    else if (classList.contains('dark')) theme = 'dark'
    else theme = 'system'
  })

  $effect(() => {
    document.documentElement.classList.remove('dark', 'light', 'system')
    document.documentElement.classList.add(theme)
  })
</script>

<DropdownSelect
  id="theme-selector"
  bind:value={theme}
  {options}
  label={currentLabel}
  selectorLabel={m['components.theme.legend']()}
  icon="i-lu-sun-moon"
/>
