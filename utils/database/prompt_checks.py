import logging
import uuid
from datetime import datetime, timedelta
from typing import NamedTuple

from sqlmodel import col, func, select

from backend.config import settings
from utils.database.encrypted import UnreadableSecret
from utils.database.models.prompt_check import (
    DEFAULT_CRITERIA,
    PromptCheck,
    PromptCheckResult,
)
from utils.database.session import get_session
from utils.storage.redis import (
    REDIS_CHECK_FAILURES_KEY,
    REDIS_CHECK_KEY_REJECTED_KEY,
    REDIS_CHECK_NO_CREDITS_KEY,
    REDIS_CHECK_REFUSALS_KEY,
    REDIS_CHECK_WARNINGS_KEY,
    REDIS_PROMPT_CHECK_KEY,
    get_redis_client,
    invalidate_cache,
    redis_cache,
)

logger = logging.getLogger("comparia.db")

# Consecutive failures after which the admin panel calls the check unhealthy.
# Past a few more, the model counts as down and messages go through unchecked, so
# the panel has to say so.
UNHEALTHY_AFTER_FAILURES = 3

# Used before the migration has run and when there is no database at all, so
# the admin panel and the arena see the same shape either way.
_DEFAULT = PromptCheck(id=1, criteria=[dict(c) for c in DEFAULT_CRITERIA])


class ConversationCaps(NamedTuple):
    """Conversations one IP may start in a sliding hour; 0 turns a cap off."""

    per_ip: int
    same_models: int


def conversation_caps(check: PromptCheck) -> ConversationCaps:
    """The conversation caps in force. What an admin set wins; otherwise the
    settings default applies."""
    per_ip = check.conversations_per_ip_per_hour
    same_models = check.conversations_same_models_per_ip_per_hour
    return ConversationCaps(
        per_ip=(
            settings.RATELIMIT_CONVERSATIONS_PER_IP_PER_HOUR
            if per_ip is None
            else per_ip
        ),
        same_models=(
            settings.RATELIMIT_CONVERSATIONS_SAME_MODELS_PER_IP_PER_HOUR
            if same_models is None
            else same_models
        ),
    )


def decision_api_key(
    stored: str | UnreadableSecret | None, api_base: str | None
) -> str | UnreadableSecret | None:
    """The stored key, else OPENROUTER_API_KEY on OpenRouter only: the
    environment's key is never sent to another provider."""
    if stored:
        return stored
    return None if api_base else settings.OPENROUTER_API_KEY or None


def forget_key_on_new_address(patch: dict, stored_base: str | None) -> dict:
    """A key belongs to the address it was typed for. When a save moves the
    check to another address without a new key, drop the stored one rather
    than send it to the new provider."""
    moved = "api_base" in patch and (patch["api_base"] or None) != (stored_base or None)
    if moved and "api_key" not in patch:
        return patch | {"api_key": None}
    return patch


@redis_cache(REDIS_PROMPT_CHECK_KEY)
async def get_prompt_check() -> PromptCheck:
    if not settings.COMPARIA_DB_URI:
        return _DEFAULT
    async with get_session() as session:
        return await session.get(PromptCheck, 1) or _DEFAULT


async def update_prompt_check(patch: dict, updated_by: uuid.UUID) -> PromptCheck:
    async with get_session() as session:
        row = await session.get(PromptCheck, 1)
        if not row:
            row = PromptCheck(id=1, criteria=[dict(c) for c in DEFAULT_CRITERIA])

        patch = forget_key_on_new_address(patch, row.api_base)
        for key, value in patch.items():
            setattr(row, key, value)
        row.updated_at = datetime.now()
        row.updated_by = updated_by

        session.add(row)
        await session.commit()
        await session.refresh(row)

    invalidate_cache(REDIS_PROMPT_CHECK_KEY)
    if "api_key" in patch:
        # The flag describes the old key. Left set, the panel would keep
        # calling the new one rejected until a visitor's message proved it.
        try:
            client = get_redis_client()
            client.delete(REDIS_CHECK_KEY_REJECTED_KEY)
            client.delete(REDIS_CHECK_NO_CREDITS_KEY)
        except Exception as e:
            logger.warning(f"[PROMPT CHECK] Cannot clear the key flags: {e}")
    return row


async def save_prompt_check_result(check: PromptCheckResult) -> PromptCheckResult:
    """Insert the result, or overwrite the one it took the id of: a message
    sent anyway replaces the record of its warning."""
    async with get_session() as session:
        saved = await session.merge(check)
        await session.commit()
        await session.refresh(saved)

    return saved


def _read_counter(key: str, what: str) -> int:
    """Read defensively: no redis, or no key, means nothing has happened yet."""
    try:
        value = get_redis_client().get(key)
        return int(value) if value else 0
    except Exception as e:
        logger.warning(f"[PROMPT CHECK] Cannot read {what}: {e}")
        return 0


def get_warnings_shown() -> int:
    return _read_counter(REDIS_CHECK_WARNINGS_KEY, "warnings shown")


def get_consecutive_failures() -> int:
    return _read_counter(REDIS_CHECK_FAILURES_KEY, "consecutive failures")


def get_consecutive_refusals() -> int:
    return _read_counter(REDIS_CHECK_REFUSALS_KEY, "consecutive refusals")


def is_key_rejected() -> bool:
    return _read_counter(REDIS_CHECK_KEY_REJECTED_KEY, "rejected key flag") > 0


def is_out_of_credits() -> bool:
    return _read_counter(REDIS_CHECK_NO_CREDITS_KEY, "no credits flag") > 0


# Every decision a check can reach, so a quiet week still reports each bucket
# instead of dropping the ones at zero. Mirrors PromptCheckResult.decision in
# backend/arena/checks.py, which cannot be imported here: it imports this module.
DECISIONS = ("pass", "logged", "warned", "blocked", "error", "skipped")

STATS_PERIODS = {
    "7d": (7, "day"),
    "30d": (30, "day"),
    "90d": (90, "day"),
    "365d": (365, "week"),
    "all": (None, "month"),
}


def _next_bucket(value: datetime, bucket: str) -> datetime:
    if bucket == "day":
        return value + timedelta(days=1)
    if bucket == "week":
        return value + timedelta(days=7)
    year = value.year + (1 if value.month == 12 else 0)
    month = 1 if value.month == 12 else value.month + 1
    return value.replace(year=year, month=month)


async def get_prompt_check_stats(period: str = "all") -> dict:
    """Historical total and period-filtered activity for the admin dashboard."""
    if period not in STATS_PERIODS:
        period = "all"
    days, bucket = STATS_PERIODS[period]
    now = datetime.now()
    since = now - timedelta(days=days) if days is not None else None
    stats: dict = {
        "period": period,
        "bucket": bucket,
        "historical_total": 0,
        "total": 0,
        "by_decision": {decision: 0 for decision in DECISIONS},
        "by_criterion": {},
        "timeline": [],
    }
    if not settings.COMPARIA_DB_URI:
        return stats

    where = [col(PromptCheckResult.created_at) >= since] if since else []
    decision = col(PromptCheckResult.decision)
    triggered = (
        select(
            func.jsonb_object_keys(col(PromptCheckResult.triggered)).label("name"),
            decision.label("decision"),
        )
        .where(*where)
        .subquery()
    )
    bucket_start = func.date_trunc(bucket, col(PromptCheckResult.created_at)).label(
        "bucket"
    )

    async with get_session() as session:
        historical_total = (
            await session.exec(select(func.count(col(PromptCheckResult.id))))
        ).one()
        by_decision = (
            await session.exec(
                select(decision.label("decision"), func.count().label("count"))
                .where(*where)
                .group_by(decision)
            )
        ).all()
        by_criterion = (
            await session.exec(
                select(
                    triggered.c.name,
                    triggered.c.decision,
                    func.count().label("count"),
                ).group_by(
                    triggered.c.name,
                    triggered.c.decision,
                )
            )
        ).all()
        timeline = (
            await session.exec(
                select(bucket_start, decision.label("decision"), func.count())
                .where(*where)
                .group_by(bucket_start, decision)
                .order_by(bucket_start)
            )
        ).all()

    stats["historical_total"] = historical_total
    for name, count in by_decision:
        stats["by_decision"][name] = count
    stats["total"] = sum(stats["by_decision"].values())
    for key, name, count in by_criterion:
        stats["by_criterion"].setdefault(key, {decision: 0 for decision in DECISIONS})[
            name
        ] = count

    buckets: dict[datetime, dict[str, int]] = {}
    for start, name, count in timeline:
        buckets.setdefault(start, {decision: 0 for decision in DECISIONS})[name] = count
    if buckets:
        cursor = min(buckets)
        end = max(buckets)
        while cursor <= end:
            counts = buckets.get(cursor, {decision: 0 for decision in DECISIONS})
            stats["timeline"].append(
                {"date": cursor.date().isoformat(), "by_decision": counts}
            )
            cursor = _next_bucket(cursor, bucket)
    return stats
