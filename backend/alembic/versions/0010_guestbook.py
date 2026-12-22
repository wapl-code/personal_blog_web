"""创建留言板表。"""

from alembic import op
import sqlalchemy as sa

revision = "0010_guestbook"
down_revision = "0009_moments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "guestbook_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'pending'"),
            nullable=False,
        ),
        sa.Column("admin_reply", sa.Text(), nullable=True),
        sa.Column(
            "replied_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved')",
            name="ck_guestbook_messages_status",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_guestbook_messages_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_guestbook_messages_status_created_at",
        "guestbook_messages",
        ["status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_guestbook_messages_user_id",
        "guestbook_messages",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_guestbook_messages_user_id", table_name="guestbook_messages"
    )
    op.drop_index(
        "ix_guestbook_messages_status_created_at", table_name="guestbook_messages"
    )
    op.drop_table("guestbook_messages")
