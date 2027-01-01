"""add last_seen_version to users

Revision ID: a9d1e3c5b7f2
Revises: f7c2a9d4e8b1
Create Date: 2027-01-01 14:30:00.000000

What's New: the newest app version whose release notes the account has closed. Left null for
the existing account, so the first start after this upgrade shows this version's notes once.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9d1e3c5b7f2'
down_revision: Union[str, None] = 'f7c2a9d4e8b1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "last_seen_version",
                sa.String(length=32),
                nullable=True,
                comment="Newest app version whose What's New was closed; null = an install from before What's New",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("last_seen_version")
