"""Add login attempt windows shared across gateway workers."""

import sqlalchemy as sa
from alembic import op

revision = "0006_auth_attempt_windows"
down_revision = "0005_github_identities"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_attempt_windows",
        sa.Column("key", sa.String(96), primary_key=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_index("ix_auth_attempt_windows_expires_at", "auth_attempt_windows", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_auth_attempt_windows_expires_at", table_name="auth_attempt_windows")
    op.drop_table("auth_attempt_windows")
