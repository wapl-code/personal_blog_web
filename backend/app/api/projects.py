from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.errors import api_error
from app.db.session import get_session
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
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=ProjectListResponse)
def get_projects(
    session: Annotated[Session, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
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
    slug: str,
    session: Annotated[Session, Depends(get_session)],
) -> ProjectDetail:
    project = get_published_project(session, slug)
    if project is None:
        raise api_error(404, "PROJECT_NOT_FOUND", "项目不存在或尚未发布")
    return to_project_detail(project)
