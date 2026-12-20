"""创建站点信息并沿用现有侧栏文案。"""

from alembic import op
import sqlalchemy as sa

revision = "0001_site"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    site = op.create_table(
        "site",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("subtitle", sa.String(150), nullable=False),
    )
    op.bulk_insert(
        site,
        [{"id": 1, "title": "wapl 的小站", "subtitle": "WAPL · ORBIT LOG"}],
    )


def downgrade() -> None:
    op.drop_table("site")
