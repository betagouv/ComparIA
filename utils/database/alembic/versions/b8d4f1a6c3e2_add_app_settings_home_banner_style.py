"""add_app_settings_home_banner_style

Banners written so far were shown as warnings, and stay so.

Revision ID: b8d4f1a6c3e2
Revises: a7c3e9f2b5d1
Create Date: 2026-12-22 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8d4f1a6c3e2"
down_revision: Union[str, Sequence[str], None] = "a7c3e9f2b5d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "app_settings",
        sa.Column(
            "home_banner_style", sa.String(), nullable=False, server_default="warning"
        ),
    )
    op.alter_column("app_settings", "home_banner_style", server_default=None)


def downgrade() -> None:
    op.drop_column("app_settings", "home_banner_style")
