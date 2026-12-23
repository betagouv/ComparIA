"""add check api base

Revision ID: 0e694ca8dc6b
Revises: b8d4f1a6c3e2
Create Date: 2026-12-15 17:49:54.327628

"""

from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0e694ca8dc6b"
down_revision: Union[str, Sequence[str], None] = "b8d4f1a6c3e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Empty, the checks keep asking OpenRouter, as before.
    for table in ("prompt_check", "dataset_check"):
        op.add_column(
            table,
            sa.Column("api_base", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        )


def downgrade() -> None:
    for table in ("prompt_check", "dataset_check"):
        op.drop_column(table, "api_base")
