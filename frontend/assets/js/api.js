/**
 * API 客戶端封裝
 */
const API_BASE = "/api";

class ApiClient {
    getToken() { return localStorage.getItem("access_token"); }
    setToken(token) { localStorage.setItem("access_token", token); }
    clearToken() {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user_info");
        localStorage.removeItem("expires_in");
    }

    async request(path, options = {}) {
        const headers = {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        };
        const token = this.getToken();
        if (token && !options.skipAuth) {
            headers["Authorization"] = `Bearer ${token}`;
        }

        const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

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
