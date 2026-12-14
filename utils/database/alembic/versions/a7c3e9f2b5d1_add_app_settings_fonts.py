"""add_app_settings_fonts

An instance that already holds conversations, or whose admin has saved its
settings, keeps Marianne, the font it has always shown. A fresh one starts on
Inter: Marianne is reserved for French state services.

Revision ID: a7c3e9f2b5d1
Revises: c5e2a9d7f413
Create Date: 2026-12-14 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7c3e9f2b5d1"
down_revision: Union[str, Sequence[str], None] = "c5e2a9d7f413"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COLUMNS = ("heading_font", "text_font")


def upgrade() -> None:
    connection = op.get_bind()
    # The settings row is seeded on every database, so a save is what shows
    # an admin has been at work.
    in_use = connection.execute(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM comparison) OR EXISTS "
            "(SELECT 1 FROM app_settings WHERE updated_by IS NOT NULL)"
        )
    ).scalar()
    font = "marianne" if in_use else "inter"
    for column_name in COLUMNS:
        op.add_column(
            "app_settings",
            sa.Column(
                column_name,
                sqlmodel.sql.sqltypes.AutoString(),
                nullable=False,
                server_default=font,
            ),
        )
        op.alter_column("app_settings", column_name, server_default=None)


def downgrade() -> None:
    for column_name in reversed(COLUMNS):
        op.drop_column("app_settings", column_name)
