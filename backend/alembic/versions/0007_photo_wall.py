"""创建照片墙图片表。"""

from alembic import op
import sqlalchemy as sa

revision = "0007_photo_wall"
down_revision = "0006_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "photo_wall_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("media_id", sa.Integer(), nullable=False),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["media_id"],
            ["media.id"],
            name="fk_photo_wall_items_media_id_media",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("media_id", name="uq_photo_wall_items_media_id"),
    )
    op.create_index(
        "ix_photo_wall_items_sort_order",
        "photo_wall_items",
        ["sort_order"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_photo_wall_items_sort_order", table_name="photo_wall_items"
    )
    op.drop_table("photo_wall_items")
