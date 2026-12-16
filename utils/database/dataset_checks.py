import uuid
from datetime import datetime
from typing import NamedTuple

from backend.config import settings
from utils.database.encrypted import UnreadableSecret
from utils.database.models.dataset_check import DEFAULT_CRITERIA, DatasetCheck
from utils.database.prompt_checks import (
    decision_api_key,
    forget_key_on_new_address,
    get_prompt_check,
)
from utils.database.session import get_session

# Used before the migration has run and when there is no database at all.
_DEFAULT = DatasetCheck(id=1, criteria=[dict(c) for c in DEFAULT_CRITERIA])


async def get_dataset_check() -> DatasetCheck:
    if not settings.COMPARIA_DB_URI:
        return _DEFAULT
    async with get_session() as session:
        return await session.get(DatasetCheck, 1) or _DEFAULT


async def update_dataset_check(patch: dict, updated_by: uuid.UUID) -> DatasetCheck:
    async with get_session() as session:
        row = await session.get(DatasetCheck, 1)
        if not row:
            row = DatasetCheck(id=1, criteria=[dict(c) for c in DEFAULT_CRITERIA])

        patch = forget_key_on_new_address(patch, row.api_base)
        for key, value in patch.items():
            setattr(row, key, value)
        row.updated_at = datetime.now()
        row.updated_by = updated_by

        session.add(row)
        await session.commit()
        await session.refresh(row)
    return row


class DecisionAPI(NamedTuple):
    # None for OpenRouter.
    base: str | None
    key: str | UnreadableSecret | None


async def dataset_check_api(check: DatasetCheck) -> DecisionAPI:
    """The address and key the analysis calls with: its own when it has either,
    else the prompt check's, so a key never goes to an address it was not
    entered for. A stored key no encryption key opens is returned as is, so
    the caller fails on it rather than quietly trying another.
    """
    source = check if check.api_base or check.api_key else await get_prompt_check()
    return DecisionAPI(
        source.api_base, decision_api_key(source.api_key, source.api_base)
    )
