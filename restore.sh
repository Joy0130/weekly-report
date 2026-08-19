#!/usr/bin/env bash
# ============================================================
# 週報系統資料還原
# 用法: ./restore.sh <backup_file.tar.gz>
# 或不帶參數列出可用備份
# ============================================================
set -euo pipefail

cd "$(dirname "$0")"

BACKUP_DIR="./backups"

if [ -z "${1:-}" ]; then
    echo "用法: $0 <backup_file.tar.gz>"
    echo ""
    if [ -d "$BACKUP_DIR" ]; then
        echo "可用備份："
        ls -lht "$BACKUP_DIR"/wsr_backup_*.tar.gz 2>/dev/null | head -10 | awk '{print "  " $NF " (" $5 ", " $6 " " $7 " " $8 ")"}'
    fi
    exit 1
fi

BACKUP_FILE="$1"
if [ ! -f "$BACKUP_FILE" ]; then
    echo "[ERROR] 找不到備份檔案: $BACKUP_FILE"
    exit 1
fi

echo ""
echo "[!] 將從備份還原資料："
echo "    來源: $BACKUP_FILE"
echo "    目的: backend/data/"
echo ""
echo "現有的 backend/data/treports.db 與 uploads/ 會被覆蓋，"
echo "但會先移到 backend/data/*.pre_restore_YYYYMMDD_HHMMSS/ 備份。"
echo ""
read -p "確定繼續嗎？ (yes/no): " confirm
[ "$confirm" != "yes" ] && { echo "已取消"; exit 0; }

echo "[INFO] 停止服務..."
docker compose stop 2>/dev/null || true

STAMP=$(date +%Y%m%d_%H%M%S)
if [ -f backend/data/treports.db ]; then
    mv backend/data/treports.db "backend/data/treports.db.pre_restore_${STAMP}"
    rm -f backend/data/treports.db-wal backend/data/treports.db-shm
    echo "[INFO] 舊 DB 已備份為 treports.db.pre_restore_${STAMP}"
fi
if [ -d backend/data/uploads ] && [ "$(ls -A backend/data/uploads 2>/dev/null | grep -v '.gitkeep')" ]; then
    mv backend/data/uploads "backend/data/uploads.pre_restore_${STAMP}"
    echo "[INFO] 舊 uploads 已備份為 uploads.pre_restore_${STAMP}"
fi

mkdir -p backend/data/uploads

echo "[INFO] 解壓還原..."
tar xzf "$BACKUP_FILE" -C backend/data/

echo "[INFO] 啟動服務..."
docker compose up -d

echo "[OK] 還原完成，請確認 http://127.0.0.1:${NGINX_PORT:-8080}/ 可正常運作"
