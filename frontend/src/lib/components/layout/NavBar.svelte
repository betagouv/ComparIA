<script module lang="ts">
  export type NavLink = {
    label: string
    icon: string
    isCurrent?: (href: string) => boolean
  } & LinkProps
</script>

<script lang="ts">
  import { asset, resolve } from '$app/paths'
  import { page } from '$app/state'
  import { Button, Icon, Link } from '$components/dsfr'
  import type { LinkProps } from '$components/dsfr/Link.svelte'
  import SurveyModal from '$components/SurveyModal.svelte'
  import { getAuthContext, logout } from '$lib/auth.svelte'
  import { getPlatformName } from '$lib/authContext.svelte'
  import { getComparisonsContext } from '$lib/chatService.svelte'
  import { api } from '$lib/fastapi-client'
  import { m } from '$lib/i18n/messages'
  import { validExternalUrl } from '$lib/routing'
  import { getSurveyContext } from '$lib/survey.svelte'
  import type { HTMLAnchorAttributes } from 'svelte/elements'
  import { History, LanguageSelector, LegalMenu, VoteGauge } from '.'

  const { navLinks, isAdmin = false }: { navLinks: NavLink[]; isAdmin?: boolean } = $props()

  const auth = getAuthContext()
  const survey = getSurveyContext()
  const platformName = getPlatformName()
  const comparisons = getComparisonsContext()
  let expanded = $state(true)
  const homepageLinkProps = $derived.by(() => {
    const externalUrl = validExternalUrl(auth.config.homepage_url)
    return externalUrl ? { href: externalUrl, rel: 'external' as const } : { href: resolve('/') }
  })

  const connectionBtnProps = $derived(
    auth.user
      ? {
          text: m['auth.settings.logout'](),
          icon: 'i-ri-logout-box-r-line',
          onclick: () => logout(auth, comparisons)
        }
      : {
          text: m['auth.discussions.signIn'](),
          icon: 'i-ri-login-box-line',
          'aria-controls': 'fr-modal-signin',
          'data-fr-opened': 'false'
        }
  )
</script>

{#snippet renderLink({
  href,
  icon,
  label,
  isCurrent,
  class: linkClass,
  ...props
}: NavLink & HTMLAnchorAttributes)}
  {@const current = isCurrent ? isCurrent(href!) : page.url.pathname === href}
  <Link
    {href}
    {...props}
    aria-current={current ? 'page' : undefined}
    class={[
      linkClass,
      current &&
        'bg-very-light-primary! text-primary! font-bold! border-primary ps-3! -ms-1 border-s-4'
    ]}
  >
    <span class={['gap-2 flex items-center', { 'lg:w-full lg:justify-center': !expanded }]}>
      <Icon {icon} block size={expanded ? 'sm' : 'md'} />
      <span class={{ 'lg:sr-only': !expanded }}>{label}</span>
    </span>
  </Link>
{/snippet}

{#snippet logo()}
  <div
    class={[
      'fr-enlarge-link gap-2 p-2 rounded-sm flex max-w-fit items-center',
      { 'lg:sr-only': !expanded }
    ]}
  >
    <img
      src={auth.config?.has_custom_logo
        ? api.getPublicUrl('/auth/config/logo', { v: auth.config.logo_version ?? '' })
        : asset('/orgs/comparia.png')}
      aria-hidden="true"
      alt=""
      class="h-[35px]"
    />
    <a
      {...homepageLinkProps}
      title={m['header.homeTitle']({ platformName })}
      class="platform-name font-bold text-lg text-[--text-title-grey]"
    >
      {platformName}
    </a>
  </div>
{/snippet}

{#snippet surveyCard()}
  {#if survey.showSurveyCard}
    <div class="cg-border mx-3 mt-3 p-3 gap-1 rounded-lg flex flex-col">
      <div class="gap-1 flex items-center">
        <Icon icon="i-ri-survey-line" size="sm" block class="text-[--yellow-moutarde-850-200]" />
        <p class="font-bold text-[14px]!">
          {m['survey.card.title']({ platformName })}
        </p>
      </div>
      <p class="text-xs! text-grey">
        {m['survey.card.desc']()}
        <br />
        <em class="mt-1 inline-block">{m['survey.card.optional']()}</em>
      </p>
      <Link
        href="#"
        size="xs"
        data-fr-opened="false"
        aria-controls="fr-modal-survey"
        class="text-dark-grey! mb-1 underline!"
        text={m['survey.card.cta']({ count: survey.unansweredQuestions.length })}
      />
    </div>
  {/if}
{/snippet}

{#snippet account()}
  {@const { icon: connectionIcon, text: connectionText, ...connectionProps } = connectionBtnProps}
  <div class="py-2 flex flex-col">
    {@render renderLink({
      href: resolve('/settings'),
      label: m['seo.titles.settings'](),
      icon: 'i-ri-settings-4-line',
      class: 'text-sm! text-black! fr-sidemenu__link font-normal! before:content-none!'
    })}

    <button
      type="button"
      {...connectionProps}
      class={[
        'text-sm! text-black! fr-sidemenu__link font-normal! py-2! gap-2 flex w-full! before:content-none!',
        { 'lg:justify-center': !expanded }
      ]}
    >
      <Icon
        aria-label={auth.user ? connectionText : undefined}
        icon={connectionIcon}
        block
        size={expanded ? 'sm' : 'md'}
      />
      <span
        class={{
          'lg:sr-only': !expanded,
          'text-grey [overflow-wrap:anywhere]': !!auth.user
        }}
      >
        {auth.user ? auth.user.email : connectionText}
      </span>
    </button>
  </div>
{/snippet}

{#snippet footer(mode: 'desktop' | 'mobile' = 'desktop')}
  <div class="gap-2 flex flex-col">
    <VoteGauge id="vote-gauge-{mode}" class={{ 'lg:hidden': !expanded }} />

    <div class="gap-2 flex items-center">
      <div class="min-w-0 flex-1">
        <LegalMenu
          id="legal-menu-{mode}"
          {expanded}
          modalId={mode === 'mobile' ? 'fr-modal-menu' : undefined}
        />
      </div>
      <LanguageSelector id="translate-{mode}" class={{ 'lg:hidden': !expanded }} />
    </div>
  </div>
{/snippet}

<header
  id="main-header"
  class={[
    'fr-header lg:sticky lg:top-0 lg:h-[100dvh] lg:min-h-[100dvh]! lg:max-h-[100dvh] shadow-md lg:shadow-none! lg:bg-very-light-primary! lg:b-e-[--grey-925-125] lg:b-e-1 lg:max-w-[250px] lg:min-h-full! flex flex-col filter-none!',
    expanded ? 'lg:max-w-[250px]' : 'lg:max-w-[60px]'
  ]}
>
  <div class={['p-2 flex items-center', expanded ? 'justify-between' : 'justify-center']}>
    {@render logo()}

    <Button
      variant="tertiary-no-outline"
      size="sm"
      class="px-2! lg:block! hidden!"
      aria-label={m[expanded ? 'actions.reduceMenu' : 'actions.expandMenu']()}
      aria-expanded={expanded}
      onclick={() => (expanded = !expanded)}
    >
      <Icon
        icon={expanded ? 'i-ri-layout-left-2-line' : 'i-ri-layout-left-line'}
        class="text-grey"
        size="sm"
        block
        aria-hidden="true"
      />
    </Button>

    <div class="fr-header__navbar mt-0! self-auto!">
      <button
        class="fr-btn fr-btn--menu -ms-1! me-3!"
        data-fr-opened="false"
        aria-controls="fr-modal-menu"
        aria-haspopup="menu"
        title={m['header.menu']()}
      >
        {m['header.menu']()}
      </button>
    </div>
  </div>

  <div class="lg:flex min-h-0 hidden flex-auto flex-col">
    <nav class="py-4 pb-8" aria-label={m['a11y.mainNav']()}>
      <ul class="fr-sidemenu__list">
        {#each navLinks as link (link.href)}
          <li class="fr-sidemenu__item">
            {@render renderLink({
              ...link,
              class:
                'text-sm! text-black! fr-sidemenu__link font-normal! py-2! before:content-none!'
            })}
          </li>
        {/each}
      </ul>
    </nav>

    {#if !isAdmin}
      <History {expanded} />
    {/if}

    <div class="mt-auto">
      {#if !isAdmin}
        {@render surveyCard()}
      {/if}
      {@render account()}
      <div class="b-t-[--grey-925-125] b-t-1 px-4 py-5">
        {@render footer()}
      </div>
    </div>
  </div>

  <dialog
    aria-label={m['a11y.mobileMenu']()}
    id="fr-modal-menu"
    class="fr-modal fr-header__menu lg:hidden!"
  >
    <div class="fr-container p-0! gap-4 flex flex-col">
      <div class="p-2 flex items-center justify-between border-b border-[--grey-925-125]">
        {@render logo()}
        <Button
          variant="tertiary-no-outline"
          text={m['words.close']()}
          title={m['closeModal']()}
          aria-controls="fr-modal-menu"
          class="fr-btn--close"
        />
      </div>

      <nav class="fr-nav border-b border-[--grey-925-125]" aria-label={m['a11y.mobileNav']()}>
        <ul class="fr-nav__list fr-container">
          {#each navLinks as link (link.href)}
            <li class="fr-nav__item">
              {@render renderLink({
                ...link,
                class: 'fr-nav__link text-black! font-normal! before:content-none!',
                'data-fr-js-modal-button': 'true',
                'aria-controls': 'fr-modal-menu'
              })}
            </li>
          {/each}
        </ul>
      </nav>

      {#if !isAdmin}
        <History mode="mobile" expanded={true} />
      {/if}

      <div class="mt-auto">
        {#if !isAdmin}
          {@render surveyCard()}
        {/if}
        {@render account()}
        <div class="bottom-0 pb-5 p-4 bg-white sticky border-t border-[--grey-925-125]">
          {@render footer('mobile')}
        </div>
      </div>
    </div>
  </dialog>
</header>

<SurveyModal />
