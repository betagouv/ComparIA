"""add publish_run warning

Revision ID: 977d556fe887
Revises: c5e2a9d7f413
Create Date: 2026-12-11 11:41:30.453199

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "977d556fe887"
down_revision: Union[str, Sequence[str], None] = "c5e2a9d7f413"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("publish_run", sa.Column("warning", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("publish_run", "warning")
