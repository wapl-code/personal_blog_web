"""集中导入 ORM 模型，供 Alembic 发现表结构。"""

from app.db.base import Base
from app.models.site import Site

__all__ = ["Base", "Site"]
