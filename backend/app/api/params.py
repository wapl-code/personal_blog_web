"""路由共用的路径与分页参数，避免越界的数字传到数据库后变成 503。"""

from typing import Annotated

from fastapi import Path, Query

from app.schemas.common import MAX_DB_INT

DbId = Annotated[int, Path(ge=1, le=MAX_DB_INT)]
PageParam = Annotated[int, Query(ge=1, le=100_000)]
PageSizeParam = Annotated[int, Query(ge=1, le=50)]
