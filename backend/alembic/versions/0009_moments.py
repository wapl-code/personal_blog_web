"""创建动态和动态图片表。"""

from alembic import op
import sqlalchemy as sa

revision = "0009_moments"
down_revision = "0008_site_settings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "moments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "content",
            sa.Text(),
            server_default=sa.text("''"),
            nullable=False,
        ),
        sa.Column(
            "published_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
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
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_moments_published_at",
        "moments",
        ["published_at"],
        unique=False,
    )

    op.create_table(
        "moment_images",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("moment_id", sa.Integer(), nullable=False),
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
            name="fk_moment_images_media_id_media",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["moment_id"],
            ["moments.id"],
            name="fk_moment_images_moment_id_moments",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "moment_id",
            "media_id",
            name="uq_moment_images_moment_media",
        ),
    )
    op.create_index(
        "ix_moment_images_moment_id_sort_order",
        "moment_images",
        ["moment_id", "sort_order"],
        unique=False,
    )
    op.create_index(
        "ix_moment_images_media_id",
        "moment_images",
        ["media_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_moment_images_media_id", table_name="moment_images")
    op.drop_index(
        "ix_moment_images_moment_id_sort_order", table_name="moment_images"
    )
    op.drop_table("moment_images")
    op.drop_index("ix_moments_published_at", table_name="moments")
    op.drop_table("moments")
