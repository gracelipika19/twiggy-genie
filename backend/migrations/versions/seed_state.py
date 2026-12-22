"""Store the catalogue fingerprint independently of application rows."""
from alembic import op
import sqlalchemy as sa

revision = "seed_state"
down_revision = "phase2_versions"


def upgrade():
    op.create_table("seed_state", sa.Column("id", sa.Integer(), primary_key=True),
                    sa.Column("fingerprint", sa.String(), nullable=False))


def downgrade():
    op.drop_table("seed_state")
