# 部署指南 (DEPLOYMENT)

本文件涵蓋 macOS / Linux 部署、systemd 系統服務化、備份還原、故障排除完整流程。

---

## 系統需求

| 項目 | 需求 |
|------|------|
| OS | macOS 12+ / Ubuntu 20.04+ / RHEL 8+ |
| Docker | 24.0+ |
| Docker Compose | v2 (內建) |
| 磁碟 | 至少 2GB (含 image + 資料) |
| 記憶體 | 512MB (backend 200MB + nginx 50MB) |
| 網路 | 可觸達 Keycloak `https://tkc.futsu.com.tw` |

---

## macOS 部署

### 前置準備

```bash
# 1. 確認 Docker Desktop 已安裝並運行
docker version
docker compose version

# 2. 確認能連 Keycloak (VPN)
curl -I --max-time 5 https://tkc.futsu.com.tw
# 預期：HTTP/1.1 200 或 302
```

### 部署步驟

```bash
# 1. 取得專案 (unzip 或 git clone)
cd ~/Downloads
unzip weekly-report.zip
cd weekly-report

# 2. 設定環境變數
cp .env.example .env
# (依需求修改 .env，通常維持預設即可)

# 3. 清掉可能的舊容器
docker rm -f wsr-backend wsr-nginx 2>/dev/null

# 4. 建置 + 啟動
docker compose up -d --build

# 5. 等健康檢查通過 (約 20 秒)
docker compose ps
# STATUS 應顯示 (healthy)

# 6. 驗證
curl http://127.0.0.1:8081/health          # 前端 nginx
curl http://127.0.0.1:8081/api/health      # 後端 (經 nginx)
open http://127.0.0.1:8081
```

### macOS Docker Desktop VPN 問題

若容器內無法連 Keycloak 而主機可連，通常是 vpnkit 路由未同步。修法（三選一）：

**A. 重啟 Docker Desktop**（最快）
```bash
osascript -e 'quit app "Docker Desktop"'
sleep 5 && open -a Docker
while ! docker info > /dev/null 2>&1; do sleep 2; done
docker compose up -d
```

**B. 加 DNS**
編輯 `docker-compose.yml` 的 `backend:` 加：
```yaml
    dns:
      - 8.8.8.8
      - 1.1.1.1
```

**C. 用固定 IP**
```bash
nslookup tkc.futsu.com.tw     # 查 IP
```
編輯 `docker-compose.yml` 的 `backend:` 加：
```yaml
    extra_hosts:
      - "tkc.futsu.com.tw:10.x.x.x"
```

---

## Linux 部署

### 前置準備

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install -y docker.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
newgrp docker

# RHEL / CentOS / Rocky
sudo dnf install -y docker docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
```

### 部署步驟

```bash
sudo mkdir -p /opt/weekly-report
sudo chown $USER:$USER /opt/weekly-report
cd /opt/weekly-report

# 上傳並解壓 weekly-report.zip 到此目錄
unzip weekly-report.zip -d /tmp
mv /tmp/weekly-report/* .

cp .env.example .env
# 編輯 .env 依需求調整

docker compose up -d --build
```

### 開機自動啟動 (systemd)

Docker 容器有 `restart: unless-stopped` 政策，Docker daemon 自動啟動就會恢復。但如果要更完整的服務化，可加 systemd unit：

```bash
sudo tee /etc/systemd/system/weekly-report.service > /dev/null << 'EOF'
[Unit]
Description=Weekly Report System
Requires=docker.service
After=docker.service network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/weekly-report
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=120

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now weekly-report
sudo systemctl status weekly-report
```

### 對外開放

若要讓其他機器連線：

```bash
# 檢查防火牆
sudo firewall-cmd --add-port=8081/tcp --permanent  # RHEL
sudo firewall-cmd --reload
# 或
sudo ufw allow 8081/tcp                             # Ubuntu

# 修改 .env 讓 nginx 綁定其他 port
NGINX_PORT=80
```

反向代理外層通常用機構已有的 Nginx / F5 / Cloudflare 加 HTTPS。本專案的 Nginx 只做內部前後端整合，**不做 HTTPS**（設計如此）。

---

## 備份與還原

### 自動備份

```bash
# 手動執行
./backup.sh

# 排程 (crontab)
crontab -e
# 每天凌晨 3 點備份
0 3 * * * cd /opt/weekly-report && ./backup.sh >> /var/log/wsr-backup.log 2>&1
```

備份會：
- 執行 `PRAGMA wal_checkpoint(TRUNCATE)` 確保資料完整
- 打包 `treports.db` + `uploads/` 為 tar.gz
- 存到 `./backups/wsr_backup_YYYYMMDD_HHMMSS.tar.gz`
- 自動保留最近 30 份，刪除更舊的

### 還原

```bash
# 列出可用備份
./restore.sh

# 還原 (會停服務、覆蓋現有資料、重啟)
./restore.sh ./backups/wsr_backup_20260722_030000.tar.gz
```

還原前現有資料會被移到 `backend/data/*.pre_restore_YYYYMMDD_HHMMSS/` 保底。

### 異地備份

建議把 `./backups/` 上傳到 S3 / OneDrive / rsync 遠端：

```bash
# S3 範例
aws s3 sync ./backups/ s3://my-bucket/wsr-backups/

# rsync 範例
rsync -avz ./backups/ backup-server:/data/wsr-backups/
```

---

## 更新流程

### 一般程式碼更新
```bash
cd /opt/weekly-report
./backup.sh                    # 先備份
git pull                       # 或 unzip 新版
docker compose up -d --build   # 重建
docker compose ps              # 確認 healthy
```

### 資料庫 Schema 更新
容器啟動時自動執行 `migrate_schema.py` + `migrate_colors.py`，無需手動介入。

若手動要跑：
```bash
docker compose exec backend python migrate_schema.py
docker compose exec backend python migrate_colors.py
```

### Nginx 設定更新
```bash
docker compose restart nginx
```

### .env 更新
```bash
docker compose up -d           # 只會重啟受影響的容器
# 或強制重建
docker compose up -d --force-recreate backend
```

---

## 監控與日誌

### 即時日誌
```bash
docker compose logs -f                   # 全部
docker compose logs -f backend
docker compose logs -f nginx
```

### 篩選錯誤
```bash
docker compose logs backend | grep -iE "error|exception|traceback"
docker compose logs nginx | grep -E " 5[0-9]{2} "     # 5xx 錯誤
```

### 日誌大小
單一容器 log 已設 `max-size: 10m, max-file: 3`，總計約 30MB 上限。

### 磁碟使用
```bash
du -sh backend/data/*
# treports.db     100K   (DB)
# uploads/       50M    (附件)
```

---

## 故障排除

### 檢查清單（登入失敗）
```bash
# 1. 服務是否 healthy
docker compose ps

# 2. 後端 log 看實際錯誤
docker compose logs backend --tail 50

# 3. 容器內能連 Keycloak 嗎
docker compose exec backend curl -I --max-time 5 https://tkc.futsu.com.tw

# 4. 主機能連 Keycloak 嗎 (VPN)
curl -I --max-time 5 https://tkc.futsu.com.tw

# 5. Keycloak client_secret 是否正確
grep KEYCLOAK_CLIENT .env
```

### 錯誤代碼對照

| Code | 意義 | 修法 |
|------|------|------|
| 401 | 帳密錯 | 確認 Keycloak 帳號密碼 |
| 429 | rate limit | 等 1 分鐘 |
| 502 | Keycloak 連不到 | 查 VPN 與網路 |
| 500 | 後端內部錯誤 | 看 `docker compose logs backend` |
| 504 | Timeout | 檢查 Keycloak 回應時間 |

### 資料庫損壞

若看到 `database disk image is malformed`：
```bash
docker compose stop backend
# 從最近備份還原
./restore.sh ./backups/最新的.tar.gz
```

### 容器一直 restart

```bash
docker compose logs backend --tail 100
# 找出 exit 原因
docker compose exec -T backend python -c "from app.main import app; print('OK')"
```

### 磁碟滿

```bash
# 清 Docker 未用的 image / build cache
docker system prune -af

# 清舊備份
find ./backups -name 'wsr_backup_*.tar.gz' -mtime +90 -delete

# 清 log
docker compose down
docker compose up -d
```

---

## 安全性檢查表

- [ ] `.env` 不進版本控制（`.gitignore` 已排除）
- [ ] `KEYCLOAK_CLIENT_SECRET` 定期輪換
- [ ] 對外只開必要 port
- [ ] `backend/data/` 目錄權限 `700`（僅擁有者可讀寫）
- [ ] 定期備份 + 異地備份
- [ ] 定期 `docker compose pull` 更新 nginx image (安全修補)
- [ ] Nginx security headers 已啟用（生產版 `nginx.conf` 內建）
- [ ] 登入 rate limit 已啟用（10 req/min/IP）

---

## 效能參考

單機（4-core CPU, 8GB RAM）測試：
- 詳情頁：~50ms
- 全文搜尋 (FTS)：~20ms
- 附件下載：Nginx 直發，飽和頻寬
- 登入 (含 Keycloak)：200~500ms（含網路 RTT）
- 建 100 筆週報 + 200 個附件後：DB ~5MB，回應時間穩定
