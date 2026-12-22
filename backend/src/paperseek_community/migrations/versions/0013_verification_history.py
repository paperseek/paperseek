"""Keep verification progress independently of searches and uploaded files."""
from alembic import op
import sqlalchemy as sa

revision = "0013_verification_history"
down_revision = "0012_concurrent_runs"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "verifications",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("paper_count", sa.Integer(), nullable=False),
        sa.Column("use_model", sa.Boolean(), nullable=False),
    )
    op.create_index("idx_verifications_created", "verifications", ["created_at", "id"])
    op.create_table(
        "verification_rows",
        sa.Column("batch", sa.Text(), sa.ForeignKey("verifications.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("number", sa.Integer(), primary_key=True),
        sa.Column("citation", sa.Text(), nullable=False),
        sa.Column("result", sa.Text()),
    )


def downgrade():
    if op.get_bind().execute(sa.text("SELECT 1 FROM verifications LIMIT 1")).first():
        raise RuntimeError("Export and remove saved verification records before downgrading.")
    op.drop_table("verification_rows")
    op.drop_table("verifications")
