/**
 * API 客戶端封裝
 */
const API_BASE = "/api";

/**
 * 跨分頁通知：優先用 BroadcastChannel，不支援時 fallback 回 localStorage 的 storage 事件。
 * 目前只用來廣播「登出」這種需要跨分頁立即生效的事件；一般的 token 更新本來就會
 * 因為寫入 localStorage 而自動觸發其他分頁的 storage 事件，不需要額外廣播。
 */
const sessionChannel = (() => {
    const CHANNEL_KEY = "admin_session_channel";
    const bc = ("BroadcastChannel" in window) ? new BroadcastChannel(CHANNEL_KEY) : null;
    const handlers = new Set();

    function emit(type) {
        const msg = { type, ts: Date.now(), _r: Math.random() };
        if (bc) {
            bc.postMessage(msg);
        } else {
            // storage 事件只會在「其他」分頁觸發，且需要值真的改變才會 fire，
            // 所以夾帶一個亂數確保每次呼叫都會被視為新值
            localStorage.setItem(CHANNEL_KEY, JSON.stringify(msg));
        }
    }

    function on(type, handler) {
        handlers.add((msg) => { if (msg.type === type) handler(msg); });
    }

    if (bc) {
        bc.onmessage = (e) => handlers.forEach(fn => fn(e.data));
    } else {
        window.addEventListener("storage", (e) => {
            if (e.key !== CHANNEL_KEY || !e.newValue) return;
            try { handlers.forEach(fn => fn(JSON.parse(e.newValue))); } catch { /* 忽略格式錯誤的訊息 */ }
        });
    }

    return { emit, on };
})();
window.sessionChannel = sessionChannel;

class ApiClient {
    getToken() { return localStorage.getItem("access_token"); }
    setToken(token) { localStorage.setItem("access_token", token); }
    clearToken() {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user_info");
        localStorage.removeItem("token_expires_at");
        localStorage.removeItem("refresh_token_expires_at");
    }

    /** 把 /auth/login 或 /auth/refresh 回傳的 token 資料寫入 localStorage（含到期時間戳） */
    storeTokens(tokens) {
        const newExpireAt = Date.now() + tokens.expires_in * 1000;
        const existingExpireAt = parseInt(localStorage.getItem("token_expires_at"), 10) || 0;
        // 明顯比目前記錄的舊，代表是延遲送達的過期回應（例如多分頁 race condition），不覆蓋較新的結果
        if (newExpireAt < existingExpireAt - 2000) return;

        localStorage.setItem("access_token", tokens.access_token);
        if (tokens.refresh_token) localStorage.setItem("refresh_token", tokens.refresh_token);
        localStorage.setItem("token_expires_at", newExpireAt);
        if (tokens.refresh_expires_in) {
            localStorage.setItem("refresh_token_expires_at", Date.now() + tokens.refresh_expires_in * 1000);
        }
    }

    _parseLock(raw) {
        try { return raw ? JSON.parse(raw) : null; } catch { return null; }
    }

    /**
     * 用 refresh_token 換新 access_token，避免使用者被提早踢回登入頁。
     * 多個呼叫同時觸發時共用同一個進行中的 Promise，避免對 Keycloak 重複發請求；
     * 另外用 localStorage 做一個簡單的跨分頁 lock，避免多個分頁在同一瞬間各自
     * 呼叫 /auth/refresh —— Keycloak 的 refresh_token rotation 只認最後一次換發的結果，
     * 同時發出的話會互相覆蓋，導致其中一個分頁拿到的 refresh_token 直接失效。
     */
    async refreshToken() {
        if (this._refreshPromise) return this._refreshPromise;

        this._refreshPromise = (async () => {
            const refreshToken = localStorage.getItem("refresh_token");
            if (!refreshToken) return false;

            const refreshExpireAt = parseInt(localStorage.getItem("refresh_token_expires_at"), 10);
            if (refreshExpireAt && Date.now() >= refreshExpireAt) return false;

            const LOCK_KEY = "refresh_lock";
            const LOCK_TTL = 8000;
            const existingLock = this._parseLock(localStorage.getItem(LOCK_KEY));
            if (existingLock && Date.now() - existingLock.ts < LOCK_TTL) {
                // 別的分頁正在換發中，稍等它寫完，改直接讀它換好的結果，不重複打 API
                await new Promise(r => setTimeout(r, 500));
                const newExpireAt = parseInt(localStorage.getItem("token_expires_at"), 10);
                return !!(newExpireAt && newExpireAt > Date.now());
            }

            const myLockId = `${Date.now()}-${Math.random()}`;
            localStorage.setItem(LOCK_KEY, JSON.stringify({ id: myLockId, ts: Date.now() }));

            try {
                const resp = await fetch(`${API_BASE}/auth/refresh`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ refresh_token: refreshToken }),
                });
                if (!resp.ok) return false;
                this.storeTokens(await resp.json());
                return true;
            } catch {
                return false;
            } finally {
                const lock = this._parseLock(localStorage.getItem(LOCK_KEY));
                if (lock && lock.id === myLockId) localStorage.removeItem(LOCK_KEY);
            }
        })();

        try {
            return await this._refreshPromise;
        } finally {
            this._refreshPromise = null;
        }
    }

    async request(path, options = {}) {
        const buildHeaders = () => {
            const headers = {
                "Content-Type": "application/json",
                ...(options.headers || {}),
            };
            const token = this.getToken();
            if (token && !options.skipAuth) {
                headers["Authorization"] = `Bearer ${token}`;
            }
            return headers;
        };

        let response = await fetch(`${API_BASE}${path}`, { ...options, headers: buildHeaders() });

        // access_token 過期：先嘗試用 refresh_token 換新的，成功的話原請求重打一次，
        // 使用者不會被中斷；只有 refresh 也失敗才真的視為登入已失效
        if (response.status === 401 && !options.skipAuth && !options.skipAuthRedirect) {
            const refreshed = await this.refreshToken();
            if (refreshed) {
                response = await fetch(`${API_BASE}${path}`, { ...options, headers: buildHeaders() });
            }
        }

        if (response.status === 401 && !options.skipAuthRedirect) {
            this.clearToken();
            if (window.location.pathname.startsWith("/admin/") &&
                !window.location.pathname.endsWith("login.html")) {
                window.location.href = "/admin/login.html";
                return;
            }
        }

        if (!response.ok) {
            let errBody;
            try {
                errBody = await response.json();
            } catch {
                errBody = { detail: await response.text() };
            }
            const err = new Error(errBody.detail || `HTTP ${response.status}`);
            err.status = response.status;
            err.detail = errBody.detail;
            err.body = errBody;
            throw err;
        }

        if (response.status === 204) return null;
        const contentType = response.headers.get("content-type") || "";
        if (contentType.includes("application/json")) return response.json();
        return response;
    }

    get(path) { return this.request(path); }
    post(path, data) { return this.request(path, { method: "POST", body: JSON.stringify(data) }); }
    put(path, data) { return this.request(path, { method: "PUT", body: JSON.stringify(data) }); }
    patch(path, data) { return this.request(path, { method: "PATCH", body: data ? JSON.stringify(data) : undefined }); }
    delete(path) { return this.request(path, { method: "DELETE" }); }

    // ============ 公開 ============
    getSystems() { return this.get("/systems"); }
    getSystem(code) { return this.get(`/systems/${code}`); }
    getSystemReports(code, params = {}) {
        const qs = new URLSearchParams(params).toString();
        return this.get(`/systems/${code}/reports${qs ? "?" + qs : ""}`);
    }
    getTags() { return this.get("/tags"); }
    getReport(id) { return this.get(`/reports/${id}`); }
    search(q, systemCode = null) {
        const params = new URLSearchParams({ q });
        if (systemCode) params.set("system_code", systemCode);
        return this.get(`/search?${params.toString()}`);
    }

    // ============ 認證 ============
    login(username, password) {
        return this.request("/auth/login", {
            method: "POST",
            body: JSON.stringify({ username, password }),
            skipAuth: true,
            skipAuthRedirect: true,
        });
    }
    me() { return this.get("/auth/me"); }

    // ============ 後台 - 報表 ============
    adminListReports(params = {}) {
        const qs = new URLSearchParams(
            Object.entries(params).filter(([_, v]) => v !== null && v !== undefined && v !== "")
        ).toString();
        return this.get(`/admin/reports${qs ? "?" + qs : ""}`);
    }
    adminGetReport(id) { return this.get(`/admin/reports/${id}`); }
    adminNextWeek(systemId) { return this.get(`/admin/reports/next-week?system_id=${systemId}`); }
    adminCreateReport(data) { return this.post("/admin/reports", data); }
    adminUpdateReport(id, data) { return this.put(`/admin/reports/${id}`, data); }
    adminDeleteReport(id) { return this.delete(`/admin/reports/${id}`); }
    adminToggleReportStatus(id) { return this.patch(`/admin/reports/${id}/status`); }

    // ============ 後台 - 標籤 ============
    adminListTags() { return this.get("/admin/tags"); }
    adminCreateTag(data) { return this.post("/admin/tags", data); }
    adminUpdateTag(id, data) { return this.put(`/admin/tags/${id}`, data); }
    adminDeleteTag(id) { return this.delete(`/admin/tags/${id}`); }

    // ============ 後台 - 系統 ============
    adminListSystems() { return this.get("/admin/systems"); }
    adminCreateSystem(data) { return this.post("/admin/systems", data); }
    adminUpdateSystem(id, data) { return this.put(`/admin/systems/${id}`, data); }
    adminDeleteSystem(id) { return this.delete(`/admin/systems/${id}`); }
    adminToggleSystemStatus(id) { return this.patch(`/admin/systems/${id}/status`); }
    async adminUploadSystemLogo(id, file) {
        const fd = new FormData();
        fd.append("file", file);
        const token = this.getToken();
        const resp = await fetch(`${API_BASE}/admin/systems/${id}/logo`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` },
            body: fd,
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({ detail: "上傳失敗" }));
            const e = new Error(err.detail || "上傳失敗");
            e.status = resp.status;
            e.detail = err.detail;
            throw e;
        }
        return resp.json();
    }
    adminDeleteSystemLogo(id) { return this.delete(`/admin/systems/${id}/logo`); }

    // ============ 後台 - 儀表板 ============
    adminDashboardStats() { return this.get("/admin/dashboard/stats"); }

    // ============ 後台 - 附件 ============
    async adminUploadAttachments(reportId, files) {
        const fd = new FormData();
        for (const f of files) fd.append("files", f);
        const token = this.getToken();
        const resp = await fetch(`${API_BASE}/admin/reports/${reportId}/attachments`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` },
            body: fd,
        });
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({ detail: "上傳失敗" }));
            const e = new Error(err.detail || "上傳失敗");
            e.status = resp.status;
            e.detail = err.detail;
            throw e;
        }
        return resp.json();
    }
    adminDeleteAttachment(id) { return this.delete(`/admin/attachments/${id}`); }

    // ============ 後台 - 心智圖 ============
    adminGetMindmap(reportId) { return this.get(`/admin/reports/${reportId}/mindmap`); }
    adminSaveMindmap(reportId, data) { return this.put(`/admin/reports/${reportId}/mindmap`, data); }
    adminDeleteMindmap(reportId) { return this.delete(`/admin/reports/${reportId}/mindmap`); }
}

const api = new ApiClient();
window.api = api;
