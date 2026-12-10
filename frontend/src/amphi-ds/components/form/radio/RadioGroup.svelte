<script lang="ts">
  import Field from '../field/Field.svelte'
  import { extractFieldsetProps, Fieldset } from '../fieldset'
  import { radioClass, type RadioGroupProps } from './radio'

  let { value = $bindable(), options, size = 'md', ...props_ }: RadioGroupProps = $props()

  const [fieldProps, _props] = $derived(extractFieldsetProps(props_))
  const c = $derived(radioClass({ size }))
</script>

<Fieldset {...fieldProps}>
  {#snippet formItem(itemProps)}
    {#each options as { choice, ...option }, i (choice)}
      <Field {...itemProps} {...option} {size} inner>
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
          <span class={c.icon} aria-hidden="true"></span>
        {/snippet}
      </Field>
    {/each}
  {/snippet}
</Fieldset>
