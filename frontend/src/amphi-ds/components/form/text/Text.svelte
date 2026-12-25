<script lang="ts">
  import Icon from '../../icon/Icon.svelte'
  import { extractFieldProps, Field } from '../fields'
  import { TEXT_ICONS, textClass, type TextProps } from './text'

  let {
    value = $bindable(),
    errors = $bindable(),
    size = 'md',
    type = 'text',
    ...props_
  }: TextProps = $props()

  const [fieldProps, props] = $derived(extractFieldProps(props_))
  const c = $derived(textClass({ size }))
  const icon = $derived(TEXT_ICONS[type])
</script>

<Field {...fieldProps} {size} bind:errors>
  {#snippet formItem(itemProps, cleanErrors)}
    <div class={c.container}>
      {#if type === 'textarea'}
        <textarea {...props} {...itemProps} bind:value class={c.elem} style="resize: none;"
        ></textarea>
      {:else}
        {#if icon}<Icon {icon} {size} class="text-grey-700" />{/if}
        <input
          {...props}
          {...itemProps}
          {type}
          bind:value
          onchange={() => cleanErrors()}
          class={c.elem}
        />
        {#if itemProps['aria-invalid']}
          <Icon icon="i-lu-circle-exclamation-point" {size} class="text-red" />
        {/if}
      {/if}
    </div>
  {/snippet}
</Field>
