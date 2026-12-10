import logging

from sqlalchemy import make_url

from backend.config import settings
from utils.database.migration_filter import filter_database

logger = logging.getLogger("comparia.db")


def _log(message: str) -> None:
    logger.info(f"[migration-filter] {message}")


async def filter_migration(apply: bool = False) -> None:
    """Remove from a copy of the database what must not move to a new platform.

    Dry run by default: prints what each rule matches and the rows each table
    loses. With --apply, deletes the text of the messages the prompt check
    stopped and the model answers no turn points at, deletes every comparison
    that is in neither the open nor the reserved dataset, with its turns,
    messages and check results, and erases every account but the admins'.

    Not for a live database: the conversations still waiting for their analysis
    are deleted too.
    """
    if not settings.COMPARIA_DB_URI:
        logger.warning("[migration-filter] COMPARIA_DB_URI is not set, nothing to do")
        return

    url = make_url(settings.COMPARIA_DB_URI)
    # Never the whole URI: it holds the password.
    _log(f"database: {url.database} on {url.host or url.query.get('host')}")

    report = await filter_database(apply=apply)
    erase, keep, delete = (
        ("erased", "kept", "deleted")
        if apply
        else ("would erase", "would keep", "would delete")
    )
    _log(
        f"accounts: {erase} {report.accounts} ({report.removed_accounts} already "
        f"removed by an admin), {report.admins} admins stay"
    )
    _log(
        f"comparisons: {keep} {report.published} published and "
        f"{report.reserved} reserved"
    )
    _log(
        f"comparisons: {delete} {sum(report.excluded.values())} "
        f"({report.excluded_reserved} of them reserved)"
    )
    for reason, count in report.excluded.items():
        _log(f"  {reason}: {count}")
    _log(f"unsent prompts: {delete} {report.unsent_prompts}")
    _log(f"rows {delete} per table:")
    for table, count in report.deleted_rows.items():
        _log(f"  {table}: {count}")
    _log("applied" if apply else "dry run, nothing changed")
