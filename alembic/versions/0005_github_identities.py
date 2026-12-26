"""Store GitHub account IDs independently of email addresses."""

import sqlalchemy as sa
from alembic import op

revision = "0005_github_identities"
down_revision = "0004_session_active_project_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "github_identities",
        sa.Column("github_user_id", sa.String(32), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
    )


def downgrade() -> None:
    op.drop_table("github_identities")
