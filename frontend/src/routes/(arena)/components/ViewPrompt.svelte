<script lang="ts">
  import { goto } from '$app/navigation'
  import { resolve } from '$app/paths'
  import { page } from '$app/state'
  import { Button, Icon, Tooltip } from '$components/dsfr'
  import Pending from '$components/Pending.svelte'
  import TextPrompt from '$components/TextPrompt.svelte'
  import { getAuthContext } from '$lib/auth.svelte'
  import { getModeInfos, type APIModeAndPromptData } from '$lib/chatService.svelte'
  import { getLocalesContext } from '$lib/global.svelte'
  import { useLocalStorage } from '$lib/helpers/useLocalStorage.svelte'
  import { m } from '$lib/i18n/messages.js'
  import { getModelsContext } from '$lib/models'
  import { withoutInstancePath } from '$lib/routing'
  import type { SuggestionCategory } from '$lib/suggestions'
  import { onMount, tick } from 'svelte'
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

  let prompt = $state('')
  const mode = useLocalStorage<APIModeAndPromptData['mode']>('mode', 'random')
  const modelsSelection = useLocalStorage<string[]>('customModelsSelection', [], (parsed) => {
    if (Array.isArray(parsed) && parsed.every((item) => typeof item === 'string')) {
      return parsed.filter((id) => selectableIds.has(id))
    }
    return []
  })
  let selectedTools = $state<string[]>(['web_search'])
  let submitting = $state(false)

  const disabled = $derived(prompt == '' || !!promptError || loading || submitting)
  const modeInfos = getModeInfos()
  const selectedMode = $derived(modeInfos.find((item) => item.value === mode.value)!)

  // Links can preselect models (?vs=model-a,model-b) and carry the question
  // (?prompt=…): the landing page sends visitors here with the one they typed
  // there. That question goes out at once, as if they had pressed Send: past the
  // terms if they still have to accept them, and the prompt checks as usual.
  onMount(() => {
    const vsParam = page.url.searchParams.get('vs') || null
    const promptParam = page.url.searchParams.get('prompt')?.trim()
    if (vsParam === null && promptParam === undefined) return

    if (vsParam !== null) preselectModels(vsParam)
    if (promptParam) prompt = promptParam

    void (async () => {
      // Drop both from the address bar, so a reload or a shared link does not
      // carry them, and the question does not stay in the browser history.
      const params = new SvelteURLSearchParams(page.url.searchParams)
      params.delete('vs')
      params.delete('prompt')
      const qs = params.toString()
      const path = withoutInstancePath(page.url.pathname)
      // keepFocus: a navigation moves focus back to the page, out of the question.
      await goto(qs ? resolve(`${path}?${qs}`) : resolve(path), {
        replaceState: true,
        keepFocus: true
      })

      if (!promptParam) return
      // In the question, so that closing the terms without accepting them
      // leaves the visitor there, ready to send it themselves.
      promptEl?.focus()
      promptEl?.setSelectionRange(prompt.length, prompt.length)
      await onPromptSubmit()
    })()
  })

  function preselectModels(vsParam: string) {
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

    if (validIds.length > 0) {
      mode.value = 'custom'
      modelsSelection.value = validIds
    } else {
      mode.value = 'random'
      modelsSelection.value = []
    }
  }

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
    // Manual mode can be left empty, e.g. when the saved models were disabled.
    if (mode.value === 'custom' && !modelsSelection.value.length) mode.value = 'random'
    try {
      await onPrompt({
        mode: mode.value,
        custom_models_selection: modelsSelection.value,
        prompt_value: prompt,
        tools: selectedTools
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
          <strong>{selectedMode.title}</strong>
          <Tooltip id="pending-mode-desc" text={selectedMode.description} size="xs" />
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
            bind:mode={mode.value}
            bind:modelsSelection={modelsSelection.value}
            {models}
            disabled={loading}
          />
          <ToolPicker bind:selected={selectedTools} disabled={loading} />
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
