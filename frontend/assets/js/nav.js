/**
 * 頂部 Nav 元件 + 全站搜尋
 */
(function () {
    const NAV_HTML = `
    <nav class="navbar navbar-expand-lg app-navbar sticky-top">
        <div class="container">
            <a class="navbar-brand" href="/">
                <span class="brand-icon">
                    <i class="bi bi-file-earmark-bar-graph"></i>
                </span>
                <span>週報系統</span>
            </a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse"
                    data-bs-target="#mainNav">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="mainNav">
                <ul class="navbar-nav me-auto mb-2 mb-lg-0">
                    <li class="nav-item">
                        <a class="nav-link" href="/" data-nav="home">
                            <i class="bi bi-house-door me-1"></i>首頁
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/catalog.html?system=SAP" data-nav="sap">
                            <i class="bi bi-diagram-3 me-1"></i>SAP 目錄
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/catalog.html?system=ORACLE" data-nav="oracle">
                            <i class="bi bi-database me-1"></i>Oracle 目錄
                        </a>
                    </li>
                </ul>
                <div class="d-flex align-items-center gap-2" id="navUserArea">
                    <button class="btn btn-outline-primary btn-sm" type="button"
                            onclick="openSearchModal()">
                        <i class="bi bi-search"></i>
                        <span class="ms-1 d-none d-md-inline">搜尋</span>
                    </button>
                    <a href="/admin/login.html" class="btn btn-outline-secondary btn-sm">
                        <i class="bi bi-shield-lock me-1"></i>後台登入
                    </a>
                </div>
            </div>
        </div>
    </nav>

    <!-- 全站搜尋 Modal -->
    <div class="modal fade" id="searchModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">
                        <i class="bi bi-search me-2"></i>全站搜尋
                    </h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <div class="input-group mb-3">
                        <input type="text" class="form-control form-control-lg" id="searchInput"
                               placeholder="輸入關鍵字，例：SAP 資料庫" autocomplete="off">
                        <button class="btn btn-primary" onclick="runSearch()">搜尋</button>
                    </div>
                    <div id="searchResults" style="max-height:60vh; overflow-y:auto;">
                        <div class="text-center text-muted-custom py-4">
                            <i class="bi bi-search" style="font-size:2rem;"></i>
                            <p class="mt-2 mb-0">輸入關鍵字後按 Enter 開始搜尋</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
    `;

    function highlightActive() {
        const path = window.location.pathname;
        const search = window.location.search;
        const links = document.querySelectorAll(".app-navbar .nav-link");
        links.forEach((link) => {
            link.classList.remove("active");
            const key = link.dataset.nav;
            if (key === "home" && path === "/") link.classList.add("active");
            else if (key === "sap" && search.includes("system=SAP")) link.classList.add("active");
            else if (key === "oracle" && search.includes("system=ORACLE")) link.classList.add("active");
        });
    }

    function checkLogin() {
        const token = localStorage.getItem("access_token");
        const userStr = localStorage.getItem("user_info");
        if (!token || !userStr) return;
        try {
            const user = JSON.parse(userStr);
            const area = document.getElementById("navUserArea");
            area.innerHTML = `
                <button class="btn btn-outline-primary btn-sm" type="button"
                        onclick="openSearchModal()">
                    <i class="bi bi-search"></i>
                    <span class="ms-1 d-none d-md-inline">搜尋</span>
                </button>
                <div class="dropdown">
                    <button class="btn btn-light btn-sm dropdown-toggle d-flex align-items-center gap-2"
                            data-bs-toggle="dropdown">
                        <i class="bi bi-person-circle"></i>
                        <span>${user.name || user.preferred_username}</span>
                    </button>
                    <ul class="dropdown-menu dropdown-menu-end">
                        <li><a class="dropdown-item" href="/admin/dashboard.html">
                            <i class="bi bi-speedometer2 me-2"></i>後台管理
                        </a></li>
                        <li><hr class="dropdown-divider"></li>
                        <li><a class="dropdown-item text-danger" href="#" onclick="logout()">
                            <i class="bi bi-box-arrow-right me-2"></i>登出
                        </a></li>
                    </ul>
                </div>
            `;
        } catch (e) {}
    }

    window.logout = function () {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user_info");
        window.location.href = "/";
    };

    // ============ 全站搜尋 ============
    let searchModalInstance = null;

    window.openSearchModal = function () {
        if (!searchModalInstance) {
            searchModalInstance = new bootstrap.Modal(document.getElementById("searchModal"));
        }
        searchModalInstance.show();
        setTimeout(() => document.getElementById("searchInput").focus(), 200);
    };

    window.runSearch = async function () {
        const q = document.getElementById("searchInput").value.trim();
        const box = document.getElementById("searchResults");
        if (!q) {
            box.innerHTML = `
                <div class="text-center text-muted-custom py-4">
                    <p class="mb-0">請輸入關鍵字</p>
                </div>`;
            return;
        }
        box.innerHTML = `
            <div class="text-center py-4">
                <div class="spinner-border spinner-primary" role="status"></div>
            </div>`;

        try {
            const res = await api.search(q);
            if (!res.results.length) {
                box.innerHTML = `
                    <div class="text-center text-muted-custom py-4">
                        <i class="bi bi-inbox" style="font-size:2rem;"></i>
                        <p class="mt-2 mb-0">找不到符合「${escapeHtml(q)}」的週報</p>
                    </div>`;
                return;
            }
            box.innerHTML = `
                <div class="text-muted-custom mb-3">
                    找到 <strong>${res.total}</strong> 筆符合「${escapeHtml(q)}」的結果
                </div>
                <div class="search-result-list">
                    ${res.results.map(r => `
                        <a href="/report.html?id=${r.id}" class="search-result-item">
                            <div class="d-flex align-items-center gap-2 mb-1">
                                <span class="badge" style="background:${r.system_color};color:white;">
                                    ${r.system_code}
                                </span>
                                <span class="text-muted-custom" style="font-size:0.85rem;">
                                    Week ${r.week_no} · ${new Date(r.meeting_date).toLocaleDateString('zh-TW')}
                                </span>
                            </div>
                            <div class="fw-semibold mb-1">${r.name_snippet || r.meeting_name}</div>
                            <div class="text-muted-custom" style="font-size:0.9rem;">
                                ${r.content_snippet || r.summary || ''}
                            </div>
                            ${r.tags?.length ? `<div class="mt-2">${r.tags.map(t =>
                                `<span class="tag-chip" style="background:${t.color}">${t.name}</span>`
                            ).join("")}</div>` : ''}
                        </a>
                    `).join("")}
                </div>
            `;
        } catch (err) {
            box.innerHTML = `<div class="alert alert-danger">搜尋失敗：${err.message}</div>`;
        }
    };

    function escapeHtml(s) {
        return String(s).replace(/[&<>"']/g, c => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
        }[c]));
    }

    document.addEventListener("DOMContentLoaded", function () {
        const target = document.getElementById("app-nav");
        if (target) {
            target.innerHTML = NAV_HTML;
            highlightActive();
            checkLogin();
            // Enter 觸發搜尋
            const input = document.getElementById("searchInput");
            if (input) {
                input.addEventListener("keyup", e => {
                    if (e.key === "Enter") runSearch();
                });
            }
        }
    });
})();
