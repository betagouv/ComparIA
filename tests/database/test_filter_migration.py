"""
The cli command that removes what must not move to a new platform, against a
throwaway Postgres.

Run with pytest:
    uv run --group dev --group data pytest tests/database/test_filter_migration.py
"""

import importlib
import logging
import uuid
from datetime import datetime
from itertools import product
from typing import Any

import pyarrow.parquet as pq
from sqlmodel import col, select

from tests.admin.test_activity import add_comparison, add_llms
from utils.database.models import Comparison, LLMMessage, Turn, UserMessage
from utils.database.models.auth import (
    InviteToken,
    LoginCode,
    TotpChallenge,
    User,
    UserTotp,
)
from utils.database.models.prompt_check import PromptCheckResult
from utils.database.models.survey import (
    SurveyAnswer,
    SurveyPromptLog,
    SurveyQuestion,
)
from utils.database.session import get_session
from utils.dataset import compute
from utils.dataset.runs import dataset_counts

# The package re-exports the function under the module's name.
action = importlib.import_module("utils.database.actions.filter_migration")

PUBLISHED: dict[str, Any] = {
    "llm_analyzed": True,
    "contains_pii": False,
    "contains_spam": False,
}


async def stored(model):
    async with get_session() as session:
        return list((await session.exec(select(model))).all())


async def stored_comparison_ids():
    async with get_session() as session:
        return set((await session.exec(select(col(Comparison.id)))).all())


def test_only_published_and_reserved_comparisons_stay(database):
    async def scenario():
        llms = await add_llms()
        published = await add_comparison(llms, **PUBLISHED)
        # A partner judges spam for itself: the reserved dataset keeps it.
        reserved = await add_comparison(
            llms,
            llm_analyzed=True,
            contains_pii=False,
            contains_spam=True,
            reserved_at=datetime.now(),
        )
        await add_comparison(llms, **{**PUBLISHED, "contains_pii": True})
        await add_comparison(llms, **{**PUBLISHED, "contains_spam": True})
        await add_comparison(llms, **PUBLISHED, archived=True)
        await add_comparison(llms, **PUBLISHED, archived=None)
        await add_comparison(llms, **PUBLISHED, cohorts="pix")
        await add_comparison(llms, **PUBLISHED, error={"message": "boom"})
        await add_comparison(llms)
        await add_comparison(llms, reserved_at=datetime.now())

        await action.filter_migration(apply=True)

        assert await stored_comparison_ids() == {published, reserved}

    database(scenario)


async def exported(path):
    """The comparisons the exporter itself writes to each dataset."""
    path.mkdir()
    exporters = compute._build_exporters(["normal", "reserved"], path)
    await compute.stream_to_exporters(exporters)
    return {
        name: set(
            pq.read_table(path / directory / f"{directory}.parquet")
            .column("comparison_id")
            .to_pylist()
        )
        for name, directory in compute.LOCAL_NAMES.items()
        if name in exporters
    }


def test_the_datasets_hold_what_they_held_before(database, monkeypatch, tmp_path):
    async def no_catalogue():
        return {}

    # The exporter names the models from the catalogue. Which comparisons it
    # keeps does not depend on it, and the seeded one is too thin to load.
    monkeypatch.setattr(compute, "get_llms_data", no_catalogue)
    monkeypatch.setattr(compute, "get_llms_human_ids", no_catalogue)

    async def scenario():
        llms = await add_llms()
        for analyzed, pii, spam in product((True, False, None), repeat=3):
            for reserved_at in (None, datetime.now()):
                await add_comparison(
                    llms,
                    llm_analyzed=analyzed,
                    contains_pii=pii,
                    contains_spam=spam,
                    reserved_at=reserved_at,
                )
        before = await exported(tmp_path / "before")

        await action.filter_migration(apply=True)

        assert await exported(tmp_path / "after") == before
        kept = {str(id) for id in await stored_comparison_ids()}
        assert kept == before["normal"] | before["reserved"]
        assert (await dataset_counts()).held_back == 0

    database(scenario)


async def add_check(**fields):
    async with get_session() as session:
        session.add(
            PromptCheckResult(
                **{"decision": "blocked", "model": "guard", "latency_ms": 1, **fields}
            )
        )
        await session.commit()


async def turn_of(comparison_id):
    async with get_session() as session:
        query = select(col(Turn.id)).where(col(Turn.comparison_id) == comparison_id)
        return (await session.exec(query)).one()


def test_what_hangs_on_a_comparison_goes_with_it(database):
    async def scenario():
        llms = await add_llms()
        kept = await add_comparison(llms, **PUBLISHED, prompts=["Gardé"])
        deleted = await add_comparison(llms, prompts=["Un", "Deux"])
        kept_turn = await turn_of(kept)
        await add_check(turn_id=kept_turn, decision="pass")

        await action.filter_migration(apply=True)

        assert [turn.comparison_id for turn in await stored(Turn)] == [kept]
        assert [msg.content for msg in await stored(UserMessage)] == ["Gardé"]
        assert len(await stored(LLMMessage)) == 2
        assert [r.turn_id for r in await stored(PromptCheckResult)] == [kept_turn]

    database(scenario)


def test_no_refused_prompt_text_remains(database):
    async def scenario():
        kept = await add_comparison(await add_llms(), **PUBLISHED)
        await add_check(prompt="Refusé")
        await add_check(prompt="Refusé en suite", comparison_id=kept)
        await add_check(prompt="Averti, jamais envoyé", decision="warned")
        # No text of its own: nothing to remove.
        await add_check(decision="error")

        await action.filter_migration(apply=True)

        assert [r.prompt for r in await stored(PromptCheckResult)] == [None]

    database(scenario)


async def add_user(email, role="user", **fields):
    user = User(email=email, role=role, **fields)
    async with get_session() as session:
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user.id


async def add_rows(*rows):
    async with get_session() as session:
        session.add_all(rows)
        await session.commit()


async def users_by_id():
    return {user.id: user for user in await stored(User)}


def test_every_account_but_the_admins_is_erased(database):
    async def scenario():
        llms = await add_llms()
        admin = await add_user("admin@example.test", role="admin")
        member = await add_user("member@example.test")
        # Removed by an admin: signed out for good, but still named.
        removed_at = datetime(2026, 1, 2)
        removed = await add_user("removed@example.test", deleted_at=removed_at)
        question_id = uuid.uuid4()
        question = SurveyQuestion(
            id=question_id,
            key="age",
            input_type="single",
            labels={"fr": "Âge"},
            options=[],
        )
        await add_rows(question)
        await add_rows(
            UserTotp(user_id=admin, secret_encrypted="secret"),
            SurveyAnswer(question_id=question_id, user_id=member, value="a"),
            SurveyAnswer(question_id=question_id, user_id=removed, value="b"),
        )
        written = await add_comparison(llms, **PUBLISHED, user_id=member)
        also_written = await add_comparison(llms, **PUBLISHED, user_id=removed)
        by_admin = await add_comparison(llms, **PUBLISHED, user_id=admin)

        await action.filter_migration(apply=True)

        users = await users_by_id()
        assert users[admin].email == "admin@example.test"
        assert users[admin].role == "admin"
        assert users[admin].deleted_at is None
        assert [totp.user_id for totp in await stored(UserTotp)] == [admin]
        assert users[member].email == f"deleted-{member}@deleted.invalid"
        assert users[member].deleted_at is not None
        assert users[removed].email == f"deleted-{removed}@deleted.invalid"
        # The proof of the terms is kept for years counted from this date.
        assert users[removed].deleted_at == removed_at
        assert await stored(SurveyAnswer) == []
        authors = {c.id: c.user_id for c in await stored(Comparison)}
        assert authors == {written: None, also_written: None, by_admin: admin}

    database(scenario)


async def seed_one_of_each():
    llms = await add_llms()
    await add_user("admin@example.test", role="admin")
    await add_user("member@example.test")
    await add_user("removed@example.test", deleted_at=datetime(2026, 1, 2))
    await add_comparison(llms, **PUBLISHED)
    await add_comparison(llms, **PUBLISHED, reserved_at=datetime.now())
    # Each is counted once, under the first reason that applies.
    await add_comparison(llms, cohorts="pix", reserved_at=datetime.now())
    await add_comparison(llms, **{**PUBLISHED, "contains_pii": True}, archived=True)
    await add_comparison(llms, **{**PUBLISHED, "contains_spam": True}, archived=True)
    await add_comparison(llms, error={"message": "boom"})
    await add_comparison(llms, **PUBLISHED, archived=True)
    await add_comparison(llms, llm_analyzed=False)
    await add_comparison(llms)
    await add_comparison(llms)
    await add_comparison(llms, **PUBLISHED, archived=None)
    await add_check(prompt="Refusé")


async def everything():
    return {
        model.__name__: sorted(str(row.model_dump()) for row in await stored(model))
        for model in (
            User,
            Comparison,
            Turn,
            UserMessage,
            LLMMessage,
            PromptCheckResult,
        )
    }


async def report(caplog, **options):
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="comparia.db"):
        await action.filter_migration(**options)
    return [
        record.getMessage().removeprefix("[migration-filter] ")
        for record in caplog.records
        if record.getMessage().startswith("[migration-filter] ")
    ]


def test_the_dry_run_counts_and_changes_nothing(database, caplog):
    async def scenario():
        await seed_one_of_each()
        before = await everything()

        lines = await report(caplog)

        assert lines[0].startswith("database: ")
        assert lines[1:] == [
            "accounts: would erase 2 (1 already removed by an admin), 1 admins stay",
            "comparisons: would keep 1 published and 1 reserved",
            "comparisons: would delete 9 (1 of them reserved)",
            "  cohort: 1",
            "  personal data: 1",
            "  spam: 1",
            "  error: 1",
            "  archived: 1",
            "  analysis failed: 1",
            "  not analysed: 2",
            "  not linted: 1",
            "unsent prompts: would delete 1",
            "rows would delete per table:",
            "  comparison: 9",
            "  turn: 9",
            "  user_message: 9",
            "  llm_message: 18",
            "  prompt_check_result: 1",
            "  survey_answer: 0",
            "  survey_prompt_log: 0",
            "  auth_login_code: 0",
            "  auth_invite_token: 0",
            "  auth_totp: 0",
            "  auth_totp_challenge: 0",
            "dry run, nothing changed",
        ]
        assert await everything() == before

    database(scenario)


def test_the_dry_run_announces_the_rows_each_table_loses(database, caplog):
    async def scenario():
        await seed_one_of_each()
        member = {u.email: u.id for u in await stored(User)}["member@example.test"]
        question_id = uuid.uuid4()
        await add_rows(
            SurveyQuestion(
                id=question_id,
                key="age",
                input_type="single",
                labels={"fr": "Âge"},
                options=[],
            )
        )
        await add_rows(
            SurveyAnswer(question_id=question_id, user_id=member, value="a"),
            LoginCode(user_id=member, code_hash="x", expires_at=datetime.now()),
        )
        # Check results go three ways: with a turn, with a conversation, alone.
        deleted = next(
            c.id for c in await stored(Comparison) if c.llm_analyzed is False
        )
        await add_check(turn_id=await turn_of(deleted), decision="pass")
        await add_check(comparison_id=deleted)
        # An answer no turn points at belongs to no conversation of a dataset.
        await add_rows(
            LLMMessage(
                created_at=datetime.now(),
                responded_at=datetime.now(),
                updated_at=datetime.now(),
                content="Orpheline",
                generation_id="test",
                tokens=1,
                is_cached=False,
            )
        )
        before = await row_counts()

        lines = await report(caplog)
        await action.filter_migration(apply=True)

        after = await row_counts()
        lost = {table: before[table] - after[table] for table in before}
        start = lines.index("rows would delete per table:") + 1
        announced = dict(
            line.strip().split(": ")
            for line in lines[start : lines.index("dry run, nothing changed")]
        )
        assert {table: int(count) for table, count in announced.items()} == lost
        assert lost["prompt_check_result"] == 3
        assert "Orpheline" not in [m.content for m in await stored(LLMMessage)]
        assert lost["survey_answer"] == lost["auth_login_code"] == 1

    database(scenario)


async def row_counts():
    return {
        table.__tablename__: len(await stored(table))
        for table in (
            Comparison,
            Turn,
            UserMessage,
            LLMMessage,
            PromptCheckResult,
            SurveyAnswer,
            SurveyPromptLog,
            LoginCode,
            InviteToken,
            UserTotp,
            TotpChallenge,
        )
    }


def test_a_second_run_changes_nothing(database, caplog):
    async def scenario():
        await seed_one_of_each()
        await action.filter_migration(apply=True)
        after_first = await everything()

        lines = await report(caplog, apply=True)

        assert (
            "accounts: erased 0 (0 already removed by an admin), 1 admins stay" in lines
        )
        assert "comparisons: deleted 0 (0 of them reserved)" in lines
        assert "unsent prompts: deleted 0" in lines
        assert await everything() == after_first

    database(scenario)


def test_the_command_is_wired_into_comparia_cli():
    from utils.database.cli import cli_db

    assert "filter-migration" in cli_db
