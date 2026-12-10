"""merge matomo settings and tool translation migrations

Revision ID: 1ab4fd28fd0c
Revises: b3f4a9c27d15, 749d5c26a652
Create Date: 2026-12-10 16:40:13.643849

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '1ab4fd28fd0c'
down_revision: Union[str, Sequence[str], None] = ('b3f4a9c27d15', '749d5c26a652')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
