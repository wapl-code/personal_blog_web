"""创建项目表。"""

from alembic import op
import sqlalchemy as sa

revision = "0005_projects"
down_revision = "0004_posts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("slug", sa.String(length=200), nullable=False),
        sa.Column(
            "summary",
            sa.String(length=500),
            server_default=sa.text("''"),
            nullable=False,
        ),
        sa.Column(
            "description_md",
            sa.Text(),
            server_default=sa.text("''"),
            nullable=False,
        ),
        sa.Column("cover_url", sa.String(length=500), nullable=True),
        sa.Column("demo_url", sa.String(length=500), nullable=True),
        sa.Column("repo_url", sa.String(length=500), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'draft'"),
            nullable=False,
        ),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.UniqueConstraint("slug", name="uq_projects_slug"),
        sa.CheckConstraint(
            "status IN ('draft', 'published')",
            name="ck_projects_status",
        ),
        sa.CheckConstraint("sort_order >= 0", name="ck_projects_sort_order"),
    )
    op.create_index(
        "ix_projects_status_sort_order",
        "projects",
        ["status", "sort_order"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_projects_status_sort_order", table_name="projects")
    op.drop_table("projects")
