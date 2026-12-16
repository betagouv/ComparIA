import hashlib
import logging
from functools import lru_cache, wraps
from typing import Callable, Final, ParamSpec, TypeVar
from uuid import uuid4

import redis
from async_lru import alru_cache

from backend.config import settings

logger = logging.getLogger("languia")

P = ParamSpec("P")
RT = TypeVar("RT")

logger = logging.getLogger("comparia.redis")

REDIS_INSTANCE_PREFIX: Final[str] = (
    f"{settings.COMPARIA_INSTANCE_NAME}:" if settings.COMPARIA_INSTANCE_NAME else ""
)

# Redis keys (all namespaced by the instance prefix)
REDIS_COMPARISON_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}comparison:{{id}}"
REDIS_USER_CHAR_COUNT: Final[str] = f"{REDIS_INSTANCE_PREFIX}pricey_chars:{{key}}"
REDIS_BLOCKED_COUNT_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}guardrail_blocked:{{ip}}"
# Sorted sets of the times an IP started a conversation in a sliding hour: all
# of them, and those with one pair of models.
REDIS_CONVERSATIONS_IP_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}conversations_ip:{{ip}}"
)
REDIS_CONVERSATIONS_IP_MODELS_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}conversations_ip_models:{{ip}}:{{models}}"
)
# Sorted set of the times one long message was sent, by any session, in a
# sliding hour.
REDIS_REPEATED_PROMPT_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}repeated_prompt:{{digest}}"
)
REDIS_VOTE_COUNT_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}count"
REDIS_RANKING_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}rankings_and_prefs"
REDIS_LLM_RESPONSES_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}llm_cache:{{model_name}}:{{prompt_hash}}"
)
REDIS_ALTCHA_PREFIX: Final[str] = f"{REDIS_INSTANCE_PREFIX}altcha:"
# Comparisons a session started since its last vote.
REDIS_UNVOTED_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}unvoted:{{session}}"
REDIS_AUTH_EMAIL_REQ: Final[str] = f"{REDIS_INSTANCE_PREFIX}auth_email_req:{{ip}}"
REDIS_AUTH_OIDC_REQ: Final[str] = f"{REDIS_INSTANCE_PREFIX}auth_oidc_req:{{ip}}"
REDIS_ANONYMOUS_CONSENT_REQ: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}anonymous_consent_req:{{ip}}"
)
REDIS_AUTH_EMAIL_REQ_EMAIL: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}auth_email_req_email:{{email}}"
)
REDIS_AUTH_VERIFY_FAIL: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}auth_verify_fail:{{ip}}:{{email}}"
)
REDIS_AUTH_TOTP_FAIL: Final[str] = f"{REDIS_INSTANCE_PREFIX}auth_totp_fail:{{user}}"
# OIDC authorization `state`/`nonce` pairs, stored at initiation and consumed
# (deleted) on callback. Short TTL + NX-style write mirrors the Altcha replay
# pattern in backend/arena/captcha.py.
REDIS_OIDC_STATE_PREFIX: Final[str] = f"{REDIS_INSTANCE_PREFIX}oidc_state:"
REDIS_WEB_SEARCH_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}web_search_cache:{{prompt_hash}}"
)
REDIS_TOOLS_REJECTED_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}tools_rejected:{{model_hash}}"
)
REDIS_MCP_SCHEMAS_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}mcp_schemas:{{server_hash}}"
)
REDIS_TOOL_HEALTH_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}tool_health:{{tool_id}}"
REDIS_MAINTENANCE_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}maintenance_mode"
REDIS_LLMS_DATA_CACHE_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}llms_data"
REDIS_APP_SETTINGS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}app_settings"
REDIS_SUGGESTIONS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}suggestions"
REDIS_VOTE_TAGS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}vote_tags"
REDIS_SURVEY_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}survey_questions"
REDIS_STATISTICS_SUMMARY_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}statistics:summary:{{period}}"
)
REDIS_ADMIN_ACTIVITY_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}admin_activity:{{name}}:{{digest}}"
)
REDIS_PROMPT_CHECK_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check"
# Consecutive failures of the prompt check, written by the runner and read by
# the admin panel. A check that quietly stops working looks exactly like a
# check that passes everything, so the count has to be visible.
REDIS_CHECK_FAILURES_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check_failures"
# Set while the decision model counts as down: the check is skipped until it expires.
REDIS_CHECK_PAUSED_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check_paused"
# Set when OpenRouter refuses our key, cleared by the next call that works or by a
# new key from the admin panel.
REDIS_CHECK_KEY_REJECTED_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}prompt_check_key_rejected"
)
# Set while OpenRouter answers 402: the account or the key ran out of credits.
# Cleared the same way as the rejected key flag.
REDIS_CHECK_NO_CREDITS_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}prompt_check_no_credits"
)
# Messages the provider refused in a row, cleared by the next call that works.
# A provider that refuses everything shows on the admin panel without ever
# pausing the check, which a few crafted messages could otherwise do.
REDIS_CHECK_REFUSALS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check_refusals"
# Warnings a session sent anyway, in a rolling hour.
REDIS_SENT_WARNINGS_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}prompt_check_sent_warnings:{{session}}"
)
# Warnings shown to a user, counted for as long as a criterion stays on 'warn'. Denominator of the 'user_proceeded' flag stored on
# the turn: without it, only the people who sent anyway leave a trace.
REDIS_CHECK_WARNINGS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check_warnings"
# Prompt check scores of one prompt, keyed by the questions asked and the text. Lets
# a user warned about a message send it anyway without paying for a second check. Scores
# rather than decisions, so a check tightened meanwhile still applies.
REDIS_CHECK_SCORES_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}prompt_check_scores:{{questions_hash}}:{{prompt_hash}}"
)
# Calls to the decision model in flight on this instance, across every request,
# worker and replica: a sorted set of call stamps scored by when they lapse. One
# pool, since an instance calls with one key at a time.
REDIS_CHECK_CALLS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}prompt_check_calls"
# The same, for the publish run's analysis: its own pool, so a run never takes
# calls from visitors' prompt checks.
REDIS_ANALYSIS_CALLS_KEY: Final[str] = f"{REDIS_INSTANCE_PREFIX}analysis_calls"
REDIS_CHECK_WARNING_TOKEN_KEY: Final[str] = (
    f"{REDIS_INSTANCE_PREFIX}prompt_check_warning_token:{{token}}"
)


@lru_cache
def get_redis_client() -> redis.Redis:
    try:
        # Initialize Redis client
        client = redis.Redis(
            host=settings.COMPARIA_REDIS_HOST,
            port=6379,
            password=settings.COMPARIA_REDIS_PASSWORD,  # None keeps local dev unauthenticated
            decode_responses=True,  # returns strings instead of bytes
        )

        # Fail if we don't have a working redis
        if not (response := client.ping()):
            raise Exception(f"{response}")

        return client
    except Exception as e:
        raise Exception(f"Redis Connection Error: {e}")


def hash_content(content: str) -> str:
    """Normalize and hash content."""
    normalized = content.strip().lower()
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


def get_maintenance_mode() -> bool:
    return get_redis_client().get(REDIS_MAINTENANCE_KEY) == "1"


def maintenance_key_for_instance(instance: str) -> str:
    """Build the maintenance mode key for an arbitrary instance (fr, da, ...),
    regardless of the current process' own COMPARIA_INSTANCE_NAME."""
    return f"{instance}:maintenance_mode"


def redis_cache(redis_key: str, maxsize: int = 1) -> Callable[P, RT]:
    """
    Decorator to cache a function's result based on a key stored in redis.
    Used for caching data from database for example with a multiple instances
    cache invalidation mecanism.
    Use `invalidate_cache(redis_key)` to reset cache of all instances.
    """

    def decorator(func: Callable[P, RT]) -> Callable[P, RT]:
        @alru_cache(maxsize=maxsize)
        async def cached(
            cache_key: str | None, *args: P.args, **kwargs: P.kwargs
        ) -> RT:
            return await func(*args, **kwargs)

        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> RT:
            # On every calls, run the cached function with an added 'cache_key'
            # arg that, if different than last time, will not hit cache.
            cache_key = retrieve_or_set_cache_key(redis_key)
            return await cached(cache_key, *args, **kwargs)

        return wrapper

    return decorator


def retrieve_or_set_cache_key(redis_key: str) -> str:
    """
    Returns current 'redis_key' cache key if any or create one.
    Warning: If no redis, no cache mecanism.
    """
    try:
        client = get_redis_client()
        cache_key = client.get(redis_key)
        if not cache_key:
            # If no cache_key, create one.
            cache_key = invalidate_cache(redis_key)
        return cache_key
    except Exception as e:
        logger.warning(f"[CACHE] Error reading cache key '{redis_key}': {e}")
        # FIXME fallback to global variable cache key?
        # Fake key, cache will never be called
        return str(uuid4())


def invalidate_cache(redis_key: str) -> str:
    """
    Invalidate cache by updating the given 'redis_key' cache key.
    Every functions decorated with `@redis_cache(redis_key)` will be forced to
    recompute.
    """
    cache_key = str(uuid4())
    try:
        client = get_redis_client()
        client.setex(redis_key, 86400, cache_key)
        return cache_key
    except Exception as e:
        logger.warning(f"[CACHE] Error setting cache key '{redis_key}': {e}")
        return cache_key
