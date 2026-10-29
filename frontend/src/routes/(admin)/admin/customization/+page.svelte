<script lang="ts">
  import { Button, Input } from '$components/dsfr'
  import ColorInput from '$components/form/ColorInput.svelte'
  import FormTranslate from '$components/form/FormTranslate.svelte'
  import { PageLayout } from '$components/layout'
  import { getAuthContext } from '$lib/auth.svelte'
  import { api } from '$lib/fastapi-client'
  import type { AppSettingsPatch, AppSettingsPublic } from '$lib/generated/admin'
  import { getVotesContext } from '$lib/global.svelte'
  import { useToast } from '$lib/helpers/useToast.svelte'
  import { m } from '$lib/i18n/messages'
  import type { Locale } from '$lib/i18n/runtime'
  import { contrastRatio, isHexColor } from '$lib/theme'
  import { onMount } from 'svelte'

  type HomeTexts = Partial<Record<Locale, string>>

  let loading = $state(true)
  let saving = $state(false)
  let uploadingLogo = $state(false)

  let votesObjective = $state('')
  let rankingMinVotes = $state('')
  let rankingMaxRankSpread = $state('')
  let rankingGreyRankSpread = $state('')
  let platformName = $state('')
  let hasCustomLogo = $state(false)
  let primaryColorLight = $state('')
  let primaryColorDark = $state('')
  let secondaryColorLight = $state('')
  let secondaryColorDark = $state('')
  let homepageUrl = $state('')
  // Same limits as HomeText and HomeBanner in app_settings.py: past them the
  // backend refuses the whole save.
  const HOME_TEXT_MAX_LENGTH = 200
  const HOME_BANNER_MAX_LENGTH = 1000
  // Keyed by locale, a locale left empty takes the text of another one.
  let homeTitle = $state<HomeTexts>({})
  let homePromptPlaceholder = $state<HomeTexts>({})
  let homeBanner = $state<HomeTexts>({})
  let loadedHomeTexts: Record<'title' | 'promptPlaceholder' | 'banner', HomeTexts> = {
    title: {},
    promptPlaceholder: {},
    banner: {}
  }
  let loadedValues = $state({
    votesObjective: '',
    rankingMinVotes: '',
    rankingMaxRankSpread: '',
    rankingGreyRankSpread: '',
    platformName: '',
    primaryColorLight: '',
    primaryColorDark: '',
    secondaryColorLight: '',
    secondaryColorDark: '',
    homepageUrl: ''
  })
  let errors = $state<Record<string, string>>({})

  const auth = getAuthContext()
  const logoSrc = $derived(
    hasCustomLogo
      ? api.getPublicUrl('/auth/config/logo', { v: auth.config.logo_version ?? '' })
      : '/orgs/comparia.png'
  )
  const votes = getVotesContext()

  async function load() {
    loading = true
    try {
      const data = await api.request<AppSettingsPublic>('/admin/settings')
      votesObjective = String(data.votes_objective)
      rankingMinVotes = String(data.ranking_min_votes)
      rankingMaxRankSpread = String(data.ranking_max_rank_spread)
      rankingGreyRankSpread = String(data.ranking_grey_rank_spread)
      platformName = data.platform_name
      hasCustomLogo = data.has_custom_logo
      primaryColorLight = data.primary_color_light
      primaryColorDark = data.primary_color_dark
      secondaryColorLight = data.secondary_color_light
      secondaryColorDark = data.secondary_color_dark
      homepageUrl = data.homepage_url ?? ''
      setHomeTexts(data)
      loadedValues = {
        ...currentValues(),
        votesObjective,
        rankingMinVotes,
        rankingMaxRankSpread,
        rankingGreyRankSpread,
        platformName
      }
    } finally {
      loading = false
    }
  }

  onMount(load)

  function setHomeTexts(data: AppSettingsPublic) {
    loadedHomeTexts = {
      title: data.home_title,
      promptPlaceholder: data.home_prompt_placeholder,
      banner: data.home_banner
    }
    homeTitle = { ...data.home_title }
    homePromptPlaceholder = { ...data.home_prompt_placeholder }
    homeBanner = { ...data.home_banner }
  }

  function currentValues() {
    return {
      primaryColorLight,
      primaryColorDark,
      secondaryColorLight,
      secondaryColorDark,
      homepageUrl
    }
  }

  function validate() {
    const nextErrors: Record<string, string> = {}
    const hexError = m['admin.settings.customization.colors.invalid']()
    for (const [field, value] of Object.entries(currentValues()).filter(
      ([field]) => field !== 'homepageUrl'
    )) {
      if (!isHexColor(value)) nextErrors[field] = hexError
    }
    if (!nextErrors.primaryColorLight && contrastRatio(primaryColorLight, '#FFFFFF') < 4.5) {
      nextErrors.primaryColorLight = m['admin.settings.customization.colors.contrastLight']()
    }
    if (!nextErrors.primaryColorDark && contrastRatio(primaryColorDark, '#161616') < 4.5) {
      nextErrors.primaryColorDark = m['admin.settings.customization.colors.contrastDark']()
    }
    if (homepageUrl) {
      try {
        const url = new URL(homepageUrl)
        if (
          url.protocol !== 'https:' ||
          url.username ||
          url.password ||
          /\s/.test(homepageUrl.trim())
        )
          nextErrors.homepageUrl = m['admin.settings.customization.homepageUrl.invalid']()
      } catch {
        nextErrors.homepageUrl = m['admin.settings.customization.homepageUrl.invalid']()
      }
    }
    errors = nextErrors
    return Object.keys(nextErrors).length === 0
  }

  function discardChanges() {
    votesObjective = loadedValues.votesObjective
    rankingMinVotes = loadedValues.rankingMinVotes
    rankingMaxRankSpread = loadedValues.rankingMaxRankSpread
    rankingGreyRankSpread = loadedValues.rankingGreyRankSpread
    platformName = loadedValues.platformName
    primaryColorLight = loadedValues.primaryColorLight
    primaryColorDark = loadedValues.primaryColorDark
    secondaryColorLight = loadedValues.secondaryColorLight
    secondaryColorDark = loadedValues.secondaryColorDark
    homepageUrl = loadedValues.homepageUrl
    homeTitle = { ...loadedHomeTexts.title }
    homePromptPlaceholder = { ...loadedHomeTexts.promptPlaceholder }
    homeBanner = { ...loadedHomeTexts.banner }
    errors = {}
  }

  async function save(e: SubmitEvent) {
    e.preventDefault()
    if (!validate()) return
    saving = true
    try {
      const patch: AppSettingsPatch = {
        votes_objective: Number(votesObjective),
        ranking_min_votes: Number(rankingMinVotes),
        ranking_max_rank_spread: Number(rankingMaxRankSpread),
        ranking_grey_rank_spread: Number(rankingGreyRankSpread),
        platform_name: platformName,
        primary_color_light: primaryColorLight.toUpperCase(),
        primary_color_dark: primaryColorDark.toUpperCase(),
        secondary_color_light: secondaryColorLight.toUpperCase(),
        secondary_color_dark: secondaryColorDark.toUpperCase(),
        homepage_url: homepageUrl || null,
        home_title: $state.snapshot(homeTitle),
        home_prompt_placeholder: $state.snapshot(homePromptPlaceholder),
        home_banner: $state.snapshot(homeBanner)
      }
      const saved = await api.request<AppSettingsPublic>('/admin/settings', {
        method: 'PATCH',
        body: JSON.stringify(patch)
      })
      votesObjective = String(saved.votes_objective)
      votes.objective = saved.votes_objective
      rankingMinVotes = String(saved.ranking_min_votes)
      rankingMaxRankSpread = String(saved.ranking_max_rank_spread)
      rankingGreyRankSpread = String(saved.ranking_grey_rank_spread)
      platformName = saved.platform_name
      primaryColorLight = saved.primary_color_light
      primaryColorDark = saved.primary_color_dark
      secondaryColorLight = saved.secondary_color_light
      secondaryColorDark = saved.secondary_color_dark
      homepageUrl = saved.homepage_url ?? ''
      setHomeTexts(saved)
      loadedValues = {
        ...currentValues(),
        votesObjective,
        rankingMinVotes,
        rankingMaxRankSpread,
        rankingGreyRankSpread,
        platformName
      }
      Object.assign(auth.config, {
        platform_name: saved.platform_name,
        primary_color_light: saved.primary_color_light,
        primary_color_dark: saved.primary_color_dark,
        secondary_color_light: saved.secondary_color_light,
        secondary_color_dark: saved.secondary_color_dark,
        homepage_url: saved.homepage_url,
        home_title: saved.home_title,
        home_prompt_placeholder: saved.home_prompt_placeholder,
        home_banner: saved.home_banner
      })
      useToast(m['admin.settings.saved'](), 4000)
    } catch (err) {
      useToast((err as Error).message, 6000, 'error')
    } finally {
      saving = false
    }
  }

  async function uploadLogo(e: Event) {
    const input = e.currentTarget as HTMLInputElement
    const file = input.files?.[0]
    if (!file) return

    uploadingLogo = true
    try {
      const formData = new FormData()
      formData.append('file', file)
      const updated = await api.request<AppSettingsPublic>('/admin/settings/logo', {
        method: 'PUT',
        body: formData,
        headers: {}
      })
      hasCustomLogo = true
      auth.config.has_custom_logo = true
      auth.config.logo_version = updated.logo_version ?? null
      useToast(m['admin.settings.customization.logo.updated'](), 4000)
    } catch (err) {
      useToast((err as Error).message, 6000, 'error')
    } finally {
      uploadingLogo = false
      input.value = ''
    }
  }

  async function resetLogo() {
    uploadingLogo = true
    try {
      await api.request('/admin/settings/logo', { method: 'DELETE', headers: {} })
      hasCustomLogo = false
      auth.config.has_custom_logo = false
      auth.config.logo_version = null
      useToast(m['admin.settings.customization.logo.resetDone'](), 4000)
    } catch (err) {
      useToast((err as Error).message, 6000, 'error')
    } finally {
      uploadingLogo = false
    }
  }
</script>

<PageLayout
  seoTitle={m['admin.nav.customization']()}
  title={m['admin.nav.customization']()}
  subtitle={m['admin.settings.subtitle']()}
>
  {#if loading}
    <p class="fr-text--sm text-[--text-mention-grey]">{m['admin.settings.loading']()}</p>
  {:else}
    <form onsubmit={save} class="max-w-[720px]">
      <Input
        id="settings-platform-name"
        label={m['admin.settings.customization.platformName']()}
        bind:value={platformName}
        groupClass="mt-4!"
      />

      <Input
        id="settings-homepage-url"
        type="url"
        label={m['admin.settings.customization.homepageUrl.label']()}
        help={m['admin.settings.customization.homepageUrl.hint']()}
        bind:value={homepageUrl}
        error={errors.homepageUrl}
        disabled={saving}
        autocomplete="url"
        placeholder="https://example.gouv.fr"
        groupClass="mt-8!"
      />

      <div class="mt-4!">
        <p class="fr-label mb-2!">{m['admin.settings.customization.logo.label']()}</p>
        <div class="gap-4 flex items-center">
          <img
            src={logoSrc}
            alt=""
            class="bg-white h-[48px] border border-[--border-default-grey]"
          />
          <div class="gap-2 flex flex-col">
            <label class="fr-label">
              <span class="fr-sr-only">{m['admin.settings.customization.logo.chooseFile']()}</span>
              <input
                class="fr-upload"
                type="file"
                accept="image/png,image/jpeg,image/svg+xml,image/webp"
                disabled={uploadingLogo}
                onchange={uploadLogo}
              />
            </label>
            {#if hasCustomLogo}
              <Button
                type="button"
                variant="secondary"
                size="sm"
                text={m['admin.settings.customization.logo.reset']()}
                disabled={uploadingLogo}
                onclick={resetLogo}
              />
            {/if}
          </div>
        </div>
        <p class="fr-hint-text mt-1!">{m['admin.settings.customization.logo.hint']()}</p>
      </div>

      <fieldset class="mt-8! p-0 border-0">
        <legend class="fr-h4">{m['admin.settings.customization.home.title']()}</legend>
        <p class="fr-hint-text mt-0!">{m['admin.settings.customization.home.hint']()}</p>
        <div class="gap-6 flex flex-col">
          <FormTranslate
            id="settings-home-title"
            bind:value={homeTitle}
            subProps={{
              component: 'input',
              type: 'text',
              id: 'input',
              maxlength: HOME_TEXT_MAX_LENGTH,
              label: m['admin.settings.customization.home.titleLabel']()
            }}
          />
          <FormTranslate
            id="settings-home-prompt-placeholder"
            bind:value={homePromptPlaceholder}
            subProps={{
              component: 'input',
              type: 'text',
              id: 'input',
              maxlength: HOME_TEXT_MAX_LENGTH,
              label: m['admin.settings.customization.home.promptPlaceholderLabel']()
            }}
          />
          <FormTranslate
            id="settings-home-banner"
            bind:value={homeBanner}
            subProps={{
              component: 'textarea',
              id: 'input',
              rows: 4,
              maxlength: HOME_BANNER_MAX_LENGTH,
              label: m['admin.settings.customization.home.bannerLabel'](),
              help: m['admin.settings.customization.home.bannerHint']()
            }}
          />
        </div>
      </fieldset>

      <fieldset class="mt-8! p-0 border-0">
        <legend class="fr-h4">{m['admin.settings.customization.colors.title']()}</legend>
        <p class="fr-hint-text mt-0!">{m['admin.settings.customization.colors.hint']()}</p>
        <div class="gap-x-6 gap-y-4 md:grid-cols-2 grid">
          <ColorInput
            id="settings-primary-color-light"
            label={m['admin.settings.customization.colors.primaryLight']()}
            hint={m['admin.settings.customization.colors.fieldHint']()}
            bind:value={primaryColorLight}
            error={errors.primaryColorLight}
            disabled={saving}
          />
          <ColorInput
            id="settings-primary-color-dark"
            label={m['admin.settings.customization.colors.primaryDark']()}
            hint={m['admin.settings.customization.colors.fieldHint']()}
            bind:value={primaryColorDark}
            error={errors.primaryColorDark}
            disabled={saving}
          />
          <ColorInput
            id="settings-secondary-color-light"
            label={m['admin.settings.customization.colors.secondaryLight']()}
            hint={m['admin.settings.customization.colors.fieldHint']()}
            bind:value={secondaryColorLight}
            error={errors.secondaryColorLight}
            disabled={saving}
          />
          <ColorInput
            id="settings-secondary-color-dark"
            label={m['admin.settings.customization.colors.secondaryDark']()}
            hint={m['admin.settings.customization.colors.fieldHint']()}
            bind:value={secondaryColorDark}
            error={errors.secondaryColorDark}
            disabled={saving}
          />
        </div>
      </fieldset>

      <Input
        id="settings-votes-objective"
        type="number"
        min="0"
        label={m['admin.settings.customization.votesObjective']()}
        bind:value={votesObjective}
        groupClass="mt-4!"
      />
      <fieldset class="mt-8! p-0 border-0">
        <legend class="fr-h4">{m['admin.settings.customization.ranking.title']()}</legend>
        <Input
          id="settings-ranking-min-votes"
          type="number"
          min="0"
          required
          label={m['admin.settings.customization.ranking.minVotes']()}
          help={m['admin.settings.customization.ranking.minVotesHelp']()}
          bind:value={rankingMinVotes}
        />
        <Input
          id="settings-ranking-max-rank-spread"
          type="number"
          min="0"
          required
          label={m['admin.settings.customization.ranking.maxRankSpread']()}
          help={m['admin.settings.customization.ranking.maxRankSpreadHelp']()}
          bind:value={rankingMaxRankSpread}
        />
        <Input
          id="settings-ranking-grey-rank-spread"
          type="number"
          min="0"
          required
          label={m['admin.settings.customization.ranking.greyRankSpread']()}
          help={m['admin.settings.customization.ranking.greyRankSpreadHelp']()}
          bind:value={rankingGreyRankSpread}
        />
      </fieldset>
      <div class="gap-3 mt-4! flex flex-wrap">
        <Button
          type="submit"
          text={saving ? m['admin.settings.saving']() : m['admin.settings.save']()}
          disabled={saving}
        />
        <Button
          type="button"
          variant="secondary"
          text={m['admin.settings.customization.discard']()}
          disabled={saving}
          onclick={discardChanges}
        />
      </div>
    </form>
  {/if}
</PageLayout>
