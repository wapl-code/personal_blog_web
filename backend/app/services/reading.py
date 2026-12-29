"""公开阅读范围：站长可以选择让未登录访客阅读部分栏目，默认全部关闭。"""

from typing import get_args

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Site
from app.schemas.site import PublicSection

# 动态、照片墙、留言和音乐没有草稿或可见范围字段，因此不提供公开选项。
PUBLIC_SECTIONS: tuple[str, ...] = get_args(PublicSection)


def normalize_sections(value: object) -> list[str]:
    """按固定顺序返回已知栏目；任何异常数据都按关闭处理。"""
    if not isinstance(value, list):
        return []
    return [section for section in PUBLIC_SECTIONS if section in value]


def open_sections(session: Session) -> frozenset[str]:
    value = session.scalar(select(Site.public_sections).where(Site.id == 1))
    return frozenset(normalize_sections(value))
