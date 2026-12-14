<script lang="ts">
  import Nav from '../link/Nav.svelte'
  import type { DropdownNavComponentProps } from './dropdown'
  import Dropdown from './Dropdown.svelte'

  let { links, ...props }: DropdownNavComponentProps = $props()
</script>

<Dropdown {...props} closeOnSelect>
  <Nav {links} class="p-1" />
</Dropdown>
