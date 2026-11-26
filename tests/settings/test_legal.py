"""
Unit tests for legal document publication and the public endpoints (no DB).

Run with pytest, or directly:
    uv run python tests/settings/test_legal.py
"""

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

os.environ.setdefault("COMPARIA_DB_URI", "postgresql://x/y")
os.environ.setdefault("LOG_FORMAT", "JSON")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import backend.settings.router as settings_router  # noqa: E402
import backend.utils.locale as locale_module
from backend.admin.legal import (  # noqa: E402
    PublishLegalDocumentBody,
    _to_admin_legal_document,
)
from backend.settings import legal  # noqa: E402
from utils.database.models.auth import LegalDocument  # noqa: E402
from utils.database.models.utils import utc_now  # noqa: E402


def presentation_payload(**arena_overrides):
    arena = {
        "title": "Titre configuré",
        "introduction": "Introduction configurée",
        "checkbox_label": "Libellé obligatoire configuré",
        "button_label": "Continuer",
    }
    arena.update(arena_overrides)
    return {
        "arena": arena,
        "sign_in": {"checkbox_label": "Libellé de connexion configuré"},
    }


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def first(self):
        return self.rows[0] if self.rows else None

    def all(self):
        return self.rows


class FakeSession:
    def __init__(self, results):
        self.results = iter(results)
        self.added = []
        self.committed = False

    async def exec(self, _statement):
        return FakeResult(next(self.results))

    def add(self, value):
        self.added.append(value)

    async def commit(self):
        self.committed = True

    async def rollback(self):
        pass

    async def refresh(self, _value):
        pass


def session_factory(fake_session):
    @asynccontextmanager
    async def factory():
        yield fake_session

    return factory


def assert_raises(error_type, action):
    try:
        action()
    except error_type:
        return
    raise AssertionError(f"Expected {error_type.__name__}")


def publish(fake_session, **kwargs):
    with patch.object(legal, "get_session", session_factory(fake_session)):
        return asyncio.run(legal.publish_legal_document(**kwargs))


def test_immediate_publication_retires_active_terms():
    active = legal_document(effective_at=utc_now() - timedelta(days=1))
    fake_session = FakeSession([[], [active]])
    new_content = {"fr": "New terms"}
    published = publish(
        fake_session,
        kind="terms",
        version="2.0",
        content=new_content,
        effective_at=None,
    )

    assert fake_session.committed
    assert active.retired_at == published.effective_at
    assert published.content_hash == legal.legal_document_hash(new_content)
    assert published in fake_session.added


def test_published_and_effective_timestamps_are_both_utc():
    """Guards against mixing local time and UTC in the same row."""
    published = publish(
        FakeSession([[], []]),
        kind="terms",
        version="2.0",
        content={"fr": "New terms"},
        effective_at=None,
    )

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    assert abs(published.effective_at - published.published_at) < timedelta(seconds=5)
    assert abs(now - published.published_at) < timedelta(seconds=5)


def test_scheduled_publication_keeps_current_terms_active():
    fake_session = FakeSession([[]])
    published = publish(
        fake_session,
        kind="terms",
        version="3.0",
        content={"fr": "Scheduled terms"},
        effective_at=datetime.now(timezone.utc) + timedelta(days=1),
    )

    assert published.retired_at is None
    assert fake_session.committed


def test_immediate_privacy_policy_publication_retires_only_previous_policy():
    active = legal_document(
        kind="privacy_policy",
        content={"fr": "Previous privacy policy"},
        effective_at=utc_now() - timedelta(days=1),
    )
    fake_session = FakeSession([[], [active]])
    published = publish(
        fake_session,
        kind="privacy_policy",
        version="2.0",
        content={"fr": "# Nouvelle politique"},
        effective_at=None,
    )

    assert fake_session.committed
    assert active.retired_at == published.effective_at
    assert published.kind == "privacy_policy"
    assert published.content_hash == legal.legal_document_hash(published.content)


def test_published_version_cannot_be_reused_with_different_content():
    existing = legal_document(
        version="2.0",
        content={"fr": "Original"},
        effective_at=datetime(2026, 8, 1, 12, 0),
    )
    fake_session = FakeSession([[existing]])
    assert_raises(
        legal.DuplicateLegalDocumentError,
        lambda: publish(
            fake_session,
            kind="terms",
            version="2.0",
            content={"fr": "Changed"},
            effective_at=None,
        ),
    )

    assert not fake_session.committed


def test_republishing_a_merged_version_returns_it_unchanged():
    effective_at = utc_now() + timedelta(days=1)
    # Merged from one row per language, it kept the hash of one of them.
    existing = legal_document(
        version="2.0",
        content={"fr": "Original", "en": "Original"},
        content_hash="b" * 64,
        effective_at=effective_at,
    )
    fake_session = FakeSession([[existing]])

    published = publish(
        fake_session,
        kind="terms",
        version="2.0",
        content={"fr": "Original", "en": "Original"},
        effective_at=effective_at,
    )

    assert published is existing
    assert not fake_session.added


def test_effective_date_must_stay_in_publication_window():
    for value in (
        datetime.now(timezone.utc) - timedelta(minutes=6),
        datetime.now(timezone.utc) + timedelta(days=366),
    ):
        assert_raises(
            legal.InvalidEffectiveDateError,
            lambda value=value: legal.normalize_effective_at(value),
        )


def test_aware_effective_date_is_stored_as_utc():
    paris = timezone(timedelta(hours=2))
    value = datetime.now(paris) + timedelta(days=1)
    assert legal.normalize_effective_at(value) == value.astimezone(
        timezone.utc
    ).replace(tzinfo=None)


def test_admin_publication_requires_explicit_confirmation():
    assert_raises(
        ValidationError,
        lambda: PublishLegalDocumentBody.model_validate(
            {
                "version": "2.0",
                "content": {"fr": "New terms"},
                "confirm_publication": False,
            }
        ),
    )


def test_admin_publication_rejects_invalid_locale():
    assert_raises(
        ValidationError,
        lambda: PublishLegalDocumentBody.model_validate(
            {
                "version": "2.0",
                "content": {"not a locale": "New terms"},
                "confirm_publication": True,
            }
        ),
    )


@contextmanager
def mock_settings(
    presentation=None, default_locale="fr", enabled_locales=["fr", "en", "da"]
):
    async def app_settings():
        return SimpleNamespace(
            legal_presentation=presentation,
            default_locale=default_locale,
            enabled_locales=enabled_locales,
        )

    with (
        patch.object(locale_module, "get_app_settings", app_settings),
        patch.object(legal, "get_app_settings", app_settings),
    ):
        yield


def test_mutable_presentation_comes_from_app_settings():
    configured = {"fr": presentation_payload(title="Parcours modifiable")}

    with mock_settings(presentation=configured):
        result = asyncio.run(legal.get_legal_presentation())

    assert result.arena.title == "Parcours modifiable"


def test_presentation_uses_defaults_when_not_configured():
    with mock_settings():
        result = asyncio.run(legal.get_legal_presentation())

    assert result == legal.FALLBACK_PRESENTATIONS.root["fr"]


def test_default_presentation_names_outside_providers_and_published_data():
    expected = {
        "fr": (
            "fournisseurs extérieurs",
            "hors de l’Union européenne",
            "jeux de données publiés",
        ),
        "en": ("outside providers", "outside the European Union", "published openly"),
        "da": ("eksterne udbydere", "uden for EU", "offentliggøres frit"),
    }
    for locale, phrases in expected.items():
        introduction = legal.FALLBACK_PRESENTATIONS.root[locale].arena.introduction
        for phrase in phrases:
            assert phrase in introduction, (locale, phrase)


def test_default_presentation_follows_the_visitor_locale():
    with mock_settings(default_locale="da"):
        english = asyncio.run(legal.get_legal_presentation("en"))
        instance_default = asyncio.run(legal.get_legal_presentation())
        unknown = asyncio.run(legal.get_legal_presentation("lt"))

    assert english.arena.title == "Before you start"
    assert instance_default.arena.title == "Før du starter"
    assert unknown.arena.title == "Før du starter"


def legal_document(**overrides) -> LegalDocument:
    content = overrides.pop("content", {"fr": "Conditions"})
    fields = {
        "kind": "terms",
        "version": "1.0",
        "content": content,
        "content_hash": legal.legal_document_hash(content),
        "effective_at": utc_now(),
    }
    fields.update(overrides)
    return LegalDocument(**fields)


@contextmanager
def public_client(presentation=None, document=None, **locales):
    document = document or legal_document()

    async def active_document(_kind):
        return document

    async def get_presentation(_locale):
        return presentation or legal.FALLBACK_PRESENTATIONS.root["fr"]

    app = FastAPI()
    app.include_router(settings_router.router)
    with (
        mock_settings(**locales),
        patch.object(settings_router, "get_active_legal_document", active_document),
        patch.object(settings_router, "get_legal_presentation", get_presentation),
    ):
        yield TestClient(app)


def test_public_terms_are_revalidated_with_an_etag():
    with public_client() as client:
        first = client.get("/settings/legal/terms")
        assert first.status_code == 200
        assert first.headers["Cache-Control"] == "no-cache"

        etag = first.headers["ETag"]
        cached = client.get("/settings/legal/terms", headers={"If-None-Match": etag})
        assert cached.status_code == 304


def test_public_terms_say_when_nothing_is_published():
    async def no_document(_kind):
        return None

    with public_client() as client:
        with patch.object(settings_router, "get_active_legal_document", no_document):
            nothing = client.get("/settings/legal/terms")

    assert nothing.status_code == 404
    assert nothing.json()["detail"] == settings_router.LEGAL_DOCUMENT_NOT_PUBLISHED


def test_public_terms_fall_back_to_another_enabled_locale():
    with public_client(document=legal_document(content={"da": "Vilkår"})) as client:
        terms = client.get("/settings/legal/terms", params={"locale": "en"})

    assert terms.status_code == 200
    assert terms.json()["locale"] == "da"
    assert terms.json()["content"] == "Vilkår"


def test_public_terms_written_under_a_disabled_locale_are_still_served():
    document = legal_document(content={"fr": "Vilkår"})
    with public_client(
        document=document, default_locale="da", enabled_locales=["da", "en"]
    ) as client:
        terms = client.get("/settings/legal/terms", params={"locale": "da"})
        privacy = client.get("/settings/legal/privacy_policy", params={"locale": "da"})

    assert terms.status_code == 200
    assert terms.json()["locale"] == "fr"
    assert terms.json()["content"] == "Vilkår"
    assert privacy.status_code == 200
    assert privacy.json()["content"] == "Vilkår"


def test_public_terms_with_no_text_are_not_unpublished():
    with public_client(document=legal_document(content={})) as client:
        missing = client.get("/settings/legal/terms")

    assert missing.status_code == 404
    assert missing.json()["detail"] != settings_router.LEGAL_DOCUMENT_NOT_PUBLISHED


def test_public_terms_etag_changes_with_the_presentation():
    with public_client() as client:
        etag = client.get("/settings/legal/terms").headers["ETag"]

    edited = legal.LegalPresentation.model_validate(
        presentation_payload(title="Titre modifié")
    )
    with public_client(edited) as client:
        assert client.get("/settings/legal/terms").headers["ETag"] != etag


def test_public_timestamps_carry_a_utc_offset():
    """Without the marker a browser reads the value as local time.

    The skew is the size of the host offset, so a document taking effect just
    after midnight would be shown as the previous day.
    """
    stored = datetime(2026, 7, 27, 22, 30)
    with public_client(document=legal_document(effective_at=stored)) as client:
        payload = client.get("/settings/legal/terms").json()

    for key in ("published_at", "effective_at"):
        assert datetime.fromisoformat(payload[key]).utcoffset() == timedelta(0)
    assert datetime.fromisoformat(payload["effective_at"]) == stored.replace(
        tzinfo=timezone.utc
    )


def test_admin_timestamps_carry_a_utc_offset():
    stored = datetime(2026, 7, 27, 22, 30)
    document = legal_document(effective_at=stored, retired_at=stored)
    payload = json.loads(_to_admin_legal_document(document).model_dump_json())

    for key in ("published_at", "effective_at", "retired_at"):
        assert datetime.fromisoformat(payload[key]).utcoffset() == timedelta(0)
    assert datetime.fromisoformat(payload["retired_at"]) == stored.replace(
        tzinfo=timezone.utc
    )


if __name__ == "__main__":
    for name, case in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            case()
            print(f"ok {name}")
