import hashlib

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel

from backend.settings.informational_legal import (
    InformationalLegalPageContent,
    InformationalLegalPageLinks,
    LegalPageKey,
    get_informational_legal_page_content,
    get_informational_legal_pages_links,
)
from backend.settings.legal import (
    CookieBanner,
    LegalPresentation,
    UtcTimestamp,
    get_active_legal_document,
    get_cookie_banner,
    get_legal_presentation,
)
from backend.utils.locale import LocaleQuery, get_locales_settings, pick_translation
from utils.database.models.auth import LegalDocument, LegalDocumentKind
from utils.i18n import SupportedLocale

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get(
    "/legal/informational-page/{key}",
    response_model=InformationalLegalPageContent | None,
)
async def public_informational_legal_pages(
    key: LegalPageKey, locale: LocaleQuery
) -> InformationalLegalPageContent | None:
    return await get_informational_legal_page_content(key, locale)


@router.get(
    "/legal/informational-pages-links", response_model=InformationalLegalPageLinks
)
async def public_informational_legal_pages_links() -> InformationalLegalPageLinks:
    return await get_informational_legal_pages_links()


class PublicLegalDocument(BaseModel):
    version: str
    content_hash: str
    locale: SupportedLocale
    content: str
    published_at: UtcTimestamp
    effective_at: UtcTimestamp


LEGAL_DOCUMENT_NOT_PUBLISHED = "not_published"


class PublicTermsDocument(PublicLegalDocument):
    presentation: LegalPresentation


async def _active_document(
    kind: LegalDocumentKind, locale: SupportedLocale
) -> tuple[LegalDocument, str, SupportedLocale]:
    document = await get_active_legal_document(kind)
    if not document:
        # A known key: with no terms in force there is nothing to accept, and
        # the client lets the visitor through like the auth gates do.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=LEGAL_DOCUMENT_NOT_PUBLISHED
        )
    # Text in another language beats blocking every visitor on a document
    # that is in force but was written under a locale this instance dropped.
    try:
        locale, content = pick_translation(
            document.content, locale, await get_locales_settings()
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No published document is available for this locale.",
        ) from exc
    return document, content, locale


def _cache_headers(*parts: str) -> dict[str, str]:
    """Strong ETag over the whole payload.

    A published document never changes, but the active one does when a new
    version takes effect, so clients must revalidate rather than cache blindly.
    """
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return {"ETag": f'"{digest}"', "Cache-Control": "no-cache"}


@router.get("/legal/terms", response_model=PublicTermsDocument)
async def public_terms(
    request: Request,
    response: Response,
    locale: LocaleQuery,
):
    document, content, locale = await _active_document("terms", locale)
    presentation = await get_legal_presentation(locale)
    # The presentation is part of the payload, so editing it must invalidate
    # the cached response even though the document itself is unchanged.
    headers = _cache_headers(document.content_hash, presentation.model_dump_json())
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    response.headers.update(headers)
    return PublicTermsDocument(
        version=document.version,
        content_hash=document.content_hash,
        locale=locale,
        content=content,
        published_at=document.published_at,
        effective_at=document.effective_at,
        presentation=presentation,
    )


@router.get("/legal/privacy_policy", response_model=PublicLegalDocument)
async def public_privacy_policy(
    request: Request,
    response: Response,
    locale: LocaleQuery,
):
    document, content, locale = await _active_document("privacy_policy", locale)
    headers = _cache_headers(document.content_hash)
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    response.headers.update(headers)
    return PublicLegalDocument(
        version=document.version,
        content_hash=document.content_hash,
        locale=locale,
        content=content,
        published_at=document.published_at,
        effective_at=document.effective_at,
    )


class PublicCookieBanner(CookieBanner):
    locale: SupportedLocale


@router.get("/legal/cookies", response_model=PublicCookieBanner)
async def public_cookie_banner(
    request: Request,
    response: Response,
    locale: LocaleQuery,
):
    locale, banner = await get_cookie_banner(locale)
    payload = PublicCookieBanner(locale=locale, **banner.model_dump())
    headers = _cache_headers(payload.model_dump_json())
    if request.headers.get("if-none-match") == headers["ETag"]:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    response.headers.update(headers)
    return payload
