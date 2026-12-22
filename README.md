# wapl 的小站

前端使用 Vue 3、Vite、Vue Router 和 Pinia，后端使用 FastAPI、SQLAlchemy、Alembic 和 PostgreSQL。站点内容需要登录后访问，管理员通过独立的 `/admin` 布局进入后台。

生产部署步骤、Nginx 和 systemd 示例见 [docs/deployment.md](docs/deployment.md)。

## 本机开发

在项目根目录打开 PowerShell。已配置的 Windows 服务 `wapl-postgres17` 随系统启动，仅监听 `127.0.0.1:55432`。应用使用普通角色 `wapl` 连接 `wapl_blog`，连接配置保存在 `backend/.env`。现有 MySQL 实例独立运行。

如需检查数据库服务，运行 `Get-Service wapl-postgres17`。如果服务已停止，可在管理员 PowerShell 中运行 `Start-Service wapl-postgres17`。

在第一个终端启动后端。直接调用虚拟环境里的 Python，避免误用 MSYS2 的解释器。

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m watchfiles --filter python ".\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000" app
```

在第二个终端从项目根目录启动前端。

```powershell
Set-Location frontend
npm run dev -- --host 127.0.0.1
```

打开 [首页](http://127.0.0.1:5173/) 或 [交互式 API 文档](http://127.0.0.1:8000/docs)。在各自终端按 Ctrl+C 停止开发服务。数据库服务保持运行。

后端默认允许本地 Vite 使用的 `5173` 和 `5174` 两个来源；如果前端改用了其他端口，需要把对应的来源地址加入 `backend/.env` 的 `ALLOWED_ORIGINS`。

开发环境的验证码邮件由 Mailpit 接收。未运行时另开一个终端执行：

```powershell
mailpit --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025
```

在 [Mailpit 收件箱](http://127.0.0.1:8025/) 查看收到的邮件；如未安装 Mailpit，可执行 `winget install axllent.mailpit`。正式环境的 SMTP 配置写在 `backend/.env`，示例见 `.env.example`。

## 管理员账号

开放注册得到的都是普通用户。管理员账号需要显式创建或提升，在 `backend` 目录执行：

```powershell
.\.venv\Scripts\python.exe -m app.cli create-admin --email admin@example.com --name 管理员
.\.venv\Scripts\python.exe -m app.cli promote-admin --email existing@example.com
```

`create-admin` 未传入 `--password` 时会在终端交互输入密码。普通用户不能通过注册成为管理员。

## 在新机器上初始化

本机验证环境为 Windows x64、CPython 3.14、PostgreSQL 17 和 Node.js 25。新机器需先准备本地 PostgreSQL、应用角色和由该角色拥有的独立数据库。无需使用超级用户运行 API。

```powershell
Set-Location backend
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env -NoClobber
Set-Location ../frontend
npm ci
```

将 `backend/.env` 中的用户名、密码、端口和库名改为实际值，保留 `postgresql+psycopg` 驱动前缀。已有环境变量 `DATABASE_URL` 会优先于文件。回到项目根目录后按上面的步骤迁移并启动。数据库密码、虚拟环境和本地运行文件不进入 Git。

## 接口与验证

| 请求 | 用途 |
| --- | --- |
| [GET /api/health](http://127.0.0.1:8000/api/health) | 只检查 API 进程 |
| [GET /api/ready](http://127.0.0.1:8000/api/ready) | 检查数据库能否读到初始站点记录，失败返回 503 |
| [GET /api/site](http://127.0.0.1:5173/api/site) | 通过 Vite 代理返回登录用户可见的标题和副标题 |

在 `backend` 目录中运行以下命令。默认测试使用模拟会话。设置 `RUN_DB_TESTS=1` 后会在配置的开发库中创建随机 schema，执行迁移、API 请求和回滚，再清理该 schema。请勿对生产库运行集成测试。

```powershell
.\.venv\Scripts\python.exe -m pytest -q
$env:RUN_DB_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:RUN_DB_TESTS
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

新建 ORM 模型后，在 `app/models/__init__.py` 导入，再运行 `python -m alembic revision --autogenerate -m "描述变更"`。使用虚拟环境中的 Python，检查迁移内容后再执行 `upgrade head`。应用启动不会自动改表。
