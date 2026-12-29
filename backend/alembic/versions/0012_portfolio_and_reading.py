"""增加公开阅读、登录页介绍、项目履历字段和清理任务所需索引。

只新增列和索引，旧版本代码可以继续在新表结构上运行。
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0012_portfolio_and_reading"
down_revision = "0011_account_profile"
branch_labels = None
depends_on = None


def _json_list(name: str) -> sa.Column:
    return sa.Column(
        name,
        postgresql.JSONB(),
        nullable=False,
        server_default=sa.text("'[]'::jsonb"),
    )


def upgrade() -> None:
    op.add_column("site", sa.Column("login_intro", sa.String(length=300), nullable=True))
    op.add_column("site", _json_list("public_sections"))
    op.add_column("projects", _json_list("tech_stack"))
    op.add_column("projects", sa.Column("role", sa.String(length=80), nullable=True))
    op.add_column("projects", sa.Column("period", sa.String(length=60), nullable=True))
    op.create_index(
        "ix_auth_rate_limits_window_started_at",
        "auth_rate_limits",
        ["window_started_at"],
    )
    op.create_index("ix_email_codes_created_at", "email_codes", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_email_codes_created_at", table_name="email_codes")
    op.drop_index("ix_auth_rate_limits_window_started_at", table_name="auth_rate_limits")
    op.drop_column("projects", "period")
    op.drop_column("projects", "role")
    op.drop_column("projects", "tech_stack")
    op.drop_column("site", "public_sections")
    op.drop_column("site", "login_intro")
