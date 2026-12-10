<script lang="ts">
  import { goto } from '$app/navigation'
  import { resolve } from '$app/paths'
  import { page } from '$app/state'
  import { Button, Icon, Tooltip } from '$components/dsfr'
  import Pending from '$components/Pending.svelte'
  import TextPrompt from '$components/TextPrompt.svelte'
  import { getAuthContext } from '$lib/auth.svelte'
  import type { APIModeAndPromptData } from '$lib/chatService.svelte'
  import { getLocalesContext } from '$lib/global.svelte'
  import { useLocalStorage } from '$lib/helpers/useLocalStorage.svelte'
  import { m } from '$lib/i18n/messages.js'
  import { getModelsContext } from '$lib/models'
  import {
    getSelectionModesContext,
    keepAllowedTools,
    keepPickable
  } from '$lib/selectionModes.svelte'
  import type { SuggestionCategory } from '$lib/suggestions'
  import { onMount, tick, untrack } from 'svelte'
  import { SvelteURLSearchParams } from 'svelte/reactivity'
  import GuidedPromptSuggestions from './GuidedPromptSuggestions.svelte'
  import MessageUser from './MessageUser.svelte'
  import ModelSelector from './ModelSelector.svelte'
  import ToolPicker from './ToolPicker.svelte'

  let {
    onPrompt,
    promptError,
    loading,
    suggestions
  }: {
    onPrompt: (args: APIModeAndPromptData) => void | Promise<void>
    promptError?: string
    loading: boolean
    suggestions: SuggestionCategory[]
  } = $props()

  let promptEl = $state<HTMLTextAreaElement>()

  const authConfig = getAuthContext().config
  const locales = getLocalesContext()
  // Only the visitor's own language: the built-in wording reads better than an
  // admin's text in another language.
  const homeTitle = authConfig.home_title[locales.current] || m['arenaHome.title']()
  const homePromptPlaceholder =
    authConfig.home_prompt_placeholder[locales.current] || m['arenaHome.prompt.placeholder']()

  const models = getModelsContext().models.filter((model) => model.status === 'enabled')

  // Models an admin locked out of custom mode still come up at random.
  const selectableIds = new Set(
    models.filter((llm) => llm.custom_selectable !== false).map((llm) => llm.id)
  )

  const selectionModes = getSelectionModesContext()
  const selectedMode = $derived(selectionModes.current)

  let prompt = $state('')
  const modelsSelection = useLocalStorage<string[]>('customModelsSelection', [], (parsed) => {
    if (Array.isArray(parsed) && parsed.every((item) => typeof item === 'string')) {
      return parsed.filter((id) => selectableIds.has(id))
    }
    return []
  })
  let selectedTools = $state<string[]>(['web_search'])
  let submitting = $state(false)

  // On a mode change, drop the models and tools the new mode does not allow.
  $effect.pre(() => {
    const current = selectedMode
    untrack(() => {
      const models = keepPickable(modelsSelection.value, current)
      if (models.length !== modelsSelection.value.length) modelsSelection.value = models
      // A forced mode shows its own tools; they never become the visitor's pick.
      if (current.tools_policy !== 'forced') {
        selectedTools = keepAllowedTools(selectedTools, current)
      }
    })
  })

  const disabled = $derived(prompt == '' || !!promptError || loading || submitting)

  onMount(() => {
    const vsParam = page.url.searchParams.get('vs')
    if (!vsParam) return

    const humanIdToModel = new Map(
      models.filter((llm) => selectableIds.has(llm.id)).map((llm) => [llm.human_id, llm.id!])
    )
    const validIds = [
      ...new Set(
        vsParam
          .split(',')
          .map((slug) => slug.trim())
          .map((slug) => humanIdToModel.get(slug))
          .filter((id): id is string => !!id)
      )
    ].slice(0, 2)

    // The current mode if it lets the visitor pick these, else the first that does.
    const fits = (candidate: typeof selectedMode) =>
      candidate.visitor_picks >= validIds.length &&
      validIds.every((id) => candidate.llm_ids?.includes(id))
    const target = validIds.length ? [selectedMode, ...selectionModes.modes].find(fits) : undefined

    if (target) {
      selectionModes.select(target.key)
      modelsSelection.value = validIds
    } else {
      modelsSelection.value = []
    }

    const params = new SvelteURLSearchParams(page.url.searchParams)
    params.delete('vs')
    const qs = params.toString()
    goto(qs ? resolve(`${page.url.pathname}?${qs}`) : page.url.pathname, { replaceState: true })
  })

  function selectPartialText(start?: number, end?: number): void {
    if (promptEl) {
      promptEl.focus()
      if (start !== undefined && end !== undefined) {
        promptEl.setSelectionRange(start, end)
        console.log(`[Textbox] Text selected from ${start} to ${end}`)
      } else {
        promptEl.select()
        console.log('[Textbox] All text selected')
      }
    } else {
      console.error("[Textbox] Element 'el' not found for selection.")
    }
  }

  async function onPromptSubmit() {
    if (loading || submitting) return

    submitting = true
    try {
      await onPrompt({
        mode: selectionModes.currentKey,
        custom_models_selection: keepPickable(modelsSelection.value, selectedMode),
        prompt_value: prompt,
        tools: keepAllowedTools(selectedTools, selectedMode)
      })
    } finally {
      submitting = false
    }
  }

  function handlePromptSelected(
    text: string,
    selectionStart?: number,
    selectionEnd?: number
  ): void {
    prompt = text
    console.log(
      `[Index] handlePromptSelected: Received promptselected. Text: "${prompt}", Start: ${selectionStart}, End: ${selectionEnd}`
    )
    if (promptEl && selectionStart !== undefined && selectionEnd !== undefined) {
      const performSelection = () => {
        if (selectPartialText && typeof selectPartialText === 'function') {
          console.log(
            `[Index] Performing selection. Start: ${selectionStart}, End: ${selectionEnd}`
          )
          selectPartialText(selectionStart, selectionEnd)
        } else {
          console.warn(
            `[Index] Textbox element or selectPartialText method not available when trying to perform selection.`
          )
        }
      }

      // Select after Svelte tick and browser paint
      tick().then(() => {
        requestAnimationFrame(() => {
          performSelection()
        })
      })
    } else {
      // No valid selection range provided
      console.log(
        '[Index] handlePromptSelected: No specific selection range provided, or promptEl not ready. No text will be selected.',
        { text, selectionStart, selectionEnd }
      )
    }
  }
</script>

<!-- Present before loading starts so assistive technology announces the state change. -->
<p role="status" class="sr-only">{loading ? m['chatbot.loading']() : ''}</p>

{#if loading}
  <div id="prompt-area" class="fr-container px-4 py-2 md:px-6 md:py-5">
    <div class="gap-2 md:gap-5 flex flex-col">
      <div class="md:flex">
        <div
          class="cg-border md:me-3 rounded-lg! bg-white py-1 text-sm mb-3 md:mb-0 px-10 md:py-3 min-w-fit self-start border-dashed! text-center"
        >
          <Icon icon={selectedMode.icon} size="sm" class="text-primary" />
          <strong>{selectedMode.label}</strong>
          {#if selectedMode.description}
            <Tooltip id="pending-mode-desc" text={selectedMode.description} size="xs" />
          {/if}
        </div>

        <MessageUser id="pending-user-message" message={{ content: prompt }} />
      </div>

      <Pending message={m['chatbot.loading']()} class="m-auto" aria-hidden="true" />
    </div>
  </div>
{:else}
  <div id="prompt-area" class="fr-container py-10 md:py-24 my-auto">
    <div class="fr-col-xl-8 m-auto">
      <h2 class="fr-h4 mb-0! text-center">
        {homeTitle}
      </h2>
      <div class="gap-3 py-10 md:grid-flow-row-dense md:grid-cols-6 grid">
        <div class="md:order-none md:col-span-full order-1">
          <TextPrompt
            id="initial-prompt"
            bind:el={promptEl}
            bind:value={prompt}
            label={m['arenaHome.prompt.label']()}
            placeholder={homePromptPlaceholder}
            bind:error={promptError}
            disabled={loading}
            submitDisabled={disabled}
            hideLabel
            rows={4}
            onSubmit={() => onPromptSubmit()}
          />
        </div>

        <div class="gap-3 md:col-span-5 md:flex-row flex flex-col">
          <ModelSelector
            bind:mode={() => selectedMode.key, (key) => selectionModes.select(key)}
            bind:modelsSelection={modelsSelection.value}
            modes={selectionModes.modes}
            {models}
            disabled={loading}
          />
          {#if selectedMode.tools_policy !== 'none'}
            <ToolPicker
              keys={selectedMode.tool_keys}
              bind:selected={
                () => keepAllowedTools(selectedTools, selectedMode),
                (keys) => (selectedTools = keys)
              }
              locked={selectedMode.tools_policy === 'forced'}
              disabled={loading}
            />
          {/if}
        </div>

        <Button
          type="submit"
          text={m['words.send']()}
          {disabled}
          class="md:w-auto! md:order-none order-2 h-full w-full! min-w-[130px] place-self-end"
          onclick={() => onPromptSubmit()}
        />
      </div>

      <GuidedPromptSuggestions {suggestions} onPromptSelected={handlePromptSelected} />
    </div>
  </div>
{/if}
