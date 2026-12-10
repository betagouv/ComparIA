<script lang="ts">
  import Field from '../field/Field.svelte'
  import { extractFieldsetProps, Fieldset } from '../fieldset'
  import { radioClass, type RadioGroupProps } from './radio'

  let {
    value = $bindable(),
    options,
    size = 'md',
    tiled = false,
    ...props_
  }: RadioGroupProps = $props()

  const [fieldProps, _props] = $derived(extractFieldsetProps(props_))
  const c = $derived(radioClass({ size, tiled }))
</script>

<Fieldset {...fieldProps} {tiled}>
  {#snippet formItem(itemProps)}
    <ul>
      {#each options as { choice, ...option }, i (choice)}
        <li class={c.container}>
          <Field {...itemProps} {...option} {size} inner class="inline-flex items-center">
            {#snippet formItem(itemOptionProps)}
              <input
                {...itemOptionProps}
                id="{itemOptionProps.id}-{i}"
                name={itemProps.id}
                type="radio"
                value={choice}
                checked={choice === value}
                bind:group={value}
                class="peer sr-only"
              />
              {#if !tiled}
                <span class={c.icon} aria-hidden="true"></span>
              {/if}
            {/snippet}
          </Field>
        </li>
      {/each}
    </ul>
  {/snippet}
</Fieldset>
