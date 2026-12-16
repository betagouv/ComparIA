"""
The fonts migration keeps Marianne on an instance in use and starts an empty
one on Inter (no DB).
"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import pytest  # noqa: E402

migration = importlib.import_module(
    "utils.database.alembic.versions.a7c3e9f2b5d1_add_app_settings_fonts"
)


class Result:
    def __init__(self, value):
        self.value = value

    def scalar(self):
        return self.value


class Connection:
    def __init__(self, in_use):
        self.in_use = in_use

    def execute(self, statement):
        sql = str(statement)
        assert "FROM comparison" in sql
        assert "updated_by IS NOT NULL" in sql
        return Result(self.in_use)


class Operations:
    def __init__(self, in_use):
        self.connection = Connection(in_use)
        self.columns = {}

    def get_bind(self):
        return self.connection

    def add_column(self, table, column):
        assert table == "app_settings"
        self.columns[column.name] = column.server_default.arg

    def alter_column(self, table, column_name, server_default):
        assert server_default is None


@pytest.mark.parametrize(("in_use", "font"), [(True, "marianne"), (False, "inter")])
def test_existing_instances_keep_marianne_and_new_ones_start_on_inter(
    in_use, font, monkeypatch
):
    operations = Operations(in_use)
    monkeypatch.setattr(migration, "op", operations)

    migration.upgrade()

    assert operations.columns == {"heading_font": font, "text_font": font}
