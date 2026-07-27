# Plan: 後台「系統管理」功能

## Goal
目前「系統」（SAP / Oracle 這類目錄項目）只能靠 `backend/seed.py` 寫死種子資料建立，後台完全沒有介面可以新增、編輯、刪除或調整顯示順序。管理員（後台使用者）需要能透過後台自行管理系統目錄項目——名稱、代碼、描述、顏色、圖示、可選的 logo 圖片、顯示順序、啟用狀態——不必再改程式碼重新部署。

完成的定義：後台新增「系統管理」頁面（`/admin/systems.html`），管理員可以新增/編輯/刪除系統項目、選填上傳 logo 圖片、調整排序與啟用狀態；前台首頁與目錄頁的系統卡片改成完全從 API 資料渲染（不再有寫死的 `SYSTEM_LOGOS` 對照表）。

## 已確認的需求決策
1. **Logo**：支援上傳圖片檔，但為**選填**欄位。沒有上傳 logo 的系統，前台維持顯示 bootstrap icon + 顏色（現有 fallback 邏輯保留）。
2. **排序 + 啟用/停用**：這次一併做。`sort_order` 用數字輸入框手動調整（不做拖曳排序，維持跟現有欄位一致的簡單輸入方式）；`is_active` 用列表上的「點擊切換」badge，UX 比照 `reports.html` 現有的狀態切換（`toggleStatus`）模式。
3. **刪除防呆**：若系統底下已有週報，**禁止刪除**，須先清空/搬移該系統下的週報，錯誤訊息需明確告知筆數。這跟現有 `Report` model 的 `cascade="all, delete-orphan"` 行為不同——新增的刪除端點要在真正執行 DB delete 之前，先查週報數量並擋下。

## 架構 / 流程

```mermaid
flowchart TD
    subgraph Admin["後台 (新增)"]
        SysHtml[admin/systems.html]
        CommonJS[assets/js/admin/common.js<br/>加一個側邊欄連結]
    end

    subgraph BackendNew["後端 (新增)"]
        AdminSysRouter[routers/admin_systems.py<br/>CRUD + logo 上傳/刪除 + status 切換]
    end

    subgraph BackendExisting["後端 (修改)"]
        Models[models.py<br/>System.logo_path 新欄位]
        Schemas[schemas.py<br/>SystemResponse.logo_url]
        PublicSysRouter[routers/systems.py<br/>list/get 帶出 logo_url]
        Main[main.py<br/>掛載新 router]
        Migrate[migrate_schema.py<br/>ALTER TABLE 補欄位]
    end

    subgraph FrontendPublic["前台 (修改)"]
        IndexHtml[index.html<br/>移除 SYSTEM_LOGOS 寫死表]
        CatalogHtml[catalog.html<br/>同上]
    end

    DB[(systems 資料表)]
    Uploads[/uploads/systems/&#123;id&#125;/logo.*<br/>沿用現有靜態檔案掛載/]

    SysHtml -->|CRUD 表單/列表| AdminSysRouter
    CommonJS -.導覽連結.-> SysHtml
    AdminSysRouter --> Models
    AdminSysRouter -->|寫入 logo 檔案| Uploads
    AdminSysRouter --> DB
    Migrate --> DB
    Models --> DB
    PublicSysRouter --> DB
    PublicSysRouter --> Schemas
    IndexHtml -->|GET /api/systems| PublicSysRouter
    CatalogHtml -->|GET /api/systems/:code| PublicSysRouter
    IndexHtml -->|<img src=logo_url>| Uploads

    style SysHtml fill:#dff0d8,stroke:#3c763d
    style CommonJS fill:#dff0d8,stroke:#3c763d
    style AdminSysRouter fill:#dff0d8,stroke:#3c763d
    style Models fill:#dff0d8,stroke:#3c763d
    style Schemas fill:#dff0d8,stroke:#3c763d
    style PublicSysRouter fill:#dff0d8,stroke:#3c763d
    style Main fill:#dff0d8,stroke:#3c763d
    style Migrate fill:#dff0d8,stroke:#3c763d
    style IndexHtml fill:#dff0d8,stroke:#3c763d
    style CatalogHtml fill:#dff0d8,stroke:#3c763d
```

## API 設計

比照 `admin_tags.py` 的 CRUD 模式 + `admin_attachments.py` 的檔案上傳模式：

- `GET /api/admin/systems` — 列表，含 `report_count`（比照 `admin_tags` 用 `usage_count` 的做法）
- `POST /api/admin/systems` — 新增（code 需唯一，大寫正規化）
- `PUT /api/admin/systems/{id}` — 編輯（name/description/icon/color/sort_order，皆為可選欄位，比照 `TagUpdate`）
- `PATCH /api/admin/systems/{id}/status` — 切換 `is_active`（比照 `admin_reports.toggleReportStatus`）
- `POST /api/admin/systems/{id}/logo` — 上傳 logo（`UploadFile`，存到 `UPLOAD_DIR/systems/{id}/`，只允許 jpg/png/gif/webp，限制檔案大小如 5MB）
- `DELETE /api/admin/systems/{id}/logo` — 移除 logo（清空 `logo_path`，刪磁碟檔）
- `DELETE /api/admin/systems/{id}` — 刪除；**先檢查週報數量**，>0 則回 400 附帶筆數訊息，前端顯示在 modal 裡（不是用 `confirm()`，比照這次已經統一過的 Bootstrap Modal 刪除確認樣式）

公開端點 `GET /api/systems`、`GET /api/systems/{code}` 只需要在回傳裡多帶 `logo_url`（由 `logo_path` 組出 `/uploads/systems/{id}/xxx.png`，沒有則為 `null`）。

## Scope

### 可能修改
- `backend/app/models.py`（`System` 加 `logo_path` 欄位）
- `backend/migrate_schema.py`（補欄位的 ALTER TABLE，比照現有 `mindmaps.html_content` 那段寫法）
- `backend/app/schemas.py`（`SystemResponse` 加 `logo_url`）
- `backend/app/routers/systems.py`（list/get 組出 `logo_url`）
- `backend/app/routers/admin_systems.py`（新檔案，CRUD + logo 上傳）
- `backend/app/main.py`（掛載新 router）
- `frontend/admin/systems.html`（新檔案）
- `frontend/assets/js/admin/common.js`（側邊欄加「系統管理」連結）
- `frontend/assets/js/api.js`（加 `adminListSystems` 等方法）
- `frontend/index.html`（移除 `SYSTEM_LOGOS` 寫死表，改用 `sys.logo_url`）
- `frontend/catalog.html`（同上）
- `frontend/assets/css/theme.css` / `frontend.css`（沿用已有的 `.logo-icon` 樣式，通常不需要新增）

### 不會修改
- `backend/app/routers/admin_reports.py`、`public_reports.py`、`auth.py`、`security.py`
- `backend/app/routers/admin_tags.py`（只參考模式，不動它）
- `Report` / `Tag` model 與其既有 CRUD 行為
- `docker-compose.yml`、`nginx.conf`（沿用現有 `/uploads` 靜態掛載，不需新增 volume 或 location）
- `backend/seed.py`（保留作為初始種子腳本，不刪除；後台上線後它仍可用於全新環境初始化）

## 既有可參考的模式
- CRUD router：`backend/app/routers/admin_tags.py`
- 檔案上傳：`backend/app/routers/admin_attachments.py`（uuid 前綴檔名、副檔名白名單、大小限制、`_safe_filename`）
- Schema 補欄位遷移：`backend/migrate_schema.py`
- 後台 CRUD 頁面 UI/JS 風格：`frontend/admin/tags.html`（含新增/編輯表單 + 列表 + 刪除確認 Modal）
- 點擊切換狀態 badge：`frontend/admin/reports.html` 的 `toggleStatus`

## 限制
- 不引入新的第三方套件（Pillow 已經在後端環境可用，若要做 logo 縮圖可以用，但非必要——先直接存原圖，前端用 CSS `object-fit:contain` 顯示，跟這次 SAP/Oracle logo 的做法一致）
- Logo 上傳大小上限抓 5MB，跟附件上傳的 50MB 分開設定（logo 不需要那麼大）
- 刪除防呆邏輯要跟需求決策 #3 一致：有週報就完全擋下，不是警告後仍可刪

## 驗證方式
3 個端到端測試（使用者可觀察層級）：
1. **Happy path**：後台新增一個新系統（填名稱/代碼/顏色，上傳一張 logo 圖片）→ 儲存成功 → 前台首頁立即出現該系統卡片，卡片圖示顯示剛上傳的 logo 圖片。
2. **錯誤情境 A**：對一個底下已有週報的系統按刪除 → 跳出確認 Modal（沿用已統一的樣式），確認後後端擋下並顯示「請先清空此系統下的 N 篇週報」，系統未被刪除，週報資料完好。
3. **錯誤情境 B**：新增系統時代碼輸入重複值（例如已存在的 `SAP`）→ 後端回 400，前端顯示錯誤 toast，未建立重複系統。

手動驗證：用 headless Chrome 截圖檢查 `systems.html` 表單/列表版面，以及前台首頁卡片正確渲染上傳的 logo（沿用這次 session 已經用過的驗證方式）。

## Done definition
- [ ] 3 個端到端測試都通過
- [ ] 後台可以新增/編輯/刪除/排序/啟用停用系統，且能選填上傳 logo
- [ ] 前台 `index.html`、`catalog.html` 不再有任何寫死的 `SYSTEM_LOGOS` 對照表，完全吃 API 回傳的 `logo_url`
- [ ] 刪除防呆邏輯正確擋下有週報的系統
- [ ] 沒有修改「不會修改」清單裡的檔案

## 風險與回滾
- **風險**：`migrate_schema.py` 的 ALTER TABLE 若寫錯，可能讓現有 `wsr-backend` container 啟動失敗（開機腳本會先跑 migrate 才啟動 uvicorn）。
  **緩解**：沿用現有「先 `inspector.has_table` / 檢查欄位是否存在」的防呆寫法，且新增欄位是 nullable，不影響既有資料。
- **風險**：前台拿掉 `SYSTEM_LOGOS` 改吃 API 後，如果某天 API 掛掉或欄位是 null，卡片圖示要能正常 fallback，不能整頁壞掉。
  **緩解**：維持既有「沒有 logo_url 就顯示 bootstrap icon」的 fallback 邏輯（這次改動只是把判斷依據從『寫死表查 code』換成『API 回傳的 logo_url 是否存在』）。
- **回滾**：新功能都是新增檔案 / 新增欄位（非破壞性變更），要回滾只需還原被修改的 5 個既有檔案，並可保留新欄位不用（不影響既有查詢）。

## Open questions
- 這次規劃的「刪除防呆」訊息文案（「請先清空此系統下的 N 篇週報」）是否要順便給一個「移動這些週報到其他系統」的批次功能？**目前規劃是不做**，超出這次範圍，如果需要屬於後續功能。
- Logo 圖片是否需要限制長寬比或自動裁切成統一比例？**目前規劃是不做**，沿用這次 SAP/Oracle logo 的 `object-fit:contain` 做法，讓不同比例的圖片都能正常顯示。
