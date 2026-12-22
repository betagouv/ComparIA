<script lang="ts">
  import { browser } from '$app/environment'
  import { goto } from '$app/navigation'
  import { resolve } from '$app/paths'
  import { page } from '$app/state'
  import CookieBannerHost from '$components/CookieBannerHost.svelte'
  import Toaster from '$components/Toaster.svelte'
  import { env } from '$env/dynamic/public'
  import { setAuthContext } from '$lib/auth.svelte'
  import { getPlatformName } from '$lib/authContext.svelte'
  import {
    TOTP_SETUP_PATH,
    UnansweredQuestionsError,
    UnauthorizedError,
    isTotpSetupRequired
  } from '$lib/fastapi-client'
  import { createFontCss } from '$lib/fonts'
  import { setVotesContext } from '$lib/global.svelte'
  import { useToast } from '$lib/helpers/useToast.svelte'
  import { provideLegalLinksContext } from '$lib/informational-pages.svelte'
  import { followMeasurementConsent } from '$lib/matomo'
  import { setModelsContext } from '$lib/models'
  import { withoutInstancePath } from '$lib/routing'
  import { setCohortContext } from '$lib/stores/cohortStore.svelte'
  import { provideCookieConsentContext } from '$lib/stores/cookieConsent.svelte'
  import { provideSurveyContext } from '$lib/survey.svelte'
  import { createBrandThemeStyle } from '$lib/theme'
  import { onMount } from 'svelte'
  import { SvelteURLSearchParams } from 'svelte/reactivity'
  import 'uno.css'
  import '../css/app.css'
  import type { LayoutProps } from './$types'

  if (browser) {
    import('$lib/dsfr')
  }

  let { children, data }: LayoutProps = $props()
  // svelte-ignore state_referenced_locally
  const auth = setAuthContext(data.auth)
  let brandThemeStyle = $derived(createBrandThemeStyle(auth.config))
  // The back office keeps Marianne whatever font the arena uses.
  let fontStyle = $derived(
    page.route.id?.startsWith('/(admin)')
      ? ''
      : `<style id="instance-fonts">${createFontCss(auth.config)}</style>`
  )

  // Before the survey context, which reads the cohort to leave pix visitors out.
  setCohortContext()
  const survey = provideSurveyContext(() => data.survey)

  const cookieConsent = provideCookieConsentContext({
    enabled: () => data.cookieBannerEnabled,
    measured: () => data.measurement !== null,
    hasText: () => data.cookieBanner !== null
  })

  if (env.PUBLIC_GIT_COMMIT) console.log(`Git commit: ${env.PUBLIC_GIT_COMMIT}`)

  onMount(() => {
    cookieConsent.load()
    const stopFollowingConsent = followMeasurementConsent(cookieConsent)

    // Remove locale param to avoid locale changes override problems
    const params = new SvelteURLSearchParams(page.url.searchParams)
    if (params.get('locale')) {
      params.delete('locale')
      goto(resolve(`${withoutInstancePath(page.url.pathname)}?${params}${page.url.hash}`))
    }

    return stopFollowingConsent
  })

  // svelte-ignore state_referenced_locally
  setVotesContext(data.votes)
  provideLegalLinksContext(() => data.informationalPagesLinks)
  // svelte-ignore state_referenced_locally
  setModelsContext(data.data, getPlatformName())

  function handleError(_event: PromiseRejectionEvent) {
    if (_event.reason instanceof UnansweredQuestionsError) {
      survey.showRequiredSurvey = true
      return
    }
    // FIXME display error page on some error? display custom text in toast?
    useToast('Unexpected error', 10000, 'error')
    if (isTotpSetupRequired(_event.reason)) {
      goto(resolve(TOTP_SETUP_PATH))
    } else if (_event.reason instanceof UnauthorizedError) {
      goto(resolve('/login'))
    }
  }
</script>

<svelte:head>
  {@html brandThemeStyle}
  {@html fontStyle}
</svelte:head>

<svelte:window on:unhandledrejection={handleError} />

<!-- The arena layout renders it after its skip link. -->
{#if !page.route.id?.startsWith('/(arena)') || page.error}
  <CookieBannerHost />
{/if}

<Toaster />

{@render children()}

<div id="modals"></div>
<div id="tooltips"></div>
