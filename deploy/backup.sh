#!/bin/sh
# 备份数据库和上传目录，由 wapl-backup.timer 每天执行；也可以用 root 手动运行。
# 数据库在本机时直接可用；使用云数据库时，请改用服务商的自动备份，或自行修改 pg_dump 一行。
set -eu
umask 077

DB_NAME="${DB_NAME:-wapl_blog}"
UPLOAD_DIR="${UPLOAD_DIR:-/srv/wapl-blog/backend/uploads}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/wapl}"
KEEP_DAYS="${KEEP_DAYS:-14}"

stamp=$(date +%F-%H%M%S)
database="$BACKUP_DIR/wapl_blog-$stamp.dump"
uploads="$BACKUP_DIR/uploads-$stamp.tar.gz"

mkdir -p "$BACKUP_DIR"
# 中途失败时不留下半截文件。
trap 'rm -f "$database.partial" "$uploads.partial"' EXIT

runuser -u postgres -- pg_dump -Fc "$DB_NAME" > "$database.partial"
# 能列出目录，说明文件完整、可以恢复。
pg_restore --list "$database.partial" > /dev/null
# 缩略图和音乐副本可以重新生成，不备份。
tar -czf "$uploads.partial" --exclude=./cache -C "$UPLOAD_DIR" .

mv "$database.partial" "$database"
mv "$uploads.partial" "$uploads"

# 只有这次备份成功，才会删除过期的旧备份。
find "$BACKUP_DIR" -maxdepth 1 -type f \
  \( -name 'wapl_blog-*.dump' -o -name 'uploads-*.tar.gz' \) \
  -mtime "+$KEEP_DAYS" -delete

echo "备份完成：$database $uploads"
