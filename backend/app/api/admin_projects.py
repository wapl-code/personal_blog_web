from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_admin, verify_request_source
from app.api.params import DbId, PageParam, PageSizeParam
from app.core.errors import api_error
from app.db.session import SessionDep
from app.schemas.projects import ProjectDetail, ProjectListResponse, ProjectUpsert
from app.services.projects import (
    ProjectSlugConflict,
    ProjectStale,
    create_project,
    delete_project,
    get_project,
    list_admin_projects,
    to_project_detail,
    to_project_summary,
    update_project,
)

router = APIRouter(
    prefix="/admin/projects",
    tags=["项目管理"],
    dependencies=[Depends(get_current_admin), Depends(verify_request_source)],
)


@router.get("", response_model=ProjectListResponse)
def get_admin_projects(
    session: SessionDep,
    page: PageParam = 1,
    page_size: PageSizeParam = 10,
) -> ProjectListResponse:
    items, total = list_admin_projects(session, page, page_size)
    return ProjectListResponse(
        items=[to_project_summary(project) for project in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{project_id}", response_model=ProjectDetail)
def get_admin_project(
    project_id: DbId,
    session: SessionDep,
) -> ProjectDetail:
    project = get_project(session, project_id)
    if project is None:
        raise api_error(404, "PROJECT_NOT_FOUND", "项目不存在")
    return to_project_detail(project)


@router.post("", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_admin_project(
    payload: ProjectUpsert,
    session: SessionDep,
) -> ProjectDetail:
    try:
        project = create_project(session, payload)
    except ProjectSlugConflict as exc:
        raise api_error(409, "PROJECT_SLUG_EXISTS", "项目地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "PROJECT_CONFLICT", "项目保存冲突，请检查内容后重试") from exc
    return to_project_detail(project)


@router.put("/{project_id}", response_model=ProjectDetail)
def update_admin_project(
    project_id: DbId,
    payload: ProjectUpsert,
    session: SessionDep,
) -> ProjectDetail:
    project = get_project(session, project_id, for_update=True)
    if project is None:
        raise api_error(404, "PROJECT_NOT_FOUND", "项目不存在")
    try:
        project = update_project(session, project, payload)
    except ProjectStale as exc:
        raise api_error(
            409, "PROJECT_STALE", "项目已在别处更新，请先查看最新版本"
        ) from exc
    except ProjectSlugConflict as exc:
        raise api_error(409, "PROJECT_SLUG_EXISTS", "项目地址已存在") from exc
    except IntegrityError as exc:
        session.rollback()
        raise api_error(409, "PROJECT_CONFLICT", "项目保存冲突，请检查内容后重试") from exc
    return to_project_detail(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_admin_project(
    project_id: DbId,
    session: SessionDep,
) -> Response:
    project = get_project(session, project_id, for_update=True)
    if project is None:
        raise api_error(404, "PROJECT_NOT_FOUND", "项目不存在")
    delete_project(session, project)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
