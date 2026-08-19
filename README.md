# 週報系統 (Weekly Report System)

> 專案週報管理系統，含 SAP / Oracle 兩系統目錄，前後端全套，附件預覽、心智圖、Chart.js 圖表、全文搜尋。

## 快速啟動

```bash
# 1. 準備環境變數 (內含 Keycloak 設定)
cp .env.example .env
# 2. 啟動
docker compose up -d --build
# 3. 驗證
open http://127.0.0.1:8081
```

- 前台：http://127.0.0.1:8081
- 後台：http://127.0.0.1:8081/admin/login.html
- API Docs：http://127.0.0.1:8081/api/docs

**前置條件**：可從主機連到 Keycloak (`https://tkc.futsu.com.tw`)，公司 VPN 需開啟。

---

## 技術棧

| 層 | 技術 |
|----|------|
| 前端 | HTML5 · Bootstrap 5.3.8 · TailwindCSS v4 · Vanilla JS |
| Markdown | marked.js · DOMPurify · highlight.js · EasyMDE |
| 圖表 | Chart.js 4.4.6 |
| 心智圖 | Markmap (使用者自產 HTML + iframe srcdoc) |
| 附件預覽 | PDF (iframe) · mammoth.js (DOCX) · img (Image) |
| 後端 | Python 3.12 · FastAPI · SQLAlchemy 2 |
| 資料庫 | SQLite (WAL + FTS5 trigram) |
| 驗證 | Keycloak OAuth2 ROPC + userinfo |
| 反向代理 | Nginx 1.27 (gzip + rate limit + security headers) |
| 容器 | Docker Compose (healthcheck + log rotation) |

---

## 目錄結構

```
weekly-report/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI 入口
│   │   ├── config.py              # 環境變數 (pydantic-settings)
│   │   ├── database.py            # SQLite + WAL
│   │   ├── models.py              # ORM Models
│   │   ├── schemas.py             # Pydantic Schemas
│   │   ├── security.py            # userinfo 驗證 + 60s 快取
│   │   ├── fts.py                 # FTS5 (trigram) 全文索引
│   │   └── routers/
│   │       ├── auth.py                    # 登入/refresh/me
│   │       ├── systems.py                 # 系統目錄
│   │       ├── public_reports.py          # 公開週報詳情
│   │       ├── search.py                  # 全文搜尋
│   │       ├── admin_reports.py           # 週報 CRUD
│   │       ├── admin_tags.py              # 標籤 CRUD
│   │       ├── admin_dashboard.py         # 統計
│   │       └── admin_attachments.py       # 附件上傳
│   ├── data/                      # SQLite + uploads (持久化)
│   ├── seed.py                    # 初始資料
│   ├── migrate_schema.py          # Schema 遷移
│   ├── migrate_colors.py          # 色碼遷移
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html                 # 首頁
│   ├── catalog.html               # 週報目錄
│   ├── report.html                # 週報詳情 (含 Markmap/Chart 渲染)
│   ├── admin/
│   │   ├── login.html
│   │   ├── dashboard.html
│   │   ├── reports.html
│   │   ├── report-editor.html     # EasyMDE + Markmap Modal
│   │   └── tags.html
│   └── assets/
│       ├── css/{theme,frontend,admin}.css
│       └── js/{api,nav,markdown-render}.js + admin/common.js
├── nginx/
│   └── nginx.conf                 # 生產版設定
├── backups/                       # (自動建立) 備份存放
├── .env.example                   # 環境變數範本
├── docker-compose.yml
├── backup.sh                      # 備份腳本
├── restore.sh                     # 還原腳本
├── DEPLOYMENT.md                  # 詳細部署文件
└── README.md
```

---

## Phase 進度

| Phase | 內容 | 狀態 |
|-------|------|------|
| 1 | Docker + FastAPI + SQLite + 首頁 + 主題色 | ✅ |
| 2 | Keycloak 認證 (userinfo) + 後台 CRUD + EasyMDE | ✅ |
| 3 | 目錄頁 + 詳情頁 + 麵包屑 + FTS5 全文搜尋 | ✅ |
| 4 | 附件上傳/預覽 + Markmap 內嵌 + Chart.js | ✅ |
| 5 | Nginx 生產設定 + Compose 整合 + 部署文件 | ✅ |

---

## Markdown 特殊語法

### Chart.js 圖表
````markdown
```chart
{
  "type": "bar",
  "data": {
    "labels": ["Q1","Q2","Q3","Q4"],
    "datasets": [{"label":"營收","data":[10,20,15,25],"backgroundColor":"#3B82F6"}]
  }
}
```
````

### Markmap 心智圖
到 https://markmap.js.org/repl 匯出 HTML，用編輯器「插入心智圖」按鈕自動包成：
````markdown
```markmap
<!DOCTYPE html>
<html>...markmap 官方匯出的 HTML...</html>
```
````

---

## 常用操作

### 查看日誌
```bash
docker compose logs -f backend        # 追蹤後端 log
docker compose logs -f nginx          # 追蹤 nginx log
docker compose logs --tail 100 backend
```

### 備份資料
```bash
./backup.sh
# 產出 ./backups/wsr_backup_20260722_143000.tar.gz
# 自動保留最近 30 份
```

### 還原資料
```bash
./restore.sh ./backups/wsr_backup_20260722_143000.tar.gz
```

### 更新程式碼
```bash
git pull
docker compose up -d --build
```

### 進入容器
```bash
docker compose exec backend sh
docker compose exec backend python -c "from app.database import SessionLocal; ..."
```

### 檢查健康狀態
```bash
docker compose ps         # 看 STATUS 欄位是否 (healthy)
curl http://127.0.0.1:8081/health          # nginx
curl http://127.0.0.1:8081/api/health      # backend (經 nginx)
```

---

## 故障排除

| 症狀 | 常見原因 | 解法 |
|------|---------|------|
| 登入回 502 | Keycloak 不可達 | 主機執行 `curl -I https://tkc.futsu.com.tw` 測 VPN；容器內 `docker compose exec backend curl -I https://tkc.futsu.com.tw` |
| 登入回 429 | 觸發 rate limit (10 req/min) | 等 1 分鐘或調整 `nginx/nginx.conf` `login_zone` 速率 |
| 前台看不到剛建的週報 | 週報還是「草稿」 | 後台改成「已發布」 |
| 附件 404 | Nginx 沒重啟 or upload 路徑不對 | `docker compose restart nginx`；檢查 `backend/data/uploads/` 有無檔案 |
| 心智圖顯示原始碼 | 舊快取 | 瀏覽器強制刷新 `Cmd+Shift+R` |
| 全文搜尋沒結果 | trigram 需要 ≥ 3 個字，短詞自動 fallback LIKE | 目前設計，短中文詞會用 LIKE 搜尋 |
| 容器名衝突 | 舊容器殘留 | `docker rm -f wsr-backend wsr-nginx` |

詳細部署與運維指南見 [DEPLOYMENT.md](./DEPLOYMENT.md)。

---

## 環境變數

見 `.env.example`，主要變數：

| 變數 | 預設值 | 說明 |
|------|--------|------|
| `KEYCLOAK_BASE_URL` | `https://tkc.futsu.com.tw` | Keycloak 網址 |
| `KEYCLOAK_REALM` | `staff` | Realm |
| `KEYCLOAK_CLIENT_ID` | `oauth2-proxy` | Client ID |
| `KEYCLOAK_CLIENT_SECRET` | (secret) | Client Secret |
| `KEYCLOAK_SCOPE` | `openid profile email` | Scope |
| `DATABASE_URL` | `sqlite:///./data/treports.db` | SQLite 路徑 |
| `MAX_UPLOAD_SIZE` | `52428800` (50MB) | 附件單檔上限 |
| `NGINX_PORT` | `8081` | 對外 Port |
| `DEBUG` | `False` | 是否除錯模式 |

---

## 色票

| 用途 | 色碼 |
|------|------|
| Primary | `#3B82F6` (Blue 500) |
| Secondary | `#F59E0B` (Amber 500) |
| Accent | `#06B6D4` (Cyan 500) |
| Success | `#22C55E` (Green 500) |
| Warning | `#F59E0B` (Amber 500) |
| Error | `#C74634` |
| Background | `#F8FAFC` |
| Surface | `#FFFFFF` |
| Border | `#E2E8F0` |
| 主要文字 | `#0F172A` |
| 次要文字 | `#475569` |

無漸層設計，純色系統。

---

## API 端點總覽

### 公開 (無需驗證)
```
GET  /api/health
GET  /api/systems
GET  /api/systems/{code}
GET  /api/systems/{code}/reports
GET  /api/reports/{id}
GET  /api/search?q=&system_code=
GET  /api/tags
GET  /uploads/{report_id}/{filename}
```

### 驗證
```
POST /api/auth/login       (rate limit: 10/min)
POST /api/auth/refresh
GET  /api/auth/me
```

### 後台 (需 Bearer JWT)
```
GET/POST/PUT/DELETE/PATCH  /api/admin/reports/*
GET/POST/PUT/DELETE        /api/admin/tags/*
POST/DELETE                /api/admin/attachments/*
GET                        /api/admin/dashboard/stats
```
