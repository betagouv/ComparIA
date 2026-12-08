"""What a database loses before it moves to a new platform.

Only the comparisons of the open and reserved datasets move, no text of a
message that was never sent, and no account but the admins'.

Meant for a copy of the database: run against a live arena, it would delete
every conversation still waiting for its analysis.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import ColumnElement
from sqlalchemy import delete as sa_delete
from sqlmodel import and_, col, func, or_, select

from backend.auth.services import ERASED_EMAIL_DOMAIN, erase_user_account
from utils.database.models.auth import User
from utils.database.models.comparison import Comparison
from utils.database.models.prompt_check import PromptCheckResult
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


async def _count_comparisons() -> dict[str, int]:
    filters = {
        "published": PUBLISHABLE,
        "reserved": RESERVED,
        "excluded_reserved": and_(NOT_KEPT, col(Comparison.reserved_at).is_not(None)),
    }
    left: ColumnElement[bool] = NOT_KEPT
    for reason, condition in _REASONS:
        filters[reason] = and_(left, condition)
        left = and_(left, condition.is_not(True))
    filters[_NO_OTHER_REASON] = left
    return await get_db_comparisons_counts(filters)


async def _count() -> FilterReport:
    comparisons = await _count_comparisons()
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
        excluded={
            reason: comparisons[reason]
            for reason in [*(reason for reason, _ in _REASONS), _NO_OTHER_REASON]
        },
        excluded_reserved=comparisons["excluded_reserved"],
        unsent_prompts=unsent_prompts,
    )


async def _accounts_to_erase() -> list[uuid.UUID]:
    async with get_session() as session:
        return list(
            (await session.exec(select(col(User.id)).where(_ACCOUNT_TO_ERASE))).all()
        )


async def _delete_unsent_prompts() -> None:
    async with get_session() as session:
        await session.execute(sa_delete(PromptCheckResult).where(_UNSENT_PROMPT))
        await session.commit()


async def filter_database(apply: bool = False) -> FilterReport:
    """Count what each rule matches and, with apply, remove it."""
    report = await _count()
    if apply:
        await _delete_unsent_prompts()
        await delete_conversations(NOT_KEPT)
        # Last: erasure updates the comparisons of the account, and by now
        # there are fewer of them.
        for user_id in await _accounts_to_erase():
            await erase_user_account(user_id)
    return report
