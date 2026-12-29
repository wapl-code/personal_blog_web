from fastapi import APIRouter, Depends

from app.api.deps import require_reader
from app.api.params import PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.common import CleanText
from app.schemas.projects import ProjectDetail, ProjectListResponse
from app.services.projects import (
    get_published_project,
    list_published_projects,
    to_project_detail,
    to_project_summary,
)

router = APIRouter(
    prefix="/projects",
    tags=["项目"],
    dependencies=[Depends(require_reader("projects"))],
)


@router.get("", response_model=ProjectListResponse)
def get_projects(
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> ProjectListResponse:
    items, total = list_published_projects(session, page, page_size)
    return ProjectListResponse(
        items=[to_project_summary(project) for project in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{slug}", response_model=ProjectDetail)
def get_project(
    slug: CleanText,
    session: SessionDep,
) -> ProjectDetail:
    project = get_published_project(session, slug)
    if project is None:
        raise api_error(404, "PROJECT_NOT_FOUND", "项目不存在或尚未发布")
    return to_project_detail(project)
