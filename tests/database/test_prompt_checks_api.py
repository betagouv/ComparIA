import asyncio
import os
import sys
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ.setdefault("COMPARIA_DB_URI", "postgresql://x/y")
os.environ["LOG_FORMAT"] = "JSON"

import backend.admin.prompt_check as pc_admin_module
import backend.arena.checks as checks
from utils.database import prompt_checks as prompt_checks_module
from utils.database.models.prompt_check import (
    DEFAULT_CRITERIA,
    PromptCheck,
    PromptCheckUpsert,
)

MODEL = "perplexity/pplx-decider-v1.2-20261016"

ADMIN_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


def seeded_row() -> PromptCheck:
    return PromptCheck(
        id=1,
        model=MODEL,
        criteria=[dict(c) for c in DEFAULT_CRITERIA],
        updated_at=datetime(2026, 1, 1),
    )


class FakeSession:
    """Enough of an async session for the single row this module reads."""

    def __init__(self, row: PromptCheck | None):
        self.row = row
        self.committed = False

    async def get(self, model, key):
        return self.row

    def add(self, row):
        self.row = row

    async def commit(self):
        self.committed = True

    async def refresh(self, row):
        pass


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch) -> FakeSession:
    session = FakeSession(seeded_row())

    @asynccontextmanager
    async def get_session():
        yield session

    monkeypatch.setattr(prompt_checks_module, "get_session", get_session)
    monkeypatch.setattr(pc_admin_module, "get_consecutive_failures", lambda: 0)
    monkeypatch.setattr(pc_admin_module, "is_key_rejected", lambda: False)
    monkeypatch.setattr(pc_admin_module, "is_out_of_credits", lambda: False)
    monkeypatch.setattr(pc_admin_module, "get_warnings_shown", lambda: 0)
    return session


@pytest.fixture
def invalidations(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(
        prompt_checks_module, "invalidate_cache", lambda key: calls.append(key)
    )
    return calls


def read_check(db: FakeSession) -> PromptCheck:
    return asyncio.run(prompt_checks_module.get_prompt_check.__wrapped__())


def criteria_with(key: str, **changes) -> list[dict]:
    return [c | changes if c["key"] == key else dict(c) for c in DEFAULT_CRITERIA]


def by_key(criteria: list) -> dict[str, dict]:
    """Stored rows hold dicts, API responses hold PromptCheckCriterion."""
    rows = [c if isinstance(c, dict) else c.model_dump() for c in criteria]
    return {c["key"]: c for c in rows}


def test_reads_the_singleton_row(db: FakeSession) -> None:
    row = read_check(db)

    assert row.model == MODEL
    assert row.criteria == DEFAULT_CRITERIA
    assert by_key(row.criteria)["selfharm"]["action"] == "warn"


def test_falls_back_to_the_defaults_before_the_row_exists(db: FakeSession) -> None:
    db.row = None

    row = read_check(db)

    assert row.criteria == DEFAULT_CRITERIA


def test_admin_reading_reports_health(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def get_prompt_check():
        return seeded_row()

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)
    monkeypatch.setattr(
        pc_admin_module,
        "get_consecutive_failures",
        lambda: prompt_checks_module.UNHEALTHY_AFTER_FAILURES,
    )
    monkeypatch.setattr(pc_admin_module, "get_warnings_shown", lambda: 12)

    status = asyncio.run(pc_admin_module.read_prompt_check())

    assert status.healthy is False
    assert status.consecutive_failures == prompt_checks_module.UNHEALTHY_AFTER_FAILURES
    assert status.warnings_shown == 12
    assert status.model == MODEL


def test_a_working_check_reads_as_healthy(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def get_prompt_check():
        return seeded_row()

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)

    status = asyncio.run(pc_admin_module.read_prompt_check())

    assert status.healthy is True
    assert status.consecutive_failures == 0


def test_a_provider_refusing_every_message_reads_as_unhealthy(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Refusals never pause the check, so the panel is the only place a
    provider turning everything down shows up."""

    async def get_prompt_check():
        return seeded_row()

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)
    monkeypatch.setattr(pc_admin_module, "get_consecutive_failures", lambda: 0)
    monkeypatch.setattr(
        pc_admin_module,
        "get_consecutive_refusals",
        lambda: prompt_checks_module.UNHEALTHY_AFTER_FAILURES,
    )

    status = asyncio.run(pc_admin_module.read_prompt_check())

    assert status.healthy is False
    assert status.consecutive_failures == prompt_checks_module.UNHEALTHY_AFTER_FAILURES


def test_a_rejected_key_reads_as_unhealthy(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def get_prompt_check():
        return seeded_row()

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)
    monkeypatch.setattr(pc_admin_module, "is_key_rejected", lambda: True)

    status = asyncio.run(pc_admin_module.read_prompt_check())

    assert status.key_rejected is True
    assert status.healthy is False
    assert status.consecutive_failures == 0


def test_running_out_of_credits_reads_as_unhealthy(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def get_prompt_check():
        return seeded_row()

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)
    monkeypatch.setattr(pc_admin_module, "is_out_of_credits", lambda: True)

    status = asyncio.run(pc_admin_module.read_prompt_check())

    assert status.out_of_credits is True
    assert status.healthy is False
    assert status.consecutive_failures == 0


@pytest.mark.parametrize(
    ("stored", "env", "missing"),
    [(None, None, True), (None, "sk-env", False), ("sk-stored", None, False)],
)
def test_a_check_with_no_key_at_all_says_so(
    db: FakeSession,
    monkeypatch: pytest.MonkeyPatch,
    stored: str | None,
    env: str | None,
    missing: bool,
) -> None:
    db.row.api_key = stored
    monkeypatch.setattr(pc_admin_module.settings, "OPENROUTER_API_KEY", env)

    status = pc_admin_module._to_prompt_check_status(db.row)

    assert status.no_api_key is missing
    assert status.has_api_key is (stored is not None)


def test_missing_failure_key_counts_as_healthy(monkeypatch: pytest.MonkeyPatch) -> None:
    class Client:
        def get(self, key):
            return None

    monkeypatch.setattr(prompt_checks_module, "get_redis_client", lambda: Client())

    assert prompt_checks_module.get_consecutive_failures() == 0


def test_unreachable_redis_counts_as_healthy(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom():
        raise RuntimeError("no redis")

    monkeypatch.setattr(prompt_checks_module, "get_redis_client", boom)

    assert prompt_checks_module.get_consecutive_failures() == 0
    assert prompt_checks_module.get_warnings_shown() == 0


class CurrentUser:
    id = ADMIN_ID


def put_check(**changes):
    """Save the seeded form with `changes`, as the admin page sends it whole."""
    seeded = {
        "enabled": True,
        "model": MODEL,
        "description": "Une arène.",
        "criteria": DEFAULT_CRITERIA,
    }
    body = PromptCheckUpsert(**(seeded | changes))
    return asyncio.run(pc_admin_module.put_prompt_check(body, CurrentUser()))


def test_saving_replaces_the_criteria(
    db: FakeSession, invalidations: list[str]
) -> None:
    result = put_check(criteria=criteria_with("pii", threshold=0.2, action="block"))

    assert by_key(result.criteria)["pii"]["action"] == "block"
    assert result.updated_by == ADMIN_ID
    assert by_key(db.row.criteria)["pii"]["threshold"] == 0.2
    # Stored as plain JSON, not as pydantic objects the column cannot hold.
    assert all(isinstance(c, dict) for c in db.row.criteria)


def test_saving_sets_every_field(db: FakeSession, invalidations: list[str]) -> None:
    put_check(enabled=False, model="perplexity/pplx-decider-flash-v1.2")

    assert db.row.enabled is False
    assert db.row.model == "perplexity/pplx-decider-flash-v1.2"
    assert db.row.description == "Une arène."


@pytest.mark.parametrize("api_key", [None, "", "  "])
def test_a_blank_key_keeps_the_stored_one(
    db: FakeSession, invalidations: list[str], api_key: str | None
) -> None:
    db.row.api_key = "sk-stored"

    result = put_check(api_key=api_key)

    assert db.row.api_key == "sk-stored"
    assert result.has_api_key is True


def test_a_typed_key_replaces_the_stored_one(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row.api_key = "sk-stored"

    put_check(api_key=" sk-new ")

    assert db.row.api_key == "sk-new"


EDEN = "https://api.edenai.run/v3"


@pytest.mark.parametrize(("stored", "sent"), [(None, EDEN), (EDEN, None)])
def test_a_new_address_without_a_key_drops_the_stored_one(
    db: FakeSession,
    invalidations: list[str],
    stored: str | None,
    sent: str | None,
) -> None:
    """The key typed for one provider never goes to another."""
    db.row.api_base, db.row.api_key = stored, "sk-stored"

    result = put_check(api_base=sent)

    assert db.row.api_base == sent
    assert db.row.api_key is None
    assert result.has_api_key is False


def test_a_new_address_takes_the_key_typed_with_it(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row.api_key = "sk-stored"

    put_check(api_base=EDEN, api_key="eden-key")

    assert db.row.api_key == "eden-key"


def test_the_same_address_keeps_the_key(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row.api_base, db.row.api_key = EDEN, "eden-key"

    put_check(api_base=EDEN)

    assert db.row.api_key == "eden-key"


def test_removing_the_key_falls_back_to_the_environment(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row.api_key = "sk-stored"

    result = asyncio.run(pc_admin_module.delete_prompt_check_api_key(CurrentUser()))

    assert db.row.api_key is None
    assert result.has_api_key is False
    assert db.row.criteria == DEFAULT_CRITERIA


def test_saving_seeds_the_row_when_there_is_none(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row = None

    result = put_check(model="perplexity/pplx-decider-flash-v1.2")

    assert result.model == "perplexity/pplx-decider-flash-v1.2"
    assert by_key(result.criteria) == by_key(DEFAULT_CRITERIA)


def test_write_invalidates_the_cache(db: FakeSession, invalidations: list[str]) -> None:
    put_check()

    assert invalidations == [prompt_checks_module.REDIS_PROMPT_CHECK_KEY]
    assert db.committed


def test_the_form_schema_holds_the_criteria() -> None:
    schema = asyncio.run(pc_admin_module.read_prompt_check_schema())

    assert list(schema["properties"]) == [
        "enabled",
        "required",
        "api_base",
        "model",
        "api_key",
        "description",
        "criteria",
        "conversations_per_ip_per_hour",
        "conversations_same_models_per_ip_per_hour",
    ]
    criterion = schema["$defs"]["PromptCheckCriterion"]["properties"]
    assert criterion["action"]["enum"] == ["off", "log", "warn", "block"]


class FlagClient:
    def __init__(self):
        self.deleted: list[str] = []

    def delete(self, key):
        self.deleted.append(key)


def test_a_new_key_clears_the_rejected_and_no_credits_flags(
    db: FakeSession, invalidations: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FlagClient()
    monkeypatch.setattr(prompt_checks_module, "get_redis_client", lambda: client)

    put_check(api_key="a-new-key")

    assert client.deleted == [
        prompt_checks_module.REDIS_CHECK_KEY_REJECTED_KEY,
        prompt_checks_module.REDIS_CHECK_NO_CREDITS_KEY,
    ]


def test_other_changes_leave_the_rejected_flag(
    db: FakeSession, invalidations: list[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    client = FlagClient()
    monkeypatch.setattr(prompt_checks_module, "get_redis_client", lambda: client)

    put_check(model="perplexity/pplx-decider-flash-v1.2")

    assert client.deleted == []


def serve_models(
    monkeypatch: pytest.MonkeyPatch, handler, api_base: str | None = None
) -> None:
    async def get_prompt_check():
        return PromptCheck(id=1, api_base=api_base)

    monkeypatch.setattr(pc_admin_module, "get_prompt_check", get_prompt_check)
    client = httpx.AsyncClient
    monkeypatch.setattr(
        checks.httpx,
        "AsyncClient",
        lambda **kwargs: client(transport=httpx.MockTransport(handler), **kwargs),
    )


def test_the_model_list_comes_from_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(request.url)
        return httpx.Response(
            200,
            json={
                "data": [
                    {"id": "perplexity/pplx-decider-v1.2", "name": "Decider V1.2"},
                    {"id": "liquid/d1-ultra"},
                ]
            },
        )

    serve_models(monkeypatch, handler)

    models = asyncio.run(pc_admin_module.read_prompt_check_models())

    assert asked[0].params["output_modalities"] == "decisions"
    assert [(m.id, m.name) for m in models] == [
        ("perplexity/pplx-decider-v1.2", "Decider V1.2"),
        ("liquid/d1-ultra", "liquid/d1-ultra"),
    ]


def test_the_model_list_comes_from_the_saved_api_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked: list[httpx.URL] = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(request.url)
        return httpx.Response(200, json={"data": [{"id": "decision-1"}]})

    serve_models(monkeypatch, handler, api_base="https://api.edenai.run/v3")

    models = asyncio.run(pc_admin_module.read_prompt_check_models())

    assert str(asked[0]) == "https://api.edenai.run/v3/alpha/decisions/models"
    assert [m.id for m in models] == ["decision-1"]


def test_the_model_list_is_empty_when_openrouter_is_down(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_models(monkeypatch, lambda request: httpx.Response(503))

    assert asyncio.run(pc_admin_module.read_prompt_check_models()) == []


def test_unset_conversation_caps_report_the_settings_defaults(
    db: FakeSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = pc_admin_module.settings
    monkeypatch.setattr(settings, "RATELIMIT_CONVERSATIONS_PER_IP_PER_HOUR", 20)
    monkeypatch.setattr(
        settings, "RATELIMIT_CONVERSATIONS_SAME_MODELS_PER_IP_PER_HOUR", 5
    )

    status = asyncio.run(pc_admin_module.read_prompt_check())

    # Empty in the form, with the default it falls back to beside it.
    assert status.conversations_per_ip_per_hour is None
    assert status.default_conversations_per_ip_per_hour == 20
    assert status.default_conversations_same_models_per_ip_per_hour == 5


def test_saving_the_conversation_caps_stores_them(
    db: FakeSession, invalidations: list[str]
) -> None:
    result = put_check(
        conversations_per_ip_per_hour=50, conversations_same_models_per_ip_per_hour=0
    )

    assert db.row.conversations_per_ip_per_hour == 50
    # Zero is a value of its own, a cap turned off, not a fall back to the default.
    assert db.row.conversations_same_models_per_ip_per_hour == 0
    assert result.conversations_same_models_per_ip_per_hour == 0


def test_an_emptied_cap_goes_back_to_the_default(
    db: FakeSession, invalidations: list[str]
) -> None:
    db.row.conversations_per_ip_per_hour = 50

    put_check(conversations_per_ip_per_hour=None)

    assert db.row.conversations_per_ip_per_hour is None


@pytest.mark.parametrize("value", [-1, 10_001])
def test_a_conversation_cap_out_of_bounds_is_refused(value: int) -> None:
    with pytest.raises(ValueError):
        PromptCheckUpsert(conversations_per_ip_per_hour=value)
    with pytest.raises(ValueError):
        PromptCheckUpsert(conversations_same_models_per_ip_per_hour=value)
