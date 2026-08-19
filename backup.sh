#!/usr/bin/env bash
# ============================================================
# 週報系統資料備份
# 備份項目：SQLite DB + uploads 目錄
# 備份位置：./backups/wsr_backup_YYYYMMDD_HHMMSS.tar.gz
# ============================================================
set -euo pipefail

cd "$(dirname "$0")"

BACKUP_DIR="./backups"
STAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/wsr_backup_${STAMP}.tar.gz"

mkdir -p "$BACKUP_DIR"

# ---- Flush WAL 確保資料完整 ----
if docker compose ps --format json 2>/dev/null | grep -q '"Name":"wsr-backend"'; then
    echo "[INFO] Flushing SQLite WAL..."
    docker compose exec -T backend python -c "
from app.database import engine
from sqlalchemy import text
with engine.begin() as conn:
    conn.execute(text('PRAGMA wal_checkpoint(TRUNCATE)'))
print('WAL flushed')
" || echo "[WARN] WAL flush 失敗，繼續備份"
fi

echo "[INFO] 打包資料..."
tar czf "$BACKUP_FILE" \
    -C backend/data \
    --exclude='*.db-wal' \
    --exclude='*.db-shm' \
    treports.db uploads/ 2>/dev/null || {
    echo "[ERROR] 備份失敗 (可能是資料檔案不存在)"
    exit 1
}

SIZE=$(ls -lh "$BACKUP_FILE" | awk '{print $5}')
echo "[OK] 備份完成: $BACKUP_FILE ($SIZE)"

# ---- 保留最近 30 份 ----
KEEP=30
TOTAL=$(ls -1 "$BACKUP_DIR"/wsr_backup_*.tar.gz 2>/dev/null | wc -l)
if [ "$TOTAL" -gt "$KEEP" ]; then
    DELETE=$((TOTAL - KEEP))
    echo "[INFO] 清理舊備份 (保留 $KEEP 份，刪除 $DELETE 份)"
    ls -1t "$BACKUP_DIR"/wsr_backup_*.tar.gz | tail -n "$DELETE" | xargs rm -f
fi

# ---- 列出最近 5 份 ----
echo ""
echo "最近備份："
ls -lht "$BACKUP_DIR"/wsr_backup_*.tar.gz 2>/dev/null | head -5 | awk '{print "  " $NF " (" $5 ")"}'
