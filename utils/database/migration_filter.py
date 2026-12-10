"""What a database loses before it moves to a new platform.

Only the comparisons of the open and reserved datasets move, no text that
belongs to no conversation, and no account but the admins'.

Meant for a copy of the database: run against a live arena, it would delete
every conversation still waiting for its analysis.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import ColumnElement
from sqlalchemy import delete as sa_delete
from sqlalchemy import exists
from sqlmodel import and_, col, func, or_, select, union

from backend.auth.services import ERASED_EMAIL_DOMAIN, erase_user_account
from utils.database.models.auth import (
    InviteToken,
    LoginCode,
    TotpChallenge,
    User,
    UserTotp,
)
from utils.database.models.comparison import Comparison
from utils.database.models.messages import LLMMessage, UserMessage
from utils.database.models.prompt_check import PromptCheckResult
from utils.database.models.survey import SurveyAnswer, SurveyPromptLog
from utils.database.models.turn import Turn
from utils.database.retention import delete_conversations
from utils.database.session import get_session
from utils.database.utils import get_db_comparisons_counts
from utils.dataset.runs import PUBLISHABLE, RESERVED

# Not ~or_(): the condition is NULL for a comparison nobody analysed, and its
# negation is then NULL too, which would leave the row behind.
NOT_KEPT = or_(PUBLISHABLE, RESERVED).is_not(True)

# Why a comparison is not kept, for the report. Several can apply: the first
# one counts. "not analysed" comes last so that it only holds comparisons the
# analysis could still have saved.
_REASONS: list[tuple[str, ColumnElement[bool]]] = [
    (
        "cohort",
        and_(col(Comparison.cohorts).is_not(None), col(Comparison.cohorts) != ""),
    ),
    ("personal data", col(Comparison.contains_pii).is_(True)),
    ("spam", col(Comparison.contains_spam).is_(True)),
    (
        "error",
        and_(
            col(Comparison.error).is_not(None),
            func.jsonb_typeof(col(Comparison.error)) != "null",
        ),
    ),
    ("archived", col(Comparison.archived).is_(True)),
    ("analysis failed", col(Comparison.llm_analyzed).is_(False)),
    ("not analysed", col(Comparison.llm_analyzed).is_(None)),
]
# What is left: analysed and clean, but the lint never said whether to
# archive it.
_NO_OTHER_REASON = "not linted"

# Refused, or warned about and not sent: a message that got no turn keeps its
# text on the check result.
_UNSENT_PROMPT = and_(
    col(PromptCheckResult.turn_id).is_(None),
    col(PromptCheckResult.prompt).is_not(None),
)

# An answer no turn points at is part of no conversation, so of no dataset.
_ORPHAN_ANSWER = and_(
    ~exists().where(col(Turn.llm_msg_a_id) == col(LLMMessage.id)),
    ~exists().where(col(Turn.llm_msg_b_id) == col(LLMMessage.id)),
)

_ACCOUNT_TO_ERASE = and_(
    col(User.role) != "admin",
    ~col(User.email).endswith(ERASED_EMAIL_DOMAIN),
)


@dataclass
class FilterReport:
    accounts: int
    # Among them, those an admin had removed without erasing.
    removed_accounts: int
    admins: int
    published: int
    reserved: int
    excluded: dict[str, int]
    excluded_reserved: int
    unsent_prompts: int
    # By table, for the comparison of row counts after an import.
    deleted_rows: dict[str, int]


async def _count_comparisons() -> tuple[dict[str, int], dict[str, int]]:
    """The comparisons that stay, then those that go, by reason."""
    reasons = {}
    unexplained: ColumnElement[bool] = NOT_KEPT
    for reason, condition in _REASONS:
        reasons[reason] = and_(unexplained, condition)
        unexplained = and_(unexplained, condition.is_not(True))
    reasons[_NO_OTHER_REASON] = unexplained
    counts = await get_db_comparisons_counts(
        {
            "published": PUBLISHABLE,
            "reserved": RESERVED,
            "excluded_reserved": and_(
                NOT_KEPT, col(Comparison.reserved_at).is_not(None)
            ),
            **reasons,
        }
    )
    return counts, {reason: counts[reason] for reason in reasons}


async def _count_attached_rows() -> dict[str, int]:
    """The rows that go with the comparisons, the prompts and the accounts.

    Joins and unions rather than an OR of subqueries, which Postgres runs row
    by row once the ids outgrow work_mem.
    """
    comparisons = select(col(Comparison.id)).where(NOT_KEPT)
    in_deleted_turn = col(Turn.comparison_id).in_(comparisons)
    checks = union(
        select(col(PromptCheckResult.id)).where(_UNSENT_PROMPT),
        select(col(PromptCheckResult.id))
        .join(Turn, col(Turn.id) == col(PromptCheckResult.turn_id))
        .where(in_deleted_turn),
        select(col(PromptCheckResult.id)).where(
            col(PromptCheckResult.comparison_id).in_(comparisons)
        ),
    ).subquery()
    queries = {
        "turn": select(func.count()).select_from(Turn).where(in_deleted_turn),
        "user_message": select(func.count())
        .select_from(UserMessage)
        .join(Turn, col(Turn.id) == col(UserMessage.turn_id))
        .where(in_deleted_turn),
        "llm_message": select(
            func.count(col(Turn.llm_msg_a_id)) + func.count(col(Turn.llm_msg_b_id))
        ).where(in_deleted_turn),
        "prompt_check_result": select(func.count()).select_from(checks),
    }
    # What the erasure of an account deletes. The rest it keeps, blanked.
    accounts = select(col(User.id)).where(_ACCOUNT_TO_ERASE)
    for table in (
        SurveyAnswer,
        SurveyPromptLog,
        LoginCode,
        InviteToken,
        UserTotp,
        TotpChallenge,
    ):
        queries[str(table.__tablename__)] = (
            select(func.count())
            .select_from(table)
            .where(col(table.user_id).in_(accounts))
        )
    orphans = select(func.count()).select_from(LLMMessage).where(_ORPHAN_ANSWER)
    async with get_session() as session:
        rows = {
            table: (await session.exec(query)).one() for table, query in queries.items()
        }
        rows["llm_message"] += (await session.exec(orphans)).one()
    return rows


async def _count() -> FilterReport:
    comparisons, excluded = await _count_comparisons()
    async with get_session() as session:
        accounts, removed = (
            await session.exec(
                select(
                    func.count(),
                    func.count().filter(col(User.deleted_at).is_not(None)),
                )
                .select_from(User)
                .where(_ACCOUNT_TO_ERASE)
            )
        ).one()
        admins = (
            await session.exec(
                select(func.count()).select_from(User).where(User.role == "admin")
            )
        ).one()
        unsent_prompts = (
            await session.exec(
                select(func.count())
                .select_from(PromptCheckResult)
                .where(_UNSENT_PROMPT)
            )
        ).one()
    return FilterReport(
        accounts=accounts,
        removed_accounts=removed,
        admins=admins,
        published=comparisons["published"],
        reserved=comparisons["reserved"],
        excluded=excluded,
        excluded_reserved=comparisons["excluded_reserved"],
        unsent_prompts=unsent_prompts,
        deleted_rows={
            "comparison": sum(excluded.values()),
            **await _count_attached_rows(),
        },
    )


async def _accounts_to_erase() -> list[uuid.UUID]:
    async with get_session() as session:
        return list(
            (await session.exec(select(col(User.id)).where(_ACCOUNT_TO_ERASE))).all()
        )


async def _delete_loose_texts() -> None:
    """The texts that hang on no turn, which the deletion of the conversations
    would not reach."""
    async with get_session() as session:
        await session.execute(sa_delete(PromptCheckResult).where(_UNSENT_PROMPT))
        await session.execute(sa_delete(LLMMessage).where(_ORPHAN_ANSWER))
        await session.commit()


async def filter_database(apply: bool = False) -> FilterReport:
    """Count what each rule matches and, with apply, remove it."""
    report = await _count()
    if apply:
        await _delete_loose_texts()
        await delete_conversations(NOT_KEPT)
        # Last: erasure updates the comparisons of the account, and by now
        # there are fewer of them.
        for user_id in await _accounts_to_erase():
            await erase_user_account(user_id)
    return report
