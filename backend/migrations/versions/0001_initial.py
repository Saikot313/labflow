import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lab_results",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("patient_code", sa.String(32), nullable=False),
        sa.Column("test_code", sa.String(16), nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("unit", sa.String(16), nullable=False),
        sa.Column("flag", sa.String(16), nullable=False),
        sa.Column("issues", sa.JSON, nullable=False),
        sa.Column("delta_percent", sa.Float, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_lab_results_id", "lab_results", ["id"])
    op.create_index("ix_lab_results_patient_code", "lab_results", ["patient_code"])
    op.create_index("ix_lab_results_test_code", "lab_results", ["test_code"])

    op.create_table(
        "queue_tokens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("counter", sa.String(16), nullable=False),
        sa.Column("token_no", sa.Integer, nullable=False),
        sa.Column("status", sa.String(16)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("called_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_queue_tokens_id", "queue_tokens", ["id"])
    op.create_index("ix_queue_tokens_counter", "queue_tokens", ["counter"])
    op.create_index("ix_queue_tokens_status", "queue_tokens", ["status"])


def downgrade():
    op.drop_table("queue_tokens")
    op.drop_table("lab_results")