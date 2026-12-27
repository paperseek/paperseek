"""Persist search consent before the first external request."""
from alembic import op
import sqlalchemy as sa

revision = "0014_verification_plan"
down_revision = "0013_verification_history"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("verifications", sa.Column("plan", sa.Text()))


def downgrade():
    op.drop_column("verifications", "plan")
