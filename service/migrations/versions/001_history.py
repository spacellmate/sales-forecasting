import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_date", sa.Date, nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("forecast", sa.JSON, nullable=False),
    )
    op.create_table(
        "calls",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("status", sa.Integer, nullable=False),
        sa.Column("elapsed_ms", sa.Float, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("calls")
    op.drop_table("predictions")
