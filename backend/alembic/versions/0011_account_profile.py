"""增加用户头像字段。"""

from alembic import op
import sqlalchemy as sa

revision = "0011_account_profile"
down_revision = "0010_guestbook"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("avatar_stored_name", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "avatar_stored_name")
