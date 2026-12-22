"""Add nullable snapshots for historical records and enforce one event per status."""
from alembic import op
import sqlalchemy as sa

revision = "order_snapshots"
down_revision = "seed_state"


def upgrade():
    op.add_column("orders", sa.Column("eta_minutes", sa.Integer(), nullable=True))
    op.add_column("orders", sa.Column("delivery_fee", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("order_items", sa.Column("dish_name", sa.String(), nullable=True))
    op.create_unique_constraint("uq_order_event_status", "order_events", ["order_id", "status"])


def downgrade():
    op.drop_constraint("uq_order_event_status", "order_events", type_="unique")
    op.drop_column("order_items", "dish_name")
    op.drop_column("orders", "delivery_fee")
    op.drop_column("orders", "eta_minutes")
