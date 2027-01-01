# wapl-blog

一个可自托管的个人博客与作品集系统，基于 **Vue 3 + FastAPI + PostgreSQL**。

> A self-hosted personal blog & portfolio built with Vue 3, FastAPI and PostgreSQL.

站点内容默认在登录后可见，管理员通过独立的 `/admin` 后台管理文章、项目、动态、图库、照片墙、留言和站点设置。项目同时提供邮箱验证码注册/登录、密码登录、找回密码、媒体上传与图片缩略图等完整能力。

## 功能特性

### 站点内容

- **首页**：个人资料、状态标签、社交链接、文章卡片与首页轮播图
- **文章**：Markdown 正文、标签、摘要、封面、草稿 / 定时 / 发布状态
- **项目**：项目介绍、演示地址、仓库地址、封面、排序
- **动态**：文字 + 最多 9 张图片，按发布时间展示
- **照片墙**：最多 36 张图片，支持排序
- **音乐**：通过 Meting 兼容接口读取歌单，支持歌词展示
- **关于**：由后台维护的 Markdown 页面
- **留言板**：登录用户提交留言，管理员审核与回复，可邮件提醒
- **全站搜索**：`Ctrl + K` 搜索文章、项目和页面

### 账号与权限

- 邮箱验证码注册、验证码登录、密码登录、找回密码
- 服务端会话、HttpOnly Cookie、CSRF 来源校验、登录与验证码频率限制
- 管理员与普通用户角色分离
- 普通用户可维护显示名称、头像和密码，并管理自己的留言

### 管理后台

- 文章、项目、动态的增删改查与发布状态；文章支持定时发布，保留最近 30 个历史版本
- 媒体库：上传 JPG / PNG / WebP / GIF，自动生成 WebP 缩略图
- 首页轮播图与照片墙管理
- 留言审核、回复与删除
- 用户列表、搜索、停用与启用
- 站点设置：标题、简介、头像、社交链接、状态标签、关于页 Markdown

## 技术栈

| 层次 | 技术 |
| --- | --- |
| 前端 | Vue 3、Vite 6、Vue Router 4、Pinia、markdown-it、DOMPurify |
| 后端 | Python 3.11+、FastAPI、SQLAlchemy 2、Alembic、Pydantic v2 |
| 数据库 | PostgreSQL 15+，驱动使用 `psycopg` 3 |
| 认证 | Argon2 密码哈希、服务端 Session、邮箱验证码 |
| 图片处理 | Pillow |
| 邮件 | SMTP；本地开发可使用 Mailpit |
| 外部接口 | Meting 兼容音乐 API（可自行配置） |

## 项目结构

```text
personal_blog_web/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI 路由
│   │   ├── core/         # 配置、安全、错误处理
│   │   ├── db/           # 数据库引擎与会话
│   │   ├── models/       # SQLAlchemy 模型
│   │   ├── schemas/      # Pydantic 模型
│   │   ├── services/     # 业务逻辑
│   │   ├── main.py       # 应用入口
│   │   └── cli.py        # 管理员命令行工具
│   ├── alembic/          # 数据库迁移
│   ├── tests/            # pytest 测试
│   ├── uploads/          # 运行时上传目录（不提交到 Git）
│   └── requirements*.txt
├── frontend/
│   ├── src/
│   │   ├── api/          # 接口封装
│   │   ├── components/   # 通用组件
│   │   ├── layouts/      # 站点 / 认证 / 后台布局
│   │   ├── router/       # 路由与权限守卫
│   │   ├── stores/       # Pinia 状态
│   │   ├── utils/        # Markdown 渲染等工具
│   │   └── views/        # 页面视图
│   ├── public/
│   ├── package.json
│   └── vite.config.js
├── deploy/               # Nginx、systemd 部署示例
├── docs/deployment.md    # 生产部署说明
├── LICENSE
└── README.md
```

## 快速开始

### 环境要求

- Python 3.11 或更高版本
- Node.js 20 或更高版本（npm）
- PostgreSQL 15 或更高版本
- 可选：Mailpit（本地接收验证码邮件）
- 可选：Git

### 1. 获取代码

```bash
git clone https://github.com/wapl-code/personal_blog_web.git
cd personal_blog_web
```

### 2. 创建数据库

启动 PostgreSQL 后，使用具有建库权限的账号执行：

```sql
CREATE USER wapl WITH PASSWORD 'change_me';
CREATE DATABASE wapl_blog OWNER wapl;
```

请将密码替换为强密码。也可以使用 pgAdmin、DBeaver 等工具完成同样的操作。

### 3. 启动后端

```bash
cd backend

python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

pip install -r requirements-dev.txt
cp .env.example .env
# Windows PowerShell: Copy-Item .env.example .env
```

编辑 `backend/.env`，至少填写数据库连接。注意保留 `postgresql+psycopg://` 驱动前缀，并按本机实际的端口、用户名和密码调整：

```env
DATABASE_URL=postgresql+psycopg://wapl:change_me@127.0.0.1:5432/wapl_blog
```

然后初始化数据库并启动 API：

```bash
python -m alembic upgrade head
python -m app.cli create-admin --email admin@example.com --name Admin
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

`create-admin` 未传 `--password` 时会在终端中交互输入密码；建议不要将密码直接写在命令行历史里。

验证后端是否启动：

```bash
curl http://127.0.0.1:8000/api/health
```

交互式 API 文档位于 <http://127.0.0.1:8000/docs>。

### 4. 启动前端

另开一个终端，在项目根目录执行：

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

打开 <http://127.0.0.1:5173/>。开发环境下，Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。

站点内容需要登录。可以先用管理员账号登录，也可以在配置好邮件后注册普通账号。

### 5. 本地接收验证码邮件（可选）

注册、验证码登录和找回密码都依赖邮件。开发环境推荐使用 Mailpit，默认配置指向 `127.0.0.1:1025`：

```bash
# 使用 Docker
docker run --rm -p 1025:1025 -p 8025:8025 axllent/mailpit

# 或使用已安装的 Mailpit
mailpit --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025
```

打开 <http://127.0.0.1:8025/> 查看邮件。如果使用其他 SMTP 服务，请在 `backend/.env` 中配置 `SMTP_*` 变量。

## 管理员账号

公开注册只会创建普通用户。管理员账号通过命令行创建或提升：

```bash
cd backend
python -m app.cli create-admin --email admin@example.com --name Admin
python -m app.cli promote-admin --email existing@example.com
```

普通用户无法通过注册接口获得管理员角色。

## 配置说明

后端通过 `backend/.env` 和进程环境变量读取配置；环境变量优先于 `.env` 文件。生产配置模板见 `backend/.env.production.example`。

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | 无（必填） | PostgreSQL 连接串，格式：`postgresql+psycopg://user:password@host:port/db` |
| `SESSION_TTL_DAYS` | `7` | 登录会话有效期（天），范围 1–365 |
| `SESSION_COOKIE_SECURE` | `false` | 会话 Cookie 是否仅通过 HTTPS 发送；生产 HTTPS 环境必须设为 `true` |
| `ALLOWED_ORIGINS` | 本地 5173 / 5174 | 允许发起写请求的前端源，逗号分隔；生产改为实际 HTTPS 域名 |
| `UPLOAD_DIR` | `backend/uploads` | 上传文件目录，生产环境应指向持久化路径 |
| `MAX_UPLOAD_BYTES` | `8388608` | 单文件上传上限（默认 8 MiB），范围 1 KiB–50 MiB |
| `SMTP_HOST` | `127.0.0.1` | SMTP 服务器 |
| `SMTP_PORT` | `1025` | SMTP 端口 |
| `SMTP_USERNAME` | 空 | SMTP 用户名 |
| `SMTP_PASSWORD` | 空 | SMTP 密码 / 授权码 |
| `SMTP_FROM_EMAIL` | `no-reply@wapl.local` | 发件邮箱 |
| `SMTP_FROM_NAME` | `wapl 的小站` | 发件人显示名称 |
| `SMTP_STARTTLS` | `false` | 是否使用 STARTTLS；不能与 `SMTP_SSL` 同时开启 |
| `SMTP_SSL` | `false` | 是否使用 SMTP over SSL |
| `SMTP_TIMEOUT_SECONDS` | `10` | SMTP 超时时间 |
| `GUESTBOOK_NOTIFY_EMAIL` | 空 | 有新留言时通知的邮箱，每小时最多 6 封；留空不通知 |
| `MUSIC_NETEASE_BASE_URL` | `https://music.163.com` | 网易云地址，歌单、歌词和播放地址优先从这里直接获取 |
| `MUSIC_API_BASE_URL` | `https://api.injahow.cn/meting/` | 直连失败时的备用接口（Meting 兼容），留空则不使用 |
| `MUSIC_PLAYLIST_ID` | `17943739323` | 音乐歌单 ID，请替换为自己的歌单 |
| `MUSIC_FETCH_TIMEOUT_SECONDS` | `10` | 音乐接口请求超时时间 |
| `MUSIC_CACHE_SECONDS` | `300` | 歌单缓存时间；设为 0 可关闭缓存 |
| `MUSIC_VIDEOS` | 默认歌单中两首试听歌曲 | 试听歌曲对应的 B 站视频，格式 `歌曲ID:BV号`，多个用逗号分隔 |

## 更换背景图

首页背景需要电脑版、手机版和分享图三个尺寸，用脚本一次生成（支持 JPG、PNG、WebP）：

```bash
backend/.venv/Scripts/python.exe tools/set_background.py 新图片的路径   # Windows
backend/.venv/bin/python tools/set_background.py 新图片的路径           # Linux
```

## 生产部署

完整的 Nginx、systemd、HTTPS、备份与上线检查步骤见 [docs/deployment.md](docs/deployment.md)，`deploy/` 目录提供了可直接参考的示例文件。

部署时请至少确认：

1. 使用 `npm run build` 构建前端，Nginx 托管 `frontend/dist`，并把未匹配路径回退到 `index.html`。
2. Nginx 将 `/api/` 反向代理到本机的 `127.0.0.1:8000`，保持前后端同源访问。
3. 使用 HTTPS，并设置 `SESSION_COOKIE_SECURE=true`、`ALLOWED_ORIGINS=https://你的域名`。
4. 不要把 PostgreSQL 的 5432 端口或 uvicorn 的 8000 端口暴露到公网。
5. `UPLOAD_DIR` 指向持久化目录，并授予运行用户读写权限；同时备份数据库和上传目录。
6. Nginx 使用 `proxy_set_header X-Forwarded-For $remote_addr;` 覆写真实客户端地址，后端只信任本机代理；uvicorn 可参考 `--proxy-headers --forwarded-allow-ips=127.0.0.1`。
7. 生产环境使用真实 SMTP 服务，并配置 SPF / DKIM / DMARC 以提高送达率。

## 测试

默认测试使用模拟会话，不需要数据库：

```bash
cd backend
source .venv/bin/activate
pytest -q
```

数据库集成测试需要一个专用的测试库，库名必须包含 `test`。测试不会读取 `backend/.env`，只在测试库中创建随机 schema，结束后删除：

```bash
# macOS / Linux
RUN_DB_TESTS=1 TEST_DATABASE_URL=postgresql+psycopg://wapl:change_me@127.0.0.1:5432/wapl_test pytest -q

# Windows PowerShell
$env:RUN_DB_TESTS = "1"
$env:TEST_DATABASE_URL = "postgresql+psycopg://wapl:change_me@127.0.0.1:5432/wapl_test"
pytest -q
Remove-Item Env:RUN_DB_TESTS, Env:TEST_DATABASE_URL
```

请勿对生产数据库运行集成测试。

## 数据库迁移

应用启动时不会自动修改表结构。新增或修改 ORM 模型后：

1. 在 `backend/app/models/__init__.py` 中导入新模型；
2. 生成迁移：

   ```bash
   cd backend
   python -m alembic revision --autogenerate -m "描述变更"
   ```

3. 检查生成的迁移文件；
4. 执行：

   ```bash
   python -m alembic upgrade head
   python -m alembic check
   ```

## 安全与运维提示

- 站点内容默认需要登录后访问，但**注册是开放的**。如果希望站点只对特定人群开放，需要在网关层限制访问或自行扩展邀请 / 审核机制。
- 管理员账号只通过 CLI 创建或提升，不要把管理员注册开放给普通用户。
- 生产环境务必使用 HTTPS、`SESSION_COOKIE_SECURE=true` 和精确的 `ALLOWED_ORIGINS`。
- 不要把 `.env`、`backend/uploads/`、`backend/data/`、`frontend/node_modules/`、`frontend/dist/` 提交到 Git。
- 定期备份 PostgreSQL 和上传目录（`deploy/` 提供每日备份和清理的定时任务）；上线前实际验证一次恢复流程。
- 图片上传仅用于站点内容，请限制上传大小并关注磁盘占用；需要更高安全性时可在上传后重新编码图片。
- 音乐由后端直连网易云获取，歌单和歌词会在 `uploads/cache/music` 保留副本；直连失败时使用 `MUSIC_API_BASE_URL` 指定的备用接口。这些都不是官方开放接口，规则变化时可能需要调整。
- 邮箱验证码、登录和验证码发送已有基础频率限制；如果站点公开到公网，建议结合反向代理 / 网关增加全局限流和监控。

## 贡献

欢迎提交 Issue 和 Pull Request。建议：

- 每个 PR 聚焦一个明确的问题；
- 后端改动至少运行 `pytest -q`，前端改动运行 `npm test` 和 `npm run build`；提交后 GitHub Actions 会运行全部测试，包括数据库测试；
- 修改表结构时同时提交 Alembic 迁移；
- 不要提交任何真实密码、密钥、邮箱或上传文件。

## English

wapl-blog is a self-hosted personal blog and portfolio system built with Vue 3, FastAPI, and PostgreSQL. It includes email-code authentication, Markdown posts, projects, moments, a guestbook, a media library with thumbnails, a photo wall, a music playlist, and an admin dashboard at `/admin`.

Quick start: create a PostgreSQL database, configure `backend/.env`, run `alembic upgrade head`, start the API with `uvicorn app.main:app --port 8000`, then run `npm ci && npm run dev` in `frontend/`. See the Chinese sections above for exact commands and configuration, and [docs/deployment.md](docs/deployment.md) for production deployment.

## License

[MIT](LICENSE) © 2026 wapl-code
