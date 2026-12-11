"""
Send a built dataset to the destinations an instance configured.

The build is the same whatever the destinations are: one directory per
dataset, named after the dataset and not after any repository. Files are given
their published names as they are uploaded, so one build serves several
destinations without being copied.
"""

import logging
import uuid
from pathlib import Path

from sqlmodel import col, select

from utils.database.models.publish import (
    HuggingFaceConfig,
    PublishDestination,
    S3Config,
)
from utils.database.session import get_session
from utils.secrets import SecretUnreadableError

from .models import Datasets

logger = logging.getLogger("comparia.dataset")

# Local build directory and file base name, per dataset.
LOCAL_NAMES: dict[Datasets, str] = {
    "normal": "comparisons",
    "raw": "comparisons-raw",
    "reserved": "comparisons-reserved",
}

# What a dataset's repository adds to the configured path on Hugging Face.
HF_REPO_SUFFIXES: dict[Datasets, str] = {
    "normal": "",
    "raw": "-raw",
    "reserved": "-reserved",
}

# Files a build produces, as suffixes of the base name.
_SUFFIXES = (".parquet", "_samples.tsv", "_samples.jsonl")

# Published beside the data under their own name: the vocabulary the
# keyword_annotations columns refer to, and the models model_a|b refer to.
# Rewritten every run, so they never need sweeping.
_EXTRA_FILES = ("vote_tags.json", "models.json")

# The only files a run owns. Anything else on a destination belongs to whoever
# put it there: the dataset card, its images, a LICENSE, the repository's own
# .gitattributes. A run publishes data, it does not tidy other people's files.
_DATA_SUFFIXES = (".parquet", ".jsonl", ".tsv")

# Left to itself, minio cuts a file for the 10000 parts of AWS. Some S3 storages
# take 1000, Scaleway among them: 64 MiB carries 62 GiB in 1000 parts.
_S3_PART_SIZE = 64 * 1024 * 1024


class ExportError(Exception):
    """A run that cannot go ahead, or did not finish."""


class DestinationError(ExportError):
    """A destination that is missing, misconfigured, or refused the upload."""


class NotEnoughDiskError(ExportError):
    """Not enough room to build the datasets."""


async def enabled_destinations(
    destination_id: uuid.UUID | None = None,
) -> list[PublishDestination]:
    async with get_session() as session:
        query = select(PublishDestination).where(
            col(PublishDestination.enabled) == True  # noqa: E712
        )
        if destination_id is not None:
            query = query.where(col(PublishDestination.id) == destination_id)
        rows = await session.exec(query.order_by(col(PublishDestination.created_at)))
        return list(rows.all())


def _built_files(
    build_dir: Path, dataset: Datasets, published_base: str
) -> list[tuple[Path, str]]:
    """The files to send, each with the name it is published under."""
    base = LOCAL_NAMES[dataset]
    files = [
        (build_dir / f"{base}{suffix}", f"{published_base}{suffix}")
        for suffix in _SUFFIXES
        if (build_dir / f"{base}{suffix}").exists()
    ]
    if not files:
        raise DestinationError(f"nothing was built for the '{dataset}' dataset")
    files += [
        (build_dir / name, name) for name in _EXTRA_FILES if (build_dir / name).exists()
    ]
    return files


def _hf_repo(config: HuggingFaceConfig, dataset: Datasets) -> str:
    return config.repo_path + HF_REPO_SUFFIXES[dataset]


def _push_to_huggingface(
    config: HuggingFaceConfig, dataset: Datasets, build_dir: Path
) -> None:
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete, HfApi

    repo_id = _hf_repo(config, dataset)
    # The published files keep the repository's own name, the way they were
    # named when the repository path came from HF_PUSH_DATASET_PATH.
    published = repo_id.split("/")[-1]

    api = HfApi(token=config.token)
    if dataset == "raw":
        _require_closed_repo(config, dataset)
    else:
        # Only the open dataset is meant for everyone. A repository that already
        # exists keeps its visibility: this only decides how a new one starts.
        private = None if dataset == "normal" else True
        api.create_repo(repo_id, repo_type="dataset", private=private, exist_ok=True)

    operations: list = [
        CommitOperationAdd(path_in_repo=name, path_or_fileobj=str(path))
        for path, name in _built_files(build_dir, dataset, published)
    ]
    written = {op.path_in_repo for op in operations}
    # A data file this run did not write is a leftover from an earlier naming.
    # Left in place it would go on publishing comparisons this run held back,
    # which is the whole point of rebuilding from row zero every time.
    for stale in api.list_repo_files(repo_id, repo_type="dataset"):
        if stale not in written and stale.endswith(_DATA_SUFFIXES):
            operations.append(CommitOperationDelete(path_in_repo=stale))

    api.create_commit(
        repo_id,
        operations=operations,
        repo_type="dataset",
        commit_message=f"Update {dataset} dataset",
    )
    logger.info(f"Pushed the '{dataset}' dataset to '{repo_id}'.")


def _push_to_s3(config: S3Config, dataset: Datasets, build_dir: Path) -> str | None:
    """
    Upload the dataset, then remove the data files the upload did not replace.
    Returns a warning when that clean-up failed: the data is already there, so
    a key allowed to write but not to list or delete must not fail the run.
    """
    from minio import Minio

    client = Minio(
        config.endpoint,
        access_key=config.access_key,
        secret_key=config.secret_key,
        secure=config.secure,
        region=config.region,
    )
    base = config.prefix.strip("/")
    folder = f"{base}/{LOCAL_NAMES[dataset]}" if base else LOCAL_NAMES[dataset]

    written = set()
    for path, name in _built_files(build_dir, dataset, LOCAL_NAMES[dataset]):
        key = f"{folder}/{name}"
        client.fput_object(config.bucket, key, str(path), part_size=_S3_PART_SIZE)
        written.add(key)

    logger.info(f"Uploaded the '{dataset}' dataset to '{config.bucket}/{folder}'.")

    try:
        for obj in client.list_objects(
            config.bucket, prefix=f"{folder}/", recursive=True
        ):
            name = obj.object_name
            if name and name not in written and name.endswith(_DATA_SUFFIXES):
                client.remove_object(config.bucket, name)
    except Exception as exc:
        logger.warning(
            f"Uploaded to '{config.bucket}/{folder}' but could not remove old files: {exc}"
        )
        return f"old files were not removed: {exc}"
    return None


def _require_closed_repo(config: HuggingFaceConfig, dataset: Datasets) -> None:
    """
    Refuse the raw dataset on a repository anyone can read, before anything is
    sent: it holds every conversation, the held-back ones and the voter ids
    included.

    A private repository qualifies, and so does a public one gated with manual
    review, which is how the raw datasets have been shared with researchers.
    A gate anyone gets through by clicking does not. A repository that does
    not exist yet is created private, so the push finds it closed.
    """
    from huggingface_hub import HfApi
    from huggingface_hub.utils import RepositoryNotFoundError

    repo_id = _hf_repo(config, dataset)
    api = HfApi(token=config.token)
    try:
        info = api.repo_info(repo_id, repo_type="dataset")
    except RepositoryNotFoundError:
        api.create_repo(repo_id, repo_type="dataset", private=True)
        return
    if info.private or info.gated == "manual":
        return
    raise DestinationError(
        f"'{repo_id}' is readable by anyone, and the raw dataset holds every "
        "conversation: make the repository private or gated with manual review"
    )


def publish(
    destinations: list[PublishDestination], built: dict[Datasets, Path]
) -> list[str]:
    """
    Send every built dataset to every destination that asked for it. One
    destination failing does not stop the others, and the run still fails.
    Returns the warnings of the sendings that went through with something
    left undone.

    The raw dataset only goes to a closed Hugging Face repository. An S3 bucket is private unless its owner opened it, which the
    run cannot check.
    """
    failures: list[str] = []
    warnings: list[str] = []

    for destination in destinations:
        try:
            config = destination.parsed_config()
        except SecretUnreadableError as exc:
            logger.error(f"Cannot publish to '{destination.name}': {exc}")
            failures.append(f"{destination.name}: {exc}")
            continue
        for dataset, build_dir in built.items():
            # A destination that asked for a dataset this run did not build
            # simply does not receive it.
            if dataset not in destination.datasets:
                continue
            try:
                if isinstance(config, HuggingFaceConfig):
                    _push_to_huggingface(config, dataset, build_dir)
                elif warning := _push_to_s3(config, dataset, build_dir):
                    warnings.append(f"{destination.name} ({dataset}): {warning}")
            except Exception as exc:
                logger.exception(
                    f"Failed to send the '{dataset}' dataset to '{destination.name}'."
                )
                failures.append(f"{destination.name} ({dataset}): {exc}")

    if failures:
        raise DestinationError("; ".join(failures))
    return warnings
