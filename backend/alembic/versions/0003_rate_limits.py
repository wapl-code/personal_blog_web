"""创建认证限流计数表。"""

from alembic import op
import sqlalchemy as sa

revision = "0003_rate_limits"
down_revision = "0002_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_rate_limits",
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("key_hash"),
        sa.CheckConstraint("count >= 0", name="ck_auth_rate_limits_count"),
    )


def downgrade() -> None:
    op.drop_table("auth_rate_limits")
