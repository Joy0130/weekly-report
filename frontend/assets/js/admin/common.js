/**
 * 後台共用邏輯
 * - 驗證登入
 * - 渲染 Sidebar + Topbar
 * - 提供 window.admin API
 */
(function () {
    const SIDEBAR_HTML = `
    <aside class="admin-sidebar">
        <button type="button" class="sidebar-toggle-btn" id="sidebarToggleBtn" title="收合/展開選單">
            <i class="bi bi-chevron-left"></i>
        </button>
        <a href="/admin/dashboard.html" class="sidebar-brand">
            <span class="brand-icon">
                <i class="bi bi-file-earmark-bar-graph text-white"></i>
            </span>
            <span>週報後台</span>
        </a>

        <div class="nav-section">主功能</div>
        <a href="/admin/dashboard.html" class="nav-item-link" data-admin-nav="dashboard" title="儀表板">
            <i class="bi bi-speedometer2"></i><span>儀表板</span>
        </a>
        <a href="/admin/reports.html" class="nav-item-link" data-admin-nav="reports" title="週報管理">
            <i class="bi bi-journal-text"></i><span>週報管理</span>
        </a>
        <a href="/admin/tags.html" class="nav-item-link" data-admin-nav="tags" title="標籤管理">
            <i class="bi bi-tags"></i><span>標籤管理</span>
        </a>
        <a href="/admin/systems.html" class="nav-item-link" data-admin-nav="systems" title="系統管理">
            <i class="bi bi-diagram-3"></i><span>系統管理</span>
        </a>

        <div class="nav-section">其他</div>
        <a href="/" class="nav-item-link" title="返回前台">
            <i class="bi bi-box-arrow-up-right"></i><span>返回前台</span>
        </a>
        <a href="#" class="nav-item-link" onclick="adminLogout(event)" title="登出">
            <i class="bi bi-box-arrow-right"></i><span>登出</span>
        </a>
    </aside>
    `;

    const SIDEBAR_COLLAPSE_KEY = "admin_sidebar_collapsed";

    // 這個 class 實際上是由每個後台頁面 <body> 開頭的 inline script 同步套用的
    // (避免等 common.js 這個外部腳本載入/驗證登入後才套用，畫面先閃一下展開再收合)
    // 這裡呼叫只是保險，確保跟 localStorage 狀態同步
    function applySidebarCollapsedState() {
        const collapsed = localStorage.getItem(SIDEBAR_COLLAPSE_KEY) === "1";
        document.body.classList.toggle("sidebar-collapsed", collapsed);
    }

    window.toggleSidebar = function () {
        const collapsed = document.body.classList.toggle("sidebar-collapsed");
        localStorage.setItem(SIDEBAR_COLLAPSE_KEY, collapsed ? "1" : "0");
    };

    function buildTopbar(pageTitle, user) {
        const initial = (user.name || user.preferred_username || "U").charAt(0);
        return `
        <div class="admin-topbar">
            <h1 class="page-title">${pageTitle}</h1>
            <div class="user-info">
                <div class="logout-countdown" id="logoutCountdown" title="距離自動登出剩餘時間">
                    <i class="bi bi-clock-history"></i>
                    <span id="logoutCountdownText">--:--</span>
                </div>
                <div class="user-avatar">${initial}</div>
                <div>
                    <div style="font-weight:600;font-size:0.9rem;">${user.name || ''}</div>
                    <div style="font-size:0.8rem;color:var(--color-text-muted);">
                        ${user.preferred_username || ''}
                    </div>
                </div>
            </div>
        </div>
        `;
    }

    // ============ 自動登出倒數 ============
    // 重新整理網頁會重新執行整個 script，倒數自然從頭開始，不做任何跨頁保存
    const LOGOUT_WARNING_THRESHOLD = 60; // 秒，低於此值時倒數會變成警示色

    function formatCountdown(totalSeconds) {
        const m = Math.floor(totalSeconds / 60);
        const s = totalSeconds % 60;
        return `${m}:${String(s).padStart(2, "0")}`;
    }

    function startLogoutCountdown() {
        const totalSeconds = parseInt(localStorage.getItem("expires_in"), 10) || 1800;
        const textEl = document.getElementById("logoutCountdownText");
        const badgeEl = document.getElementById("logoutCountdown");
        if (!textEl) return;

        // 用實際時間戳計算剩餘秒數，而不是每次 tick 遞減一個計數器：
        // 分頁切到背景時瀏覽器會節流/暫停 setInterval，若靠遞減計數器，
        // 回到分頁時畫面顯示的秒數會跟實際經過的時間對不上（畫面看起來還有時間，但 token 其實已過期）
        const expireAt = Date.now() + totalSeconds * 1000;
        let timer;

        function tick() {
            const remaining = Math.round((expireAt - Date.now()) / 1000);
            textEl.textContent = formatCountdown(Math.max(remaining, 0));
            if (badgeEl) badgeEl.classList.toggle("logout-countdown-warning", remaining <= LOGOUT_WARNING_THRESHOLD);
            if (remaining <= 0) {
                clearInterval(timer);
                adminLogout();
            }
        }

        tick();
        timer = setInterval(tick, 1000);

        // 分頁從背景切回前景時，setInterval 的累積延遲可能導致畫面沒有即時更新，
        // 這裡強制立即重新計算一次，避免顯示過期的秒數
        document.addEventListener("visibilitychange", () => {
            if (document.visibilityState === "visible") tick();
        });
    }

    function highlightSidebar() {
        const key = document.body.dataset.adminPage;
        document.querySelectorAll(".admin-sidebar .nav-item-link").forEach(a => {
            if (a.dataset.adminNav === key) a.classList.add("active");
        });
    }

    window.adminLogout = function (e) {
        if (e) e.preventDefault();
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        localStorage.removeItem("user_info");
        localStorage.removeItem("expires_in");
        window.location.href = "/admin/login.html";
    };

    /** 檢查登入狀態，未登入導向 login */
    async function requireAuth() {
        const token = localStorage.getItem("access_token");
        if (!token) {
            window.location.href = "/admin/login.html";
            return null;
        }
        try {
            const user = await api.get("/auth/me");
            localStorage.setItem("user_info", JSON.stringify(user));
            return user;
        } catch (e) {
            adminLogout();
            return null;
        }
    }

    async function initAdmin() {
        const user = await requireAuth();
        if (!user) return;

        // Sidebar
        const sidebarMount = document.getElementById("admin-sidebar");
        if (sidebarMount) {
            sidebarMount.innerHTML = SIDEBAR_HTML;
            applySidebarCollapsedState();
            document.getElementById("sidebarToggleBtn")?.addEventListener("click", toggleSidebar);
        }

        // Topbar
        const topbarMount = document.getElementById("admin-topbar");
        if (topbarMount) {
            const title = document.body.dataset.pageTitle || "後台";
            topbarMount.innerHTML = buildTopbar(title, user);
            startLogoutCountdown();
        }

        highlightSidebar();
        window.currentUser = user;

        // 觸發自訂事件供頁面初始化
        document.dispatchEvent(new CustomEvent("admin:ready", { detail: user }));
    }

    // ============ Toast 通知 ============
    window.toast = function (msg, type = "info") {
        const wrap = document.getElementById("toastContainer") || (() => {
            const w = document.createElement("div");
            w.id = "toastContainer";
            w.style.cssText = "position:fixed;top:1rem;right:1rem;z-index:9999;display:flex;flex-direction:column;gap:0.5rem;";
            document.body.appendChild(w);
            return w;
        })();

        const colors = {
            success: "#22C55E",
            error: "#C74634",
            info: "#3B82F6",
            warning: "#F59E0B",
        };
        const icons = {
            success: "check-circle-fill",
            error: "exclamation-triangle-fill",
            info: "info-circle-fill",
            warning: "exclamation-circle-fill",
        };
        const t = document.createElement("div");
        t.style.cssText = `
            background: white;
            padding: 0.85rem 1.25rem;
            border-radius: 10px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
            border-left: 4px solid ${colors[type]};
            display: flex;
            align-items: center;
            gap: 0.75rem;
            min-width: 260px;
            font-size: 0.9rem;
            animation: slideIn 0.2s ease;
        `;
        t.innerHTML = `<i class="bi bi-${icons[type]}" style="color:${colors[type]};font-size:1.2rem;"></i><span>${msg}</span>`;
        wrap.appendChild(t);
        setTimeout(() => {
            t.style.opacity = "0";
            t.style.transition = "opacity 0.3s";
            setTimeout(() => t.remove(), 300);
        }, 3000);
    };

    document.addEventListener("DOMContentLoaded", initAdmin);
})();
