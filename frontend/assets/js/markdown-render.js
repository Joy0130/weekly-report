/**
 * Markdown 進階渲染工具
 * - 標準 markdown (marked.js + DOMPurify + highlight.js)
 * - ```chart  code block → Chart.js canvas
 * - ```markmap code block → iframe srcdoc (Markmap HTML)
 *
 * 相容 marked v4~v12+ 的 renderer 簽名 (物件 or 三個參數)
 */

(function () {
    let chartCounter = 0;
    let markmapCounter = 0;
    let htmlBlockCounter = 0;
    let markedSetup = false;

    // HTML 區塊沙盒白名單 (renderHtmlBlocks 的 DOMPurify 設定必須沿用同一份清單)
    const HTML_BLOCK_ALLOWED_TAGS = [
        '!DOCTYPE', 'html', 'head', 'body', 'meta', 'title', 'link',
        'b', 'i', 'em', 'strong', 'a', 'p', 'br', 'span', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'ul', 'ol', 'li', 'dl', 'dt', 'dd', 'table', 'thead', 'tbody', 'tfoot', 'tr', 'th', 'td',
        'blockquote', 'pre', 'code', 'hr', 'section', 'article', 'aside', 'nav', 'header', 'footer',
        'figure', 'figcaption', 'details', 'summary', 'mark', 'ins', 'del', 'sup', 'sub', 'small',
        'style'
    ];

    function extractCodeArgs(a, b, c) {
        // marked v10+: renderer.code({ text, lang, escaped })
        // marked v4-v9:  renderer.code(code, lang, escaped)
        if (a && typeof a === "object" && ("text" in a || "lang" in a)) {
            return { code: a.text || "", lang: (a.lang || "").trim(), escaped: !!a.escaped };
        }
        return { code: a || "", lang: (b || "").trim(), escaped: !!c };
    }

    function validateHtml(htmlString) {
        try {
            const parser = new DOMParser();
            const doc = parser.parseFromString(htmlString, 'text/html');
            const errors = doc.querySelectorAll('parsererror');
            if (errors.length > 0) {
                return { valid: false, error: 'HTML 格式錯誤' };
            }
            return { valid: true, error: null };
        } catch (e) {
            return { valid: false, error: e.message };
        }
    }

    function findDisallowedTags(htmlString, allowedTags) {
        const allowedSet = new Set(allowedTags.map(t => t.toLowerCase()));
        try {
            const doc = new DOMParser().parseFromString(htmlString, 'text/html');
            const found = new Set();
            doc.querySelectorAll('*').forEach((el) => {
                const tag = el.tagName.toLowerCase();
                if (!allowedSet.has(tag)) found.add(tag);
            });
            return Array.from(found);
        } catch (e) {
            return [];
        }
    }

    function setupMarked() {
        if (markedSetup) return;
        const renderer = new marked.Renderer();

        renderer.code = function (a, b, c) {
            const { code, lang, escaped } = extractCodeArgs(a, b, c);

            // Chart.js
            if (lang === "chart") {
                const id = `wsr-chart-${++chartCounter}`;
                const encoded = encodeURIComponent(String(code).trim());
                return `<div class="chart-container" data-chart-id="${id}" data-chart-config="${encoded}">
                    <canvas id="${id}"></canvas>
                </div>`;
            }

            // Markmap
            if (lang === "markmap") {
                const id = `wsr-markmap-${++markmapCounter}`;
                const encoded = encodeURIComponent(String(code));
                return `<div class="markmap-container" id="${id}" data-markmap-html="${encoded}">
                    <div class="markmap-header">
                        <span><i class="bi bi-diagram-3 me-1"></i>心智圖</span>
                        <button type="button" class="markmap-fs-btn" title="全螢幕"
                                onclick="window.toggleMarkmapFullscreen('${id}')">
                            <i class="bi bi-arrows-fullscreen"></i>
                        </button>
                    </div>
                    <iframe class="markmap-iframe" sandbox="allow-scripts allow-same-origin"></iframe>
                </div>`;
            }

            // HTML block
            if (lang === "html") {
                const id = `wsr-html-${++htmlBlockCounter}`;
                const validation = validateHtml(code);
                if (!validation.valid) {
                    return `<div class="alert alert-warning" role="alert">
                        <i class="bi bi-exclamation-triangle me-1"></i>
                        <strong>HTML 驗證失敗：</strong> ${escapeHtml(validation.error)}
                    </div>`;
                }
                const disallowed = findDisallowedTags(code, HTML_BLOCK_ALLOWED_TAGS);
                const warningHtml = disallowed.length ? `<div class="alert alert-warning html-block-tag-warning" role="alert">
                        <i class="bi bi-exclamation-triangle me-1"></i>
                        <strong>偵測到不允許的標籤：</strong> ${escapeHtml(disallowed.join('、'))}
                        <br>基於安全性考量，這些標籤（含其內容/屬性）在預覽中會被自動移除。
                    </div>` : "";
                const encoded = encodeURIComponent(String(code).trim());
                return `${warningHtml}<div class="html-block-container" id="${id}" data-html-content="${encoded}">
                    <div class="html-block-header">
                        <span><i class="bi bi-code me-1"></i>HTML 區塊</span>
                        <button type="button" class="html-block-fullscreen-btn" title="全螢幕"
                                onclick="window.toggleHtmlBlockFullscreen('${id}')">
                            <i class="bi bi-arrows-fullscreen"></i>
                        </button>
                    </div>
                    <iframe class="html-block-iframe" sandbox="allow-same-origin"></iframe>
                </div>`;
            }

            // 一般程式碼 + highlight
            let html = escaped ? code : escapeHtml(code);
            if (lang && typeof hljs !== "undefined" && hljs.getLanguage(lang)) {
                try {
                    html = hljs.highlight(code, { language: lang }).value;
                    return `<pre><code class="hljs language-${lang}">${html}</code></pre>`;
                } catch {}
            }
            return `<pre><code${lang ? ` class="language-${lang}"` : ""}>${html}</code></pre>`;
        };

        marked.setOptions({ gfm: true, breaks: false, renderer });
        markedSetup = true;
    }

    function renderCharts(container) {
        container.querySelectorAll(".chart-container[data-chart-config]").forEach((box) => {
            const canvas = box.querySelector("canvas");
            if (!canvas || canvas.dataset.rendered) return;
            let config;
            try {
                config = JSON.parse(decodeURIComponent(box.dataset.chartConfig || ""));
            } catch (e) {
                box.innerHTML = `<div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle me-1"></i>圖表 JSON 格式錯誤: ${e.message}
                </div>`;
                return;
            }
            config.options = config.options || {};
            config.options.responsive = config.options.responsive !== false;
            config.options.maintainAspectRatio = config.options.maintainAspectRatio !== false;
            try {
                new Chart(canvas, config);
                canvas.dataset.rendered = "1";
            } catch (e) {
                box.innerHTML = `<div class="alert alert-danger">
                    <i class="bi bi-exclamation-triangle me-1"></i>圖表渲染失敗: ${e.message}
                </div>`;
            }
        });
    }

    function renderMarkmaps(container) {
        container.querySelectorAll(".markmap-container[data-markmap-html]").forEach((box) => {
            const iframe = box.querySelector("iframe.markmap-iframe");
            if (!iframe || iframe.dataset.rendered) return;
            const html = decodeURIComponent(box.dataset.markmapHtml || "");
            if (!html.trim()) return;
            iframe.srcdoc = html;
            iframe.dataset.rendered = "1";
        });
    }

    // DOMPurify 的 mXSS 防護機制只要在 <style> 內容中看到疑似標籤的文字
    // (例如 CSS @property 的 syntax: "<percentage>")，就會把整個 <style>
    // 標籤砍掉。這裡先把 <style>...</style> 原封不動抽走、換成無害的
    // placeholder div 餵給 DOMPurify，清完再把原始 CSS 文字塞回去。
    // <style> 內容本身不具備瀏覽器可執行的能力 (不像 <script>)，且此區塊
    // 是渲染在 sandbox="allow-same-origin" 的獨立 iframe 中，不會被
    // 重新解析進頁面其他地方，所以還原 CSS 原文是安全的。
    const STYLE_PLACEHOLDER_ATTR = "data-wsr-style-placeholder";

    function protectStyleBlocks(htmlString) {
        const blocks = [];
        const protectedHtml = htmlString.replace(
            /<style([^>]*)>([\s\S]*?)<\/style>/gi,
            (match, attrs, css) => {
                const idx = blocks.length;
                blocks.push({ attrs, css });
                return `<div ${STYLE_PLACEHOLDER_ATTR}="${idx}"></div>`;
            }
        );
        return { protectedHtml, blocks };
    }

    function restoreStyleBlocks(htmlString, blocks) {
        if (!blocks.length) return htmlString;
        const placeholderRe = new RegExp(
            `<div[^>]*\\s${STYLE_PLACEHOLDER_ATTR}="(\\d+)"[^>]*>\\s*</div>`,
            "gi"
        );
        return htmlString.replace(placeholderRe, (match, idx) => {
            const block = blocks[Number(idx)];
            if (!block) return "";
            return `<style${block.attrs}>${block.css}</style>`;
        });
    }

    function renderHtmlBlocks(container) {
        container.querySelectorAll(".html-block-container[data-html-content]").forEach((box) => {
            const iframe = box.querySelector("iframe.html-block-iframe");
            if (!iframe || iframe.dataset.rendered) return;
            const htmlContent = decodeURIComponent(box.dataset.htmlContent || "");
            if (!htmlContent.trim()) return;

            const { protectedHtml, blocks } = protectStyleBlocks(htmlContent);

            const sanitized = DOMPurify.sanitize(protectedHtml, {
                ALLOWED_TAGS: HTML_BLOCK_ALLOWED_TAGS,
                ALLOWED_ATTR: [
                    'href', 'title', 'target', 'rel', 'id', 'class', 'style', 'lang', 'charset', 'name', 'content',
                    'colspan', 'rowspan', 'width', 'height', 'alt', 'src', STYLE_PLACEHOLDER_ATTR
                ],
                ALLOW_DATA_ATTR: false,
                FORCE_BODY: false,
                RETURN_DOM: false,
                WHOLE_DOCUMENT: true,
            });

            const cleanHtml = restoreStyleBlocks(sanitized, blocks);

            iframe.addEventListener("load", () => {
                try {
                    const doc = iframe.contentDocument;
                    const h = Math.max(
                        doc.documentElement.scrollHeight,
                        doc.body ? doc.body.scrollHeight : 0
                    );
                    if (h > 0) iframe.style.height = `${h}px`;
                } catch (e) {
                    // 跨來源或其他限制時，維持 CSS 預設高度
                }
            });

            iframe.srcdoc = cleanHtml;
            iframe.dataset.rendered = "1";
        });
    }

    function buildTOC(container, tocEl, accentColor) {
        if (!tocEl) return;
        const headers = container.querySelectorAll("h1, h2, h3, h4");
        if (!headers.length) {
            tocEl.innerHTML = '<div class="text-muted-custom" style="font-size:0.85rem;">無章節</div>';
            return;
        }
        const items = [];
        headers.forEach((h, i) => {
            const id = `sec-${i}`;
            h.id = id;
            const level = parseInt(h.tagName.substring(1));
            items.push(`<a href="#${id}" class="toc-item toc-level-${level}">${escapeHtml(h.textContent)}</a>`);
        });
        tocEl.innerHTML = items.join("");
        if (accentColor) tocEl.style.setProperty("--card-color", accentColor);
    }

    function escapeHtml(s) {
        return String(s || "").replace(/[&<>"']/g, c => ({
            "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
        }[c]));
    }

    window.toggleMarkmapFullscreen = function (id) {
        const box = document.getElementById(id);
        if (box) box.classList.toggle("fullscreen");
    };

    window.toggleHtmlBlockFullscreen = function (id) {
        const box = document.getElementById(id);
        if (box) box.classList.toggle("fullscreen");
    };

    /**
     * @param {HTMLElement} container
     * @param {string} md
     * @param {object} opts - { systemColor, tocElement, hideHtmlBlockHeader }
     */
    window.renderMarkdown = function (container, md, opts = {}) {
        setupMarked();
        const rawHtml = marked.parse(md || "");
        const cleanHtml = DOMPurify.sanitize(rawHtml, {
            ADD_ATTR: [
                "target", "rel",
                "data-chart-id", "data-chart-config",
                "data-markmap-html",
                "data-html-content",
                "sandbox", "onclick", "srcdoc",
            ],
            ADD_TAGS: ["mark", "iframe"],
            ALLOW_UNKNOWN_PROTOCOLS: true,
        });
        container.innerHTML = cleanHtml;

        if (opts.hideHtmlBlockHeader) {
            container.querySelectorAll(".html-block-container").forEach((box) => {
                box.classList.add("html-block-flat");
                if (!box.querySelector(".html-block-flat-fs-btn")) {
                    const btn = document.createElement("button");
                    btn.type = "button";
                    btn.className = "html-block-flat-fs-btn";
                    btn.title = "全螢幕";
                    btn.innerHTML = '<i class="bi bi-arrows-fullscreen"></i>';
                    btn.addEventListener("click", () => window.toggleHtmlBlockFullscreen(box.id));
                    box.appendChild(btn);
                }
            });
        }

        if (opts.tocElement) buildTOC(container, opts.tocElement, opts.systemColor);

        // iframe 需要即时渲染，不要延迟
        renderHtmlBlocks(container);

        setTimeout(() => {
            renderCharts(container);
            renderMarkmaps(container);
        }, 0);
    };
})();
