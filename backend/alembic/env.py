"""Alembic 和 API 共用连接配置与模型元数据。"""

from alembic import context

from app.core.config import Settings
from app.db.session import create_db_engine
from app.models import Base

# 等待表锁的上限。超时后迁移整体回滚，可以稍后重试，不会让网站请求一直排队。
LOCK_TIMEOUT = "5s"


def run_migrations() -> None:
    settings = Settings()
    if context.is_offline_mode():
        context.configure(
            url=settings.database_url.get_secret_value(),
            target_metadata=Base.metadata,
            literal_binds=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_db_engine(settings)
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql(f"SET lock_timeout = '{LOCK_TIMEOUT}'")
            # 提交后设置在本连接内继续有效，迁移仍然使用自己的事务。
            connection.commit()
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
