# 生产部署指南

本文按照当前项目结构（FastAPI + PostgreSQL + Vue/Vite）给出单台 Linux 服务器的部署方案。

## 0. 上线前准备

你至少需要准备：

- 一台可 SSH 登录的 Linux 服务器（建议 Ubuntu 24.04 x64）；
- 一个域名，并把 A/AAAA 记录指向服务器；
- 防火墙开放 `22`、`80`、`443`，数据库端口不要对公网开放；
- 一个真实的 SMTP 邮箱（注册验证码、找回密码需要发信）；
- 数据库方案：服务器本地 PostgreSQL，或云数据库；
- 决定是“新建生产数据”还是“迁移本机现有数据”。

软件版本建议：

- Python 3.11 或更高；Ubuntu 24.04 自带的 Python 3.12 可以直接使用。项目依赖最低要求 Python 3.11，开发环境使用的 3.14 并非生产必需；
- Node.js 22 LTS 或更高，用于构建前端；
- PostgreSQL 17（如果从本机 PG17 转储恢复，生产最好保持同一大版本）；
- Nginx、Certbot。

> 正式部署前，请先检查 `git status`、提交稳定版本，再在服务器拉取该提交，避免直接部署一份不可复现的工作区。

## 0.1 备案未完成时先按 IP 部署

如果服务器在中国大陆，域名备案还没下号，可以先部署并通过公网 IP 调试：

- Nginx 使用 [deploy/nginx-ip.conf.example](../deploy/nginx-ip.conf.example)，只监听 `80`，不绑定域名、不申请证书；安全响应头文件同样要先复制，见第 7 节；
- 安全组先开放 `22` 和 `80`；
- 访问地址为 `http://服务器公网IP`；
- `backend/.env` 临时使用：

```env
ALLOWED_ORIGINS=http://服务器公网IP
SESSION_COOKIE_SECURE=false
```

- HTTP 调试期间登录密码是明文传输，只用于自己测试，不要长期公开使用；
- 备案通过后再改为：

```env
ALLOWED_ORIGINS=https://你的域名
SESSION_COOKIE_SECURE=true
```

并切换为带域名的 HTTPS Nginx 配置（[deploy/nginx.conf.example](../deploy/nginx.conf.example)），重新申请证书并重启后端。

## 1. 安装基础软件

```bash
sudo apt update
sudo apt install -y nginx git curl postgresql postgresql-contrib certbot python3-certbot-nginx
```

按需要安装 Node.js 22 LTS、Python 3.14 和 PostgreSQL 17。Python 建议用发行版或 `uv` 管理，并确认：

```bash
python3 --version
pg_config --version
node --version
npm --version
```

创建应用目录和运行用户：

```bash
sudo adduser --system --group --home /srv/wapl-blog waplblog
sudo mkdir -p /srv/wapl-blog
sudo chown -R waplblog:waplblog /srv/wapl-blog
```

## 2. 创建数据库

```bash
sudo -u postgres psql
```

在 psql 中执行（密码换成强密码）：

```sql
CREATE USER wapl WITH PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
CREATE DATABASE wapl_blog OWNER wapl;
\q
```

应用通过 `psycopg` 连接，URL 使用：

```text
postgresql+psycopg://wapl:URL_ENCODED_PASSWORD@127.0.0.1:5432/wapl_blog
```

密码里的特殊字符需要 URL 编码。

## 3. 上传代码与配置

建议在服务器上安装 Git 后拉取，或使用 `rsync` 上传源码。

不要把本机的这些目录/文件直接部署上去：

- `.venv/`
- `frontend/node_modules/`
- `backend/data/`（本地数据库工具数据）
- `.env`
- 临时测试文件和测试缓存

以下目录/文件必须保留并在生产单独配置：

- `backend/uploads/`（媒体和头像）
- `backend/.env`
- `frontend/dist/`（服务器上重新构建）

`archive/` 是本地归档，不需要部署。

### 全新建站

启动服务前执行迁移：

```bash
cd /srv/wapl-blog/backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.production.example .env
# 编辑 .env
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m app.cli create-admin --email admin@example.com --name 管理员
```

`create-admin` 不带 `--password` 时会交互输入密码，避免密码进入 shell 历史。

### 迁移本机现有数据

先在本机 Windows PowerShell 中导出 PostgreSQL：

```powershell
$env:PGPASSWORD = '本机数据库密码'
pg_dump -h 127.0.0.1 -p 55432 -U wapl -d wapl_blog -Fc -f wapl_blog.dump
Remove-Item Env:PGPASSWORD
```

把 `wapl_blog.dump` 和 `backend/uploads/` 上传到服务器后恢复：

```bash
pg_restore -h 127.0.0.1 -U wapl -d wapl_blog --no-owner --role=wapl /path/to/wapl_blog.dump
```

再复制上传文件：

```bash
sudo rsync -a /path/to/uploads/ /srv/wapl-blog/backend/uploads/
sudo chown -R waplblog:waplblog /srv/wapl-blog/backend/uploads
```

媒体 URL 是 `/api/media/{id}`，只要数据库和上传文件一起迁移且 ID 保持，现有文章封面、照片墙等引用会继续有效。生产环境的 `UPLOAD_DIR` 要指向这个持久化目录。

## 4. 后端环境变量

复制模板：

```bash
cd /srv/wapl-blog/backend
cp .env.production.example .env
chmod 600 .env
```

至少确认以下值：

- `DATABASE_URL`：生产数据库连接；
- `SESSION_COOKIE_SECURE=true`：必须使用 HTTPS；
- `ALLOWED_ORIGINS=https://你的域名`：写请求会校验 Origin，前后端必须同源；
- `UPLOAD_DIR`：持久化上传目录；
- `SMTP_*`：真实邮件服务商配置。QQ 邮箱示例见 `.env.production.example`；
- `GUESTBOOK_NOTIFY_EMAIL`：可选，有新留言时通知的邮箱，每小时最多 6 封；
- `MUSIC_PLAYLIST_ID`：网易云歌单。上线后确认服务器能直连网易云：
  `curl -s "https://music.163.com/api/v6/playlist/detail?id=歌单ID" | head -c 200`，
  返回内容里有 `"code":200` 即可；连不上时会自动改用 `MUSIC_API_BASE_URL` 备用接口。

当前项目没有配置通用 CORS 中间件，推荐让前端和 `/api` 使用同一个域名，通过 Nginx 反代到后端；不要把前后端部署成两个不同源后再期待写请求正常。

## 5. 构建前端

在服务器或 CI 构建；运行服务器只需要 `dist/`，不需要 Node：

```bash
cd /srv/wapl-blog/frontend
npm ci
npm run build
```

前端使用相对路径 `/api/...`。生产环境由 Nginx 把 `/api/` 反代到本机 `127.0.0.1:8000`。SPA 的未匹配路由需要回退到 `index.html`。

## 6. systemd 后端服务

模板见 `deploy/wapl-blog.service.example`：

```bash
sudo cp deploy/wapl-blog.service.example /etc/systemd/system/wapl-blog.service
sudo systemctl daemon-reload
sudo systemctl enable --now wapl-blog
sudo systemctl status wapl-blog
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/ready
```

服务示例以 `waplblog` 用户运行，使用 2 个 uvicorn worker，并开启反向代理头：

```text
--proxy-headers --forwarded-allow-ips=127.0.0.1
```

这样登录限流才能识别真实客户端 IP。

## 7. Nginx 与 HTTPS

先安装安全响应头，再启用站点配置：

```bash
sudo cp deploy/nginx-security-headers.conf /etc/nginx/snippets/wapl-security-headers.conf
```

其中的内容安全策略（CSP）只允许加载本站脚本。以后更新代码时，如果这个文件有变化，要重新复制并重载 Nginx。

模板见 `deploy/nginx.conf.example`。主要要点：

- 前端静态根目录指向 `/srv/wapl-blog/frontend/dist`；
- `/api/` 反代到 `http://127.0.0.1:8000`，`proxy_pass` 末尾不要加 `/`，否则会剥掉 `/api` 前缀；
- 未匹配路径回退到 `/index.html`；
- 哈希静态资源设置长期缓存，`index.html` 不长期缓存；
- `client_max_body_size 12m`，覆盖后端默认 8MB 上传限制；
- 配置 `X-Forwarded-For` / `X-Forwarded-Proto`；
- 申请证书并开启 HTTPS。

申请证书前确认域名解析已经生效，然后：

```bash
sudo certbot --nginx -d 你的域名
sudo nginx -t
sudo systemctl reload nginx
```

打开 HTTPS 后，把 `SESSION_COOKIE_SECURE` 改为 `true` 并重启后端。

## 8. SMTP

访客要注册才能看到内容，而注册依赖验证码邮件：**SMTP 没配好，就没有人能注册。** 开发环境的 Mailpit 不能用于生产。正式环境需要：

- 邮件服务商提供的 SMTP host、端口、用户名、密码/授权码；
- 根据服务商选择 STARTTLS 或 SSL；
- 配置 SPF/DKIM/DMARC（如果使用自有域名发信）；
- 验证注册验证码、找回密码邮件能真实收到。

QQ 邮箱示例（密码是 SMTP 授权码，不是 QQ 登录密码）：

```env
SMTP_HOST=smtp.qq.com
SMTP_PORT=465
SMTP_USERNAME=你的QQ邮箱
SMTP_PASSWORD=SMTP授权码
SMTP_FROM_EMAIL=你的QQ邮箱
SMTP_FROM_NAME=wapl 的小站
SMTP_STARTTLS=false
SMTP_SSL=true
```

如果使用 587 端口，通常改为 `SMTP_STARTTLS=true`、`SMTP_SSL=false`。

## 9. 防火墙

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

不要对外暴露 PostgreSQL 的 `5432` 和 uvicorn 的 `8000`。

## 10. 备份与定期清理

至少备份：

1. PostgreSQL：每日 `pg_dump -Fc`；
2. `backend/uploads/`：媒体和头像；
3. 最好再保留 `backend/.env` 和 Nginx 配置的加密备份。

前两项用 `deploy/` 里的脚本每天自动完成，默认存到 `/var/backups/wapl`，保留 14 天。同时安装每天清理过期登录会话、验证码和限流记录的定时任务：

```bash
cd /srv/wapl-blog
sudo install -m 700 deploy/backup.sh /usr/local/sbin/wapl-backup
for name in wapl-backup wapl-cleanup; do
  sudo cp deploy/$name.service.example /etc/systemd/system/$name.service
  sudo cp deploy/$name.timer.example /etc/systemd/system/$name.timer
done
sudo systemctl daemon-reload
sudo systemctl enable --now wapl-backup.timer wapl-cleanup.timer
```

马上各运行一次，确认能成功：

```bash
sudo systemctl start wapl-backup.service wapl-cleanup.service
sudo journalctl -u wapl-backup -u wapl-cleanup -n 20 --no-pager
sudo ls -lh /var/backups/wapl
systemctl list-timers 'wapl-*'
```

备份和网站在同一台服务器上，硬盘坏了会一起丢失，请定期下载一份到别处。

上线前要实际恢复一次，确认不是只生成了文件却无法还原。下面恢复到一个临时库，不影响线上数据：

```bash
sudo -u postgres createdb wapl_restore_check
sudo sh -c 'runuser -u postgres -- pg_restore --no-owner -d wapl_restore_check < "$(ls -t /var/backups/wapl/wapl_blog-*.dump | head -1)"'
sudo -u postgres psql -d wapl_restore_check -c 'SELECT count(*) FROM posts'
sudo -u postgres dropdb wapl_restore_check
```

## 11. 上线验证清单

- [ ] `curl https://你的域名/api/health` 返回 `ok`
- [ ] `curl https://你的域名/api/ready` 返回 `ready`
- [ ] 登录、注册验证码、找回密码
- [ ] 首页、文章列表、文章详情、项目、动态、音乐、照片墙
- [ ] 管理员登录 `/admin`
- [ ] 后台上传图片，前台能看到
- [ ] 图片缩略图请求 `?w=800` 返回 `image/webp`
- [ ] 留言提交、审核、回复
- [ ] 服务器重启后 systemd 自动拉起后端
- [ ] HTTPS 证书自动续期
- [ ] `curl -sI https://你的域名/` 能看到 `Content-Security-Policy`
- [ ] `systemctl list-timers 'wapl-*'` 列出备份和清理两个任务
- [ ] 备份文件可恢复

## 12. 后续更新

```bash
cd /srv/wapl-blog
git pull
cd backend
.venv/bin/python -m alembic upgrade head
sudo systemctl restart wapl-blog
cd ../frontend
npm ci
npm run build
```

更新前先备份数据库和上传目录；迁移失败时不要直接重启覆盖。
