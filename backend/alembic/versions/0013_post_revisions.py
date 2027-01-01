"""增加文章历史版本。

只新增一张表，旧版本代码可以继续在新表结构上运行。
"""

import sqlalchemy as sa

from alembic import op

revision = "0013_post_revisions"
down_revision = "0012_portfolio_and_reading"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "post_revisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("content_md", sa.Text(), nullable=False),
        sa.Column("saved_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["post_id"],
            ["posts.id"],
            name="fk_post_revisions_post_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_post_revisions_post_id", "post_revisions", ["post_id"])


def downgrade() -> None:
    op.drop_index("ix_post_revisions_post_id", table_name="post_revisions")
    op.drop_table("post_revisions")
