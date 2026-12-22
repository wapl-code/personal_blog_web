"""增加站点设置字段。"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0008_site_settings"
down_revision = "0007_photo_wall"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("site", sa.Column("display_name", sa.String(length=80), nullable=True))
    op.add_column("site", sa.Column("bio", sa.String(length=200), nullable=True))
    op.add_column("site", sa.Column("avatar_url", sa.String(length=500), nullable=True))
    op.add_column(
        "site",
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("site", sa.Column("social_links", JSONB(), nullable=True))
    op.add_column("site", sa.Column("footer_links", JSONB(), nullable=True))
    op.add_column("site", sa.Column("status_badges", JSONB(), nullable=True))
    op.add_column("site", sa.Column("about_markdown", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("site", "about_markdown")
    op.drop_column("site", "status_badges")
    op.drop_column("site", "footer_links")
    op.drop_column("site", "social_links")
    op.drop_column("site", "started_at")
    op.drop_column("site", "avatar_url")
    op.drop_column("site", "bio")
    op.drop_column("site", "display_name")
