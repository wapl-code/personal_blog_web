from datetime import UTC, datetime

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, defer

from app.models import Project
from app.schemas.projects import ProjectDetail, ProjectSummary, ProjectUpsert


class ProjectSlugConflict(Exception):
    pass


class ProjectStale(Exception):
    pass


def _slug_taken(
    session: Session, slug: str, exclude_id: int | None = None
) -> bool:
    statement = select(Project.id).where(Project.slug == slug)
    if exclude_id is not None:
        statement = statement.where(Project.id != exclude_id)
    return session.scalar(statement) is not None


def create_project(session: Session, data: ProjectUpsert) -> Project:
    if _slug_taken(session, data.slug):
        raise ProjectSlugConflict()
    project = Project(
        title=data.title,
        slug=data.slug,
        summary=data.summary,
        description_md=data.description_md,
        cover_url=data.cover_url,
        demo_url=data.demo_url,
        repo_url=data.repo_url,
        tech_stack=data.tech_stack or [],
        role=data.role or None,
        period=data.period or None,
        status=data.status,
        sort_order=data.sort_order,
        published_at=datetime.now(UTC) if data.status == "published" else None,
    )
    session.add(project)
    session.commit()
    session.refresh(project)
    return project


def update_project(
    session: Session, project: Project, data: ProjectUpsert
) -> Project:
    """project 要用 get_project(..., for_update=True) 取得，版本比较才可靠。"""
    if (
        data.expected_updated_at is not None
        and data.expected_updated_at != project.updated_at
    ):
        raise ProjectStale()
    if _slug_taken(session, data.slug, exclude_id=project.id):
        raise ProjectSlugConflict()
    project.title = data.title
    project.slug = data.slug
    project.summary = data.summary
    project.description_md = data.description_md
    project.cover_url = data.cover_url
    project.demo_url = data.demo_url
    project.repo_url = data.repo_url
    if data.tech_stack is not None:
        project.tech_stack = data.tech_stack
    if "role" in data.model_fields_set:
        project.role = data.role or None
    if "period" in data.model_fields_set:
        project.period = data.period or None
    project.status = data.status
    project.sort_order = data.sort_order
    if data.status == "published" and project.published_at is None:
        project.published_at = datetime.now(UTC)
    project.updated_at = func.clock_timestamp()
    session.commit()
    session.refresh(project)
    return project


def delete_project(session: Session, project: Project) -> None:
    session.delete(project)
    session.commit()


def get_project(
    session: Session, project_id: int, *, for_update: bool = False
) -> Project | None:
    query = select(Project).where(Project.id == project_id)
    if for_update:
        query = query.with_for_update()
    return session.scalar(query)


def get_published_project(session: Session, slug: str) -> Project | None:
    return session.scalar(
        select(Project).where(
            Project.slug == slug,
            Project.status == "published",
        )
    )


def _list_projects(
    session: Session,
    conditions: list[ColumnElement[bool]],
    order_by: list[ColumnElement],
    page: int,
    page_size: int,
) -> tuple[list[Project], int]:
    total = (
        session.scalar(select(func.count()).select_from(Project).where(*conditions))
        or 0
    )
    items = session.scalars(
        select(Project)
        .options(defer(Project.description_md, raiseload=True))
        .where(*conditions)
        .order_by(*order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def list_published_projects(
    session: Session, page: int, page_size: int
) -> tuple[list[Project], int]:
    return _list_projects(
        session,
        [Project.status == "published"],
        [Project.sort_order.asc(), Project.id.desc()],
        page,
        page_size,
    )


def list_admin_projects(
    session: Session, page: int, page_size: int
) -> tuple[list[Project], int]:
    return _list_projects(
        session,
        [],
        [Project.updated_at.desc(), Project.id.desc()],
        page,
        page_size,
    )


def to_project_summary(project: Project) -> ProjectSummary:
    tech_stack = project.tech_stack if isinstance(project.tech_stack, list) else []
    return ProjectSummary(
        id=project.id,
        title=project.title,
        slug=project.slug,
        summary=project.summary,
        cover_url=project.cover_url,
        demo_url=project.demo_url,
        repo_url=project.repo_url,
        tech_stack=[item for item in tech_stack if isinstance(item, str)],
        role=project.role,
        period=project.period,
        status=project.status,
        sort_order=project.sort_order,
        published_at=project.published_at,
        updated_at=project.updated_at,
    )


def to_project_detail(project: Project) -> ProjectDetail:
    summary = to_project_summary(project)
    return ProjectDetail(
        **summary.model_dump(),
        description_md=project.description_md,
        created_at=project.created_at,
    )
