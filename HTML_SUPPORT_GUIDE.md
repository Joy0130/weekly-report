# 週報編輯器 - HTML 區塊支援指南

## 概述

週報編輯器現已支援在 Markdown 中嵌入 HTML 內容區塊。您可以在常規 Markdown 文本中插入標準 HTML 代碼，系統會自動驗證格式並安全地渲染。

## 基本用法

### 方法 1：使用編輯器按鈕（推薦）

1. 在報告內容編輯區中點擊「**插入 HTML 區塊**」按鈕
2. 系統會自動插入一個 HTML 區塊樣板
3. 替換樣板中的內容為您的 HTML 代碼
4. 在預覽模式中查看效果

### 方法 2：手動編寫

在 Markdown 中使用以下語法：

```markdown
# 我的週報

這是普通的 Markdown 文本...

```html
<div>
  <h3>HTML 區塊標題</h3>
  <p>這是 HTML 內容</p>
</div>
```

繼續 Markdown 文本...
```

## 支援的 HTML 標籤

### 文字格式
- `<strong>`、`<b>` — 粗體
- `<em>`、`<i>` — 斜體
- `<mark>` — 標記/高亮
- `<small>` — 小字體
- `<sub>`、`<sup>` — 下標、上標
- `<ins>` — 插入文本
- `<del>` — 刪除文本

### 結構標籤
- `<p>` — 段落
- `<div>` — 容器
- `<h1>` 到 `<h6>` — 標題
- `<section>`, `<article>`, `<aside>`, `<nav>`, `<header>`, `<footer>` — 語意標籤
- `<blockquote>` — 引用區塊
- `<pre>`, `<code>` — 預格式化代碼

### 列表
- `<ul>`, `<ol>`, `<li>` — 無序/有序列表
- `<dl>`, `<dt>`, `<dd>` — 定義列表

### 表格
- `<table>`, `<thead>`, `<tbody>`, `<tfoot>` — 表格結構
- `<tr>`, `<th>`, `<td>` — 行和單元格

### 其他
- `<hr>` — 水平線
- `<figure>`, `<figcaption>` — 圖表和圖說
- `<details>`, `<summary>` — 可收起區塊
- `<a>` — 超連結

## 支援的屬性

| 屬性 | 適用標籤 | 說明 |
|------|---------|------|
| `href` | `<a>` | 連結目標 |
| `title` | 所有標籤 | 懸停提示 |
| `target` | `<a>` | 打開方式（如 `_blank`） |
| `rel` | `<a>` | 關係類型（如 `noopener noreferrer`） |
| `id` | 所有標籤 | 元素識別符 |
| `class` | 所有標籤 | CSS 類別 |
| `style` | 所有標籤 | 內聯樣式 |
| `colspan` | `<th>`, `<td>` | 表格列合併 |
| `rowspan` | `<th>`, `<td>` | 表格行合併 |
| `width` | `<table>`, `<img>` | 寬度 |
| `height` | `<table>`, `<img>` | 高度 |
| `alt` | `<img>` | 替代文本 |
| `src` | `<img>` | 圖片來源 |

## 實用範例

### 例 1：格式化表格

```html
<table>
  <thead>
    <tr>
      <th>部門</th>
      <th>完成度</th>
      <th>狀態</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>開發團隊</td>
      <td>85%</td>
      <td><strong style="color: #10B981;">進行中</strong></td>
    </tr>
    <tr>
      <td>設計團隊</td>
      <td>100%</td>
      <td><strong style="color: #059669;">已完成</strong></td>
    </tr>
  </tbody>
</table>
```

### 例 2：內聯樣式

```html
<div style="background: #F0F9FF; padding: 1rem; border-radius: 8px; border-left: 4px solid #3B82F6;">
  <h4 style="margin: 0 0 0.5rem 0; color: #1E40AF;">重要提醒</h4>
  <p style="margin: 0; color: #1E3A8A;">
    本週需要完成所有 API 測試，預計在周五前提交。
  </p>
</div>
```

### 例 3：複合內容

```html
<section>
  <h3>項目進度總結</h3>
  <article>
    <h4>第一階段</h4>
    <p>已完成基礎架構搭建</p>
    <ul>
      <li>數據庫設計 ✓</li>
      <li>API 框架 ✓</li>
      <li>前端模板 ✓</li>
    </ul>
  </article>
  <article>
    <h4>第二階段</h4>
    <p>進行中...</p>
    <ul>
      <li>功能集成</li>
      <li>性能優化</li>
      <li>安全測試</li>
    </ul>
  </article>
</section>
```

## 安全性和驗證

### ✅ 系統會自動檢查

1. **HTML 格式驗證** — 確保代碼符合 W3C 標準
2. **標籤白名單** — 只允許安全的內容標籤
3. **屬性過濾** — 移除危險的事件處理器和腳本
4. **XSS 防護** — 使用 DOMPurify 庫進行清理

### ❌ 禁止的內容

以下內容將被自動移除或顯示錯誤：

- `<script>` — JavaScript 代碼（XSS 防護）
- `<style>` — 嵌入樣式表
- `<iframe>` — 內嵌框架
- `onclick`, `onload` 等事件處理器
- `javascript:` 協議的連結

**原因**：確保系統安全，防止惡意代碼注入。

## 預覽和編輯

### 在編輯器中預覽

1. 點擊 EasyMDE 工具欄中的「**Preview**」按鈕
2. 您的 HTML 區塊會即時顯示，展示最終效果
3. 如有格式錯誤，會顯示紅色警告信息

### 全螢幕模式

- 每個 HTML 區塊右上角有「🖢 全螢幕」按鈕
- 點擊可將區塊擴展至全螢幕以方便查看
- 再次點擊或按 ESC 返回

## 常見問題

### Q1：我的 HTML 顯示了警告「驗證失敗」

**A**：檢查以下幾點：
- 所有標籤都正確關閉（`<div>...</div>`，不是 `<div...>`）
- 屬性值用引號括起（`style="color: red"`）
- 不要使用禁止標籤（script, iframe 等）

**例子**：
```html
<!-- ❌ 錯誤 -->
<div>未關閉的 div

<!-- ✓ 正確 -->
<div>已關閉的 div</div>
```

### Q2：為什麼我的樣式不生效？

**A**：使用 `style` 屬性而非 `<style>` 標籤：
```html
<!-- ❌ 不支持 -->
<style>
  .my-class { color: red; }
</style>

<!-- ✓ 支持 -->
<div style="color: red;">紅色文本</div>
```

### Q3：可以插入圖片嗎？

**A**：可以使用 `<img>` 標籤，但需要提供完整的 URL：
```html
<img src="https://example.com/image.jpg" alt="描述" width="300" height="200">
```

### Q4：如何創建超連結？

**A**：使用 `<a>` 標籤：
```html
<a href="https://example.com" target="_blank" rel="noopener noreferrer">
  點擊此處
</a>
```

## 與 Markdown 混合使用

您可以在同一份報告中混合使用 Markdown 和 HTML：

```markdown
# 週報標題

這是 **Markdown 格式**的文本。

```html
<div style="background: #F0F9FF; padding: 1rem; border-radius: 8px;">
  <strong>重點：</strong> 本週完成了三項重要任務
</div>
```

## 使用本週進度列表

- [x] Markdown 支持（已有）
- [x] Chart.js 圖表（已有）
- [x] Markmap 心智圖（已有）
- [x] **HTML 區塊（新增）**

## 技術細節

### 渲染流程

1. **Markdown 解析** — 用 marked.js 解析 Markdown
2. **HTML 驗證** — 檢查 HTML 格式是否有效
3. **安全清理** — 用 DOMPurify 移除危險內容
4. **渲染顯示** — 在頁面上顯示清理後的 HTML

### 存儲方式

- HTML 區塊與 Markdown 一起存儲在 `content_markdown` 字段
- 使用 ``` ```html ... ``` ``` 語法分隔
- 數據庫完全支持混合內容

## 支援和反饋

如遇到問題或有功能建議：

1. 檢查本指南中的常見問題部分
2. 在編輯器的幫助文檔中查看詳細信息
3. 聯繫系統管理員

---

**版本**：2026-01-01  
**最後更新**：支持 HTML 區塊驗證和渲染
