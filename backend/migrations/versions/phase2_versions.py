"""Preserve existing profiles and carts with initial version zero."""
from alembic import op
import sqlalchemy as sa

revision = "phase2_versions"
down_revision = "3e1061354414"


def upgrade():
    op.add_column("users", sa.Column("profile_version", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("carts", sa.Column("version", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("carts", "version")
    op.drop_column("users", "profile_version")
