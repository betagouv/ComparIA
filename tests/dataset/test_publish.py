"""
Unit tests for sending a built dataset to destinations (no network, no DB).

    uv run pytest tests/dataset/test_publish.py
"""

import os
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

os.environ.setdefault("COMPARIA_DB_URI", "postgresql://x/y")
os.environ.setdefault("LOG_FORMAT", "JSON")

from utils.database.models.publish import PublishDestination  # noqa: E402
from utils.dataset import publish as publish_module  # noqa: E402
from utils.dataset.publish import (  # noqa: E402
    LOCAL_NAMES,
    DestinationError,
    _built_files,
    _hf_repo,
    publish,
)


def destination(name: str, config: dict, datasets: list[str]) -> PublishDestination:
    return PublishDestination(
        id=uuid.uuid4(),
        name=name,
        kind=config["kind"],
        config=config,
        datasets=datasets,
        enabled=True,
    )


HF = {"kind": "huggingface", "repo_path": "org/comparia", "token": "t"}
S3 = {
    "kind": "s3",
    "endpoint": "s3.example.org",
    "bucket": "datasets",
    "access_key": "a",
    "secret_key": "b",
}


def test_the_raw_dataset_goes_to_its_own_repository():
    config = destination("hf", HF, ["normal"]).parsed_config()
    assert _hf_repo(config, "normal") == "org/comparia"
    assert _hf_repo(config, "raw") == "org/comparia-raw"


def test_the_side_files_keep_their_own_name(tmp_path):
    for name in ("comparisons.parquet", "vote_tags.json", "models.json"):
        (tmp_path / name).write_text("x")

    files = {name for _, name in _built_files(tmp_path, "normal", "ai-arenaen")}

    assert files == {"ai-arenaen.parquet", "vote_tags.json", "models.json"}


def record(sent: list, kind: str):
    def push(config, dataset, build_dir):
        sent.append((kind, dataset, build_dir.name))

    return push


def test_each_destination_gets_the_datasets_it_asked_for(monkeypatch):
    sent: list = []
    monkeypatch.setattr(publish_module, "_push_to_huggingface", record(sent, "hf"))
    monkeypatch.setattr(publish_module, "_push_to_s3", record(sent, "s3"))

    built = {
        "normal": Path("/build") / LOCAL_NAMES["normal"],
        "raw": Path("/build") / LOCAL_NAMES["raw"],
    }
    publish(
        [
            destination("open", HF, ["normal"]),
            destination("private bucket", S3, ["normal", "raw"]),
        ],
        built,
    )

    assert sent == [
        ("hf", "normal", "comparisons"),
        ("s3", "normal", "comparisons"),
        ("s3", "raw", "comparisons-raw"),
    ]


def test_a_dataset_that_was_not_built_is_skipped(monkeypatch):
    sent: list = []
    monkeypatch.setattr(publish_module, "_push_to_huggingface", record(sent, "hf"))

    publish(
        [destination("open", HF, ["normal", "raw"])],
        {"normal": Path("/build") / LOCAL_NAMES["normal"]},
    )
    assert sent == [("hf", "normal", "comparisons")]


def test_one_destination_failing_does_not_hide_the_others(monkeypatch):
    sent: list = []

    def broken(config, dataset, build_dir):
        raise RuntimeError("401")

    monkeypatch.setattr(publish_module, "_push_to_huggingface", broken)
    monkeypatch.setattr(publish_module, "_push_to_s3", record(sent, "s3"))

    try:
        publish(
            [
                destination("open", HF, ["normal"]),
                destination("bucket", S3, ["normal"]),
            ],
            {"normal": Path("/build") / LOCAL_NAMES["normal"]},
        )
    except DestinationError as exc:
        assert "open (normal): 401" in str(exc)
    else:
        raise AssertionError("expected the run to fail")

    # The bucket still received its copy before the run was declared failed.
    assert sent == [("s3", "normal", "comparisons")]


class FakeHub:
    """Stands in for HfApi: records what was created and committed."""

    def __init__(self, public: set[str] | None = None):
        self.public = public or set()
        self.created: dict[str, bool | None] = {}
        self.committed: list[str] = []

    def __call__(self, token):
        return self

    def create_repo(self, repo_id, repo_type, private=None, exist_ok=False):
        self.created[repo_id] = private

    def repo_info(self, repo_id, repo_type):
        return SimpleNamespace(private=repo_id not in self.public, gated=False)

    def list_repo_files(self, repo_id, repo_type):
        return []

    def create_commit(self, repo_id, operations, repo_type, commit_message):
        self.committed.append(repo_id)


def push_with(monkeypatch, hub: FakeHub, dataset: str, build_dir: Path):
    import huggingface_hub

    for name in LOCAL_NAMES.values():
        (build_dir / f"{name}.parquet").write_text("x")
    monkeypatch.setattr(huggingface_hub, "HfApi", hub)
    config = destination("hf", HF, ["normal", "raw"]).parsed_config()
    publish_module._push_to_huggingface(config, dataset, build_dir)


def test_the_open_dataset_repository_is_created_as_before(monkeypatch, tmp_path):
    hub = FakeHub()
    push_with(monkeypatch, hub, "normal", tmp_path)
    assert hub.created == {"org/comparia": None}
    assert hub.committed == ["org/comparia"]


def test_the_raw_dataset_never_goes_to_a_public_repository(monkeypatch, tmp_path):
    hub = FakeHub(public={"org/comparia-raw"})
    try:
        push_with(monkeypatch, hub, "raw", tmp_path)
    except DestinationError as error:
        assert "org/comparia-raw" in str(error)
    else:
        raise AssertionError("pushed the raw dataset to a public repository")
    assert hub.committed == []


def test_a_large_file_stays_within_the_parts_of_scaleway(monkeypatch, tmp_path):
    from minio.helpers import get_part_info

    (tmp_path / "comparisons.parquet").write_text("x")
    part_sizes: list[int] = []

    class Client:
        def __init__(self, *args, **kwargs):
            pass

        def fput_object(self, bucket, key, path, part_size=0):
            part_sizes.append(part_size)

        def list_objects(self, bucket, prefix, recursive):
            return []

    monkeypatch.setattr("minio.Minio", Client)

    config = destination("s3", S3, ["normal"]).parsed_config()
    publish_module._push_to_s3(config, "normal", tmp_path)

    # Scaleway takes 1000 parts, where minio sizes them for the 10000 of AWS.
    _, parts = get_part_info(40 * 1024**3, part_sizes[0])
    assert parts <= 1000


class Bucket:
    """Stands in for minio.Minio: a key that can write, and maybe not list."""

    can_list = True
    can_write = True

    def __init__(self, *args, **kwargs):
        self.uploaded: list[str] = []

    def fput_object(self, bucket, key, path, part_size=0):
        if not self.can_write:
            raise RuntimeError("AccessDenied")
        self.uploaded.append(key)

    def list_objects(self, bucket, prefix, recursive):
        if not self.can_list:
            raise RuntimeError("AccessDenied")
        return []


def test_old_files_left_on_a_bucket_do_not_fail_the_run(monkeypatch, tmp_path):
    (tmp_path / "comparisons-reserved.parquet").write_text("x")
    monkeypatch.setattr(Bucket, "can_list", False)
    monkeypatch.setattr("minio.Minio", Bucket)

    warnings = publish(
        [destination("partner", S3, ["reserved"])],
        {"reserved": tmp_path},
    )

    assert warnings == ["partner (reserved): old files were not removed: AccessDenied"]


def test_a_bucket_that_refuses_the_upload_still_fails_the_run(monkeypatch, tmp_path):
    (tmp_path / "comparisons-reserved.parquet").write_text("x")
    monkeypatch.setattr(Bucket, "can_write", False)
    monkeypatch.setattr("minio.Minio", Bucket)

    try:
        publish([destination("partner", S3, ["reserved"])], {"reserved": tmp_path})
    except DestinationError as exc:
        assert "partner (reserved): AccessDenied" in str(exc)
    else:
        raise AssertionError("expected the run to fail")
