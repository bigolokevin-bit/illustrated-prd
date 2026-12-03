# Output Contract v0.3（冻结版 · 实现与检查的唯一依据）

本文件是 `assets/template.html`、`scripts/check_prd_proto.py` 与所有产物 HTML 的**具体契约**。
DESIGN.md / STUDY-wegoscrm.md 是设计意图与来源研究；本文件是可执行口径。冲突时以本文件为准。
术语：proto 区 = 中间原型；doc 区 = 右侧文档；rail = 左侧场景/页面导航列；chrome = 技能自带 UI（不属于产品原型）。

v0.2 核心变化（相对 v0.1）：三栏布局（rail｜proto｜doc）；**验收场景**成为一等公民——左栏点场景，右栏逐步引导，中间原型真实走交互；spec.json 增加 `scenarios` / `pages`（可选 `roles`）；模板内置**场景引擎**，rail/状态切换器/场景引导/页面注记全部由引擎从内嵌 JSON 渲染，生成者只填产品原型与文档正文。

v0.3 核心变化（相对 v0.2）：版本时间线引擎（`versions[]` ＋ `data-version` / `data-version-remove` 区间显隐 ＋ `#version-switch` 面板）；**版本差异可视化**——doc `version-history` 章节紧跟 `meta`、顶部「本版变化」块、需求卡「本版新增/改造」红标，rail 隐藏本版不适用的项、当前版本首次引入项加红点，原型顶部版本横幅；`pages[]` / `scenarios[]` 可选 `versions` 限定适用版本（E10 校验）。

---

## 1. 文件骨架（ID / class / 属性名为契约，必须逐字一致）

```html
<!DOCTYPE html>
<html lang="{{LANG}}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}} · 图文 PRD</title>
<style>
/* tokens:begin */
:root { /* 默认 tokens，与 assets/tokens.css 逐字一致；品牌化时整块替换，变量名不变 */ }
/* tokens:end */
/* 布局 / rail / doc 样式 / proto 通用样式 / 引导高亮 .hint / 锚点高亮 / 标注徽标 / 响应式，全部内联 */
</style>
</head>
<body data-engine-version="0.3.8">
<!-- illustrated-prd output；引擎版本戳另见 body[data-engine-version] 与 PRD_ENGINE_VERSION（§9）
  Machine-readable spec: <script type="application/json" id="prd-spec"> (parse its text as JSON).
  IDs: R-xxx requirements, IX-xxx interactions, AC-xxx acceptance, Q-xxx questions, S-xx scenarios; versions[] timeline (meta.version = current).
  data_policy=illustrative: ALL displayed data is fake demo data, NOT an API contract.
  Agent reading guide: doc pane section [data-doc-id="agent-guide"].
-->
<header class="topbar" data-chrome="true">
  <h1 class="topbar-title">{{TITLE}}
    <button id="version-switch" type="button" class="topbar-version" aria-haspopup="true" aria-expanded="false">{{VERSION}}</button>
  </h1>
  <div id="version-panel" class="version-panel" data-chrome="true" hidden></div>
  <div class="topbar-controls">
    <span class="data-badge" data-illustrative-badge>{{DATA_BADGE}}</span>
    <button id="annotate-toggle" type="button" aria-pressed="false">标注模式</button>
    <button id="toggle-rail" type="button" aria-pressed="true" title="折叠/展开左栏">⟨ 左栏</button>
    <button id="toggle-doc" type="button" aria-pressed="true" title="折叠/展开文档栏">文档 ⟩</button>
    <button id="export-spec" type="button" title="导出完整 spec.json">导出 spec</button>
  </div>
</header>
<nav class="mobile-tabs" data-chrome="true" aria-label="视图切换">
  <button type="button" data-tab="rail" aria-pressed="false">场景</button>
  <button type="button" data-tab="proto" aria-pressed="true">原型</button>
  <button type="button" data-tab="doc" aria-pressed="false">文档</button>
</nav>
<main class="layout" data-active-view="proto">
  <nav id="rail" class="pane pane-rail" data-chrome="true" aria-label="场景与页面">
    <div class="rail-section" id="role-chips"></div>
    <div class="rail-section"><h2 class="rail-heading" data-i18n="scenarios"></h2><div id="scenario-nav"></div></div>
    <div class="rail-section"><h2 class="rail-heading" data-i18n="pages"></h2><div id="page-nav"></div></div>
  </nav>
  <section id="proto-pane" class="pane pane-proto" aria-label="高保真原型">
    <div class="state-switcher" data-chrome="true" role="group" aria-label="状态切换"></div>
    <div id="prototype" class="prototype" data-active-state="default">
      <!-- SLOT:prototype -->
    </div>
  </section>
  <div id="doc-splitter" class="doc-splitter" data-chrome="true" role="separator" aria-orientation="vertical"></div>
  <aside id="doc-pane" class="pane pane-doc" aria-label="PRD 文档">
    <div class="doc-tabs" data-chrome="true" role="group" aria-label="文档视图">
      <button type="button" data-docview="doc" aria-pressed="true">文档</button>
      <button type="button" data-docview="spec" aria-pressed="false">Spec</button>
      <button type="button" data-docview="json" aria-pressed="false">JSON</button>
    </div>
    <nav id="doc-outline" class="doc-outline" data-chrome="true" aria-label="文档大纲">
      <!-- SLOT:doc-outline -->
    </nav>
    <section id="scenario-guide" data-chrome="true" aria-live="polite"></section>
    <section id="page-note" data-chrome="true"></section>
    <article id="doc-body" class="doc-body">
      <!-- SLOT:doc-body -->
      <section class="doc-section" data-doc-id="agent-guide" id="doc-agent-guide">
        <!-- 模板预置：给开发 Agent 的阅读指引（中英双语，见 §6），生成时不改 -->
      </section>
    </article>
    <div id="spec-doc" class="spec-doc" data-chrome="true" hidden aria-label="readable spec"></div>
    <pre id="spec-view" class="spec-view" data-chrome="true" hidden aria-label="machine readable spec"></pre>
  </aside>
</main>
<script type="application/json" id="prd-spec">
/* SLOT:spec-json */
</script>
<script>
/* SLOT:product-js */
</script>
<script>
/* 契约 JS：场景引擎 + 锚点双向跳转 + 标注模式 + 状态/角色/页面切换 + 移动端 Tabs + 大纲滚动，见 §5。全内联，无外部依赖。 */
</script>
</body>
</html>
```

### 1.1 占位符（生成时必须全部替换；检查器 E1 会扫描残留）

| 占位符 | 位置 | 填什么 |
|---|---|---|
| `{{LANG}}` | `<html lang>` | PRD 语言代码，如 `zh-CN` / `en` |
| `{{TITLE}}` | `<title>` 与 topbar h1 | `meta.title` |
| `{{VERSION}}` | topbar 版本徽标 | `meta.version`，**含 `v` 前缀**（如 `v1.1`）；模板与引擎不再自动追加 `v` |
| `{{DATA_BADGE}}` | 示意数据徽标文本 | 中文产物 `示意数据`；英文产物 `Illustrative data` |
| `<!-- SLOT:prototype -->` | 产品原型 | 产品 UI markup，遵守 §2（含 `.proto-page` 页面块） |
| `<!-- SLOT:doc-outline -->` | 大纲 | `<a href="#doc-<id>" data-outline="<id>">标题</a>`，每个 doc 章节一条 |
| `<!-- SLOT:doc-body -->` | 文档章节 | 遵守 §3；`agent-guide` 章节已预置，不要重复生成 |
| `/* SLOT:product-js */` | 产品示意 JS | 纯前端示意交互 + 场景引擎挂钩（§5.7），纯 JS 文本，不含 `<script>` 标签 |
| `/* SLOT:spec-json */` | JSON script 内 | 完整 spec.json 文本，`<` 一律转义为 `\u003c` |

**引擎自渲染（生成者不填）**：`#role-chips`、`#scenario-nav`、`#page-nav`、`.state-switcher`、`#scenario-guide`、`#page-note` 的内容全部由契约 JS 从内嵌 spec JSON 渲染（§5.2）。模板中这些容器为空。版本相关件——doc `version-history` 章节、原型 `.version-banner`、rail 的版本态（隐藏 / `.v-new-dot`）、需求卡 `.is-current-change` 与红标——同样由引擎创建/更新（§3/§5.2/§5.5/§5.8），生成者不写。
残留检测口径：产物中不得出现 `SLOT:` 字样或 `{{` 字样（JSON 字符串值内也不允许）。

### 1.2 默认 tokens 变量清单（tokens.css 与 spec.json.tokens 的唯一口径）

默认品牌视觉＝**Seakoi Design**（公司设计系统；完整视觉规范见 `references/seakoi-design.md`）。取值口径：功能色取各 ramp 第 7 阶 Normal、soft 取第 1 阶 Light；中性底/边取 Gray/BlueGray；文字用黑色透明度阶。

颜色（colors 映射键 = 变量名去 `--`）：`--bg:#F6F6F7`、`--surface:#FFFFFF`、`--surface-2:#F8F8F8`、`--text:rgba(0, 0, 0, 0.90)`、`--text-muted:rgba(0, 0, 0, 0.60)`、`--border:#DDDDDD`、`--accent:#005DF7`、`--accent-soft:#F0F6FF`、`--success:#00A86C`、`--success-soft:#F0FFF6`、`--warning:#F86F00`、`--warning-soft:#FFF4EA`、`--danger:#ED362C`、`--danger-soft:#FFF3F0`。
间距（spacing 映射）：`--space-1:4px`、`--space-2:8px`、`--space-3:12px`、`--space-4:16px`、`--space-5:24px`、`--space-6:32px`。
其他：`--radius:8px`、`--topbar-h:56px`、`--rail-w:220px`、`--font:-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`。
spec.json.tokens = `{colors:{…}, spacing:{…}, radius:"…", font:"…"}`，值与 tokens.css 逐字一致（`--rail-w` 属布局常量，不进 JSON tokens）。品牌化整块替换时变量名集合不变。

### 1.3 布局 CSS（硬性）

- `.layout { display:grid; grid-template-columns: var(--rail-w) minmax(0,1fr) 6px var(--doc-w, 360px); height: calc(100vh - var(--topbar-h)); }`，各栏 `overflow-y:auto` 独立滚动。`--doc-w` 默认 360px，拖拽时由 JS 改写（clamp 320–720px）。
- **可折叠**：折叠态下被隐藏的项不再是 grid 项，`.layout` 的 `grid-template-columns` 必须重写为与**可见项序列**一一对齐的轨道列表：`body.rail-collapsed .layout` → `minmax(0,1fr) 6px var(--doc-w, 360px)` 且 `#rail` 隐藏；`body.doc-collapsed .layout` → `var(--rail-w) minmax(0,1fr)` 且 `#doc-pane` 与 `#doc-splitter` 隐藏；`body.rail-collapsed.doc-collapsed .layout` → `minmax(0,1fr)`。若保留被隐藏项所占轨道，grid 自动放置会使原型栏错位到 0px 轨道，导致整页空白（v0.3.6 实测 bug，v0.3.7 修复）。`#toggle-rail` / `#toggle-doc` 的 `aria-pressed` 反映展开态（true＝展开）。
- **可拖拽**：`#doc-splitter` 6px、`cursor:col-resize`；pointerdown 捕获 → pointermove 设 `--doc-w`（clamp 320–720）→ pointerup 释放。`@media (max-width:899px)` 下 splitter 隐藏且拖拽不生效（单列 tabs）。**`#doc-splitter` 必须是 `.layout` 的直接子元素**（占第 3 个 6px 轨道，位于 proto 与 doc-pane 之间）；放进 `<aside>` 内不占轨道，会把 `#doc-pane` 挤进 6px 列。
- `#doc-outline` sticky 于 doc 栏顶部（`position:sticky; top:0`）。`#scenario-guide` 与 `#page-note` 在大纲之下、正文之上，随 doc 栏滚动。
- `@media (max-width: 899px)`：`.layout` 单列；`.mobile-tabs` 显示（三个 tab：场景/原型/文档）；`data-active-view="rail|proto|doc"` 决定显示哪个 pane（`.layout[data-active-view=…] .pane-… { display:none }` 隐藏其余）。桌面端 `.mobile-tabs { display:none }`。
- 字体：系统字体栈（tokens `--font`）；无任何 `@import` / 外部字体 / CDN。
- 移动端产品可加手机设备框（装饰容器标 `data-decorative="true"`），放在 `.proto-page` 内或包裹 `#prototype` 内容均可；桌面产品直接铺满中栏。

## 2. proto 区契约

- **页面块**：每个非 `old` 页面一个 `<section class="proto-page" data-page="<page-id>" hidden>…</section>`，全部放在 `#prototype` 内。引擎一次只显示一个页面块（§5.3）；初始全部 `hidden`，引擎 init 时显示第一个非 old 页面。`old` 页面（范围外）**不建**页面块，rail 点击只弹 toast。
- 承载需求的元素加 `data-spec-id="R-xxx"`（可多个元素共享同一 R；一条 R 至少 1 个，可分布在任意页面块）。
- **交互元素**（`button` / `a` / `input` / `select` / `textarea`，或带 `onclick` / `role="button"` 的元素）必须二选一：
  - `data-interaction="IX-xxx"`：对应 spec.json `interactions` 中一条；
  - `data-decorative="true"`：纯装饰（可标在祖先容器上，checker 按最近祖先判定）。
  - chrome（`data-chrome="true"` 自身或祖先）豁免。
- **状态变体**：状态专属内容块加 `data-state-variant="<state-id>"`；共享骨架不加属性、常显。引擎按 `#prototype[data-active-state]` 切换：variant ≠ 当前状态 → `hidden`。`default` 是必备状态。
- **角色变体**（spec 有 `roles` 时）：角色专属内容块加 `data-role-variant="<role-id>"`；引擎按当前角色切换 hidden。一个块可同时带两种 variant，须同时匹配才可见。
- 示意数据所在区块附近必须有可见 `data-illustrative-badge` 徽标（topbar 全局徽标满足 E5；数据表格建议就近再加）。
- 不出现真实接口路径、表名、内部域名。图形用内联 SVG（`xmlns` 豁免外链检查）或 data URI。

## 3. doc 区契约

- 每个章节：`<section class="doc-section" data-doc-id="<id>" id="doc-<id>">`，内含 `<h2>` 标题。
- **章节顺序（硬性）**：`meta` → `version-history`（版本历史）→ `tldr`（0 速读）→ `background` → `scope` → `requirements` → `boundaries` → `open-questions` → `agent-guide`（模板预置，恒在最后）。`background` / `scope` / `boundaries` 按 PRD 实际增删；`meta`、`version-history`、`tldr`、`requirements`、`open-questions`、`agent-guide` 必备，且相对顺序不得改变。需求卡片紧接 `requirements` 章节之后、`boundaries` 之前。
- **版本历史章节（`data-doc-id="version-history"`，引擎自渲染，生成者不写）**：引擎在 init 时若 `#doc-body` 内不存在该章节，则创建并插到 `meta` 之后（`tldr` 之前），同时向 `#doc-outline` 追加 `<a href="#doc-version-history" data-outline="version-history">版本历史</a>`（已存在则复用，不重复插入）。内容＝**当前版本变化块**＋逐版本块（**仅渲染下标 ≤ 当前版 的版本块**——即该版当时已有的历史，绝不显示更晚的版本）：

```html
<section class="doc-section version-history" data-doc-id="version-history" id="doc-version-history">
  <h2>版本历史</h2>
  <div class="version-current" data-version-current="<active id>">
    <h3 class="vc-title">本版变化（<active label>）</h3>
    <ul class="vc-list">
      <li><span class="type-badge type-new|type-mod|type-removed">新增|改造|移除</span><span class="vc-feature">feature</span><span class="vc-sum">points 摘要</span></li>
    </ul>
  </div>
  <article class="version-block is-active" data-version-block="<id>">
    <h3 class="vb-head"><span class="vb-label">label</span><span class="vb-date">date</span><span class="vb-base">基于 <base label>|初始版本</span></h3>
    <p class="vb-summary">summary</p>
    <div class="version-change" data-change-type="new|mod|removed">
      <p class="vc-line"><span class="type-badge type-new|type-mod|type-removed">新增|改造|移除</span><span class="vc-feature">feature</span></p>
      <ul class="vc-points"><li>point</li>…</ul>
      <p class="vc-refs">关联需求：<a href="#doc-R-003">R-003</a>…</p>  <!-- req_refs 非空时 -->
    </div>
    …
  </article>
  …
</section>
```

- 当前 active 版本块加 `.is-active`（`border:1px solid var(--accent)` ＋ `background:var(--accent-soft)`）；其余版本块常态（`border:1px solid var(--border)`，无底色）。`.vc-sum` 为该变更点的一句话摘要（取 `points` 首条，或顿号连接全部），`.vc-points` 逐条列全。
- `type-badge` 语义色＝soft 底＋Normal 字（Seakoi 徽标形制，radius 3px）：`type-new` → `--success-soft`底/`--success`字；`type-mod` → `--warning-soft`底/`--warning`字；`type-removed` → `--danger-soft`底/`--danger`字。
- **需求卡红标**：active version 的 `changes[].req_refs` 命中某需求 `R-xxx` 时，该 `.req-card` 加类 `.is-current-change`（`border-left:3px solid var(--danger)` ＋ `background:var(--danger-soft)`），并在其 `<h3>` 末尾追加 `<span class="req-version-badge" data-version-badge="new|mod">本版新增|本版改造</span>`（`--danger-soft` 底 / `--danger` 字，radius 3px）；`type` 为 `new` → 「本版新增」，`mod` → 「本版改造」，`removed` 不产生徽标。同一 R 被多条 changes 命中时 `new` 优先于 `mod`。未命中的需求卡移除该类与徽标，恢复常态。注入与移除由引擎在 init 与 `setVersion` 时完成，生成者不写。**首版（`base` 为 null）不做「本版新增/改造」标注**——首版无前序可比，不显示红标。
- **需求卡片**：每条 R 一个 `<section class="req-card" data-doc-id="R-xxx" id="doc-R-xxx">`，放在 `requirements` 章节之后（checker 只认 `#doc-pane` 内存在性）。卡片含：
  - `<h3>`：`R-xxx · 标题` + 优先级徽标（P0/P1/P2）+ 状态（confirmed/draft/open）；
  - 描述段；业务规则列表（≤5 条，超出改表格）；验收标准（AC-xxx 逐条含文本；`manual_only` 的 AC 标注「人工验证」）；
  - 关联状态 chips；「在原型中查看」按钮：`<button type="button" class="doc-to-proto" data-target="R-xxx" data-chrome="true">在原型中查看</button>`。
- 未决问题：每条 Q 一行，blocking 标红/加粗；无未决也要有章节并写「无」。
- 大纲链接 `href="#doc-<id>"` 与章节 id 一一对应（E2 校验孤儿）。
- `#scenario-guide` / `#page-note` 由引擎渲染（§5.4/§5.5），生成者不写。
- 版式细则见 `references/prd-format.md`。

## 4. spec.json 契约（schema 见 assets/spec.schema.json）

顶层必填：`meta`、`data_policy`、`tokens`、`requirements`、`interactions`、`acceptance_criteria`、`open_questions`、`scenarios`、`pages`、`versions`。可选顶层：`roles`。

- `meta`: `{title, version, source, scope, language}` 全必填字符串；可选 `prd_mode` ∈ `"full"`（默认）/ `"delta"`。`title` 取 PRD 标题原文（去「PRD：」前缀，保留其余括注）；`version` 取 PRD 文档版本，**一律含 `v` 前缀**（如 `v1.1`；未标注时用 `v0.1`）。当 `versions` 非空时，`version` 必须是 versions 中当前（最后）版本的 id（如 `v1.1`）。`delta` 表示对既有产品的改造 PRD：pages 应携带有意义的 change/entry（全 new 时 W2 告警）。
- `data_policy`: 固定 `"illustrative"`。
- `tokens`: 同 v0.1（colors/spacing/radius/font）。
- `requirements[]`: `{id, title, description, rules[], ui_anchors[], states[], acceptance[], priority, status}`，可选 `versions[]`。
  - `id` 匹配 `^R-\d{3}$`，按 PRD 需求出现顺序从 R-001 递增（重跑稳定性口径）。
  - `title` 逐字取 PRD 需求标题（跨跑稳定）。`description`/`rules` 以 PRD 原文为准（description 简介行、rules 逐条对应规则句统一去句尾句号），允许保义改写，不要求逐字跨跑稳定（A5 口径，见 interactions 条分层稳定表面）。
  - `ui_anchors`：≥1 个 CSS 选择器，指向 proto 区元素（任意页面块内）；至少一个按「`#x` 匹配 id=x 或 data-spec-id=x」近似命中（E2）。锚点命名运行内局部表面。
  - `states`：该需求参与的全局状态 id 子集（default 可省略）。`acceptance`：AC id 引用数组。`priority` ∈ P0/P1/P2；`status` ∈ confirmed/draft/open。
  - `versions`（可选）：该需求存在的版本集，每项匹配 `^v\d+\.\d+$` 且解析到 `versions[].id`（E13）；缺省＝全部版本适用。用于 Spec 视图标注该需求的适用版本，不改变版本门控（页面/场景的 `versions` 才控制 rail 显隐）。
- `acceptance_criteria[]`: `{id, requirement_id, text}`，可选 `manual_only`（布尔，默认 false）。`id` 匹配 `^AC-\d{3}$`，按 R 顺序内出现顺序编号；`requirement_id` 回指一致。`manual_only=true` 表示该 AC 无法在原型走查（如纯后端行为），须人工验证——E9  coverage 豁免的唯一途径。
- `interactions[]`: `{id, trigger, behavior, requirement_id}`；`id` 匹配 `^IX-\d{3}$`；trigger 产品语言+选择器提示；behavior 只描述点击后发生什么，不写 API/表名。**跨跑稳定表面分层（A5 重跑口径）**：① 逐字稳定＝R/AC/Q/S 编号、AC `text`、Q `question`/`blocking`、R `title`、S `title`/`star`/`start`/`role`；② 取 PRD 原文为准、允许保义改写＝R `description`/`rules`；③ 作者化叙事、不要求逐字跨跑稳定＝S `short`/`goal`；④ 运行内局部（同跑一致即可）＝IX 编号、page/role slug、`ui_anchors`/`step.sel` 命名。
- `open_questions[]`: `{id, question, blocking}`；`id` 匹配 `^Q-\d{3}$`。可为空数组。
- **`pages[]`**（≥1 条）：`{id, title, change, entry, description, req_refs[]}`。
  - `id` 匹配 `^[a-z][a-z0-9-]{0,31}$`（slug，如 `apply` / `approval-list`），唯一。
  - `change` ∈ `new` / `mod` / `old`。`old` = 既有且本次不改、显式范围外：`req_refs` 必须为空，`description` 说明为何范围外；rail 点击弹 toast 不导航；不建 proto 页面块。
  - `entry`：入口路径字符串（从现有产品哪里进，如「我的→粉丝」）；full 模式可为空串，delta 模式 mod/old 页建议非空（W2）。
  - `description`：页面改造/功能描述（保留什么、新增什么），非空。
  - `req_refs`：R id 引用数组，必须解析；非 old 页至少 1 条。
  - `versions`（可选）：该页适用的版本 id 数组（每项匹配 `^v\d+\.\d+$` 且解析到 `versions[].id`，否则 E10 FAIL）；缺省＝全部版本适用。语义是**集合**而非区间：active version 不在集合内即视为「本版不适用」——该页在 rail 隐藏、不可导航（§5.2）。用于 delta 递进型 PRD 表达「该页从 v1.2 才有」。
  - 页面 id 与顺序是运行内局部表面（同跑一致即可）。
- **`roles[]`**（可选；存在则 ≥1 条）：`{id, label}`；id 同 slug 正则，唯一。当前身份 chip 由引擎渲染；默认激活第一个。无 roles 时不渲染 chip，场景不得带 role 字段。
- **`versions[]`**（≥1 条，按时间升序）：`{id, label, date, base, summary, changes[]}`。
  - `id` 匹配 `^v\d+\.\d+$`，唯一，按 PRD 时间线升序排列；数组最后一条＝当前版本（`meta.version`）。
  - `label`：版本显示名（如「v1.1 审批增强」）；`date`：该版本日期字符串（如 `2026-11-24`）。
  - `base`：前置版本 id；首版必须为 `null`，其余必须解析到前序版本 id。
  - `summary`：该版本一句话总述，非空。
  - `changes[]`（≥1）：`{feature, type, points[], req_refs?}`——「该版本逐功能主要变化点」。`feature` 功能名非空；`type` ∈ `new` / `mod` / `removed`；`points` 非空字符串数组（主要变化点）；`req_refs` 可选，必须解析。
- **`scenarios[]`**（≥1 条）：`{id, title, short, goal, star, start, role?, preconditions?, steps[], ac_refs[]}`。
  - `id` 匹配 `^S-\d{2}$`，唯一，**按 PRD 中场景出现顺序从 S-01 递增**（重跑稳定性口径）。
  - `title`：场景名（如「成员：提交请假申请」），跨跑逐字稳定；`short`：一句话摘要（rail 显示）；`goal`：业务叙事（谁/处境/目标）。均非空；`short`/`goal` 为作者化摘要/叙事，保义即可，不要求逐字跨跑稳定。
  - `star`：布尔，优先验收场景（rail 显示 ★）。
  - `start`：起始页面 id，必须解析到 pages 且非 old。
  - `role`：可选，必须解析到 roles（roles 不存在时不得出现）。
  - `preconditions`：可选对象 `{state?}`；state 必须 ∈ 全局状态集合。场景-specific 演示数据预置由产品 JS 监听 `prd:scenario-start` 自行处理（§5.7），不进 JSON。
  - `steps[]`（≥1 条）：`{k, t, sel, btn?}`。
    - `k`：步骤键，匹配 `^[a-z0-9][a-z0-9:-]{0,63}$`，场景内唯一。`go:<page-id>` 为保留形式＝导航步（引擎在该页激活时自动完成，page-id 必须解析）；其余为动作步，产品 JS 必须在完成时调 `prdStepDone("k")`（E8 扫描字面调用）。
    - `t`：人话指令（点哪里、做什么），非空。
    - `sel`：CSS 选择器，指向完成该步所点击/操作的元素（引导绿框目标）；必须命中 proto markup（E8）。支持简单选择器（#id / .class / tag / [attr=value] 及其组合，口径同 E2）。
    - `btn`：可选 `{key, label}`——演示辅助按钮（时间快进/自动填表等 UI 做不到的事）。key 匹配 slug 正则；引擎在引导区渲染按钮并派发 `prd:helper`，产品 JS 必须处理（E8 扫描 key 字面出现）。辅助按钮永远带「演示专用」标记。
  - `ac_refs`：≥1 个 AC id 引用，必须解析。**每个 AC 必须被至少一个场景的 ac_refs 覆盖，或标 manual_only**（E9）。
  - `versions`（可选）：该场景适用的版本 id 数组，口径同 `pages[].versions`（集合、每项解析到 `versions[].id`、缺省＝全部适用）。active version 不在集合内的场景在 rail 隐藏、不可启动（§5.2/§5.4）。
- 全局状态集合 = 所有 `requirements[].states` 的并集 ∪ `{default}`。引擎据此渲染状态切换器；DOM 中所有 `data-state-variant` 值必须 ∈ 该集合，`data-role-variant` 值必须 ∈ roles（E7）。

## 5. 契约 JS 行为（模板实现，产物继承）

### 5.1 锚点双向跳转
- **doc→proto**：点击 `.doc-to-proto` 按钮（或标注模式外的 req-card 跳转入口）→ 取目标 R → 在 `#prototype` 找第一个 `[data-spec-id="R"]` → 若其在非激活页面块内，先 `showPage(该页)`；若在非当前 state/role variant 内，先切到对应 state/role → `scrollIntoView({behavior:"smooth",block:"center"})` + `.anchor-flash` 1.6s 后移除。
- **标注模式**：`#annotate-toggle` 切换 `body.annotate` 与 `aria-pressed`。CSS：`body.annotate [data-spec-id]::after { content: attr(data-spec-id); … }`。标注模式下点击 `[data-spec-id]` → 捕获阶段 `preventDefault + stopPropagation` → doc 栏滚到 `[data-doc-id="R"]` 并闪烁；退出恢复产品交互。

### 5.2 引擎自渲染（init 时从内嵌 JSON 一次性构建，之后按状态更新）
- `#role-chips`：roles 存在时渲染「当前身份」标题 + 每角色一个 `<button type="button" class="role-chip" data-role="<id>" aria-pressed="…">label</button>`。
- `#scenario-nav`：每场景一个 `<button type="button" class="scen-item" data-scenario="<id>" aria-pressed="…">`，内含 `<span class="scen-star">★</span>`（star 时）+ `<span class="scen-title">` + `<span class="scen-short">`；版本态类按下方「rail 版本态」加在 `scen-item` 上。
- `#page-nav`：每页面一个 `<button type="button" class="page-item" data-page-nav="<id>" aria-pressed="…">`，内含页面名 + `<span class="change-badge change-new|change-mod|change-old">新增|改造|不改</span>`；版本态类按下方「rail 版本态」加在 `page-item` 上。
- `.state-switcher`：全局状态集合每态一个 `<button type="button" data-state="<id>" aria-pressed="…">`，标签＝状态 id 的产物语言可读名（引擎内置 zh/en 常用态名映射：default 默认/empty 空态/loading 加载中/error 错误/form-error 表单错误/no-permission 无权限；未映射的 id 原样显示）。
- chrome 文案（rail 标题/引导提示/按钮/完成语/错误语/change 徽标/演示专用）由模板内置 zh/en 字符串表按 `document.documentElement.lang` 前缀选择（zh* → zh，其余 → en）。生成者不翻译、不改写。

- `#version-switch` / `#version-panel`：见 §5.8 版本引擎（按钮 label＝当前版本 label＋「 ▾」＋版本数>1 时「 ·N」；面板＝版本列表＋选中版 changelog）。

**rail 版本态**（init 与每次 `setVersion` 重算，逐项按自身 `versions` 与 active version 比较；`versions` 缺省＝全部版本适用，不受影响）：

- active ∉ item.versions → 该 rail 项**直接隐藏**（`hidden` ＋ 类 `.v-future` 供样式/测试识别），不渲染任何未来版本线索（快照语义：旧版视图不出现更晚版本的内容）。
- active === item.versions 中最早一条，且该版本**不是** `versions[]` 首条 → 项内追加 `<span class="v-new-dot" aria-label="新增"></span>`（6px 圆点，`background:var(--danger)`，紧邻标题文字）。
- 其余情况（active ∈ item.versions 但非首次引入，或缺省）→ 常态：不隐藏、无 `.v-new-dot`。
- `.v-future` 项已隐藏、不可点击；`window.prdNavigate` / `go:` 步指向 `.v-future` 页面时**静默不导航**（不切换页面、不弹提示、引擎不改版本）。

### 5.3 页面 / 状态 / 角色切换
- `showPage(id)`：设 `#prototype.dataset.activePage`，遍历 `.proto-page` 设 hidden（≠id 者隐藏），更新 page-nav aria-pressed，渲染 page-note，重算 hint。old 页面点击 → toast（引擎内置 `#toast` 容器，1.8s 自动消失，文案＝「范围外：」+页面 description 截断），不导航。
- `window.prdNavigate(id)`：产品 JS 触发页内导航的公开 API（如列表行点击进详情）。id 为可导航（非 old）页面时等价于 rail 页面导航：调 `showPage(id)`（随之自动完成 `go:<id>` 步、渲染 page-note、重算 hint）；id 未知或 old 时 no-op。自由探索与场景激活期间均可用。
- 状态切换：`[data-state]` 按钮 → 设 `#prototype.dataset.activeState`，遍历 `[data-state-variant]` 按匹配设 hidden，更新 aria-pressed，重算 hint。**导航守卫**：状态变体是页面拥有的（如 form-error 只在申请页、empty 只在列表页）；切到非 `default` 状态时，若激活页面块不含该 `[data-state-variant]`，引擎先 `showPage` 第一个拥有该变体的页面再设状态，避免空白画布。`default` 普适，不导航。
- 角色切换：`[data-role]` chip → 设当前角色（`#prototype.dataset.activeRole`），遍历 `[data-role-variant]` 设 hidden，更新 aria-pressed，重算 hint。
- **手动状态/角色切换退出场景**：用户手动点状态切换器或身份 chip 时，引擎先退出激活场景（清 done/hint、scenario-nav 取消高亮、引导区回自由探索提示），再执行切换——因手动切换破坏了走查前置条件。此退出仅在事件处理层触发；`startScenario`/`reveal` 内部调 setState/setRole/showPage 不退出场景。
- **版本切换**：`#version-switch` 点击开/关 `#version-panel`（同步 aria-expanded）；点面板内 `[data-version-opt]` → `setVersion(id)`（§5.8）；与手动状态/角色切换同理，版本切换退出激活场景回自由探索。
- 可见性判定：元素可见 = 所在页面块激活 ∧ 所有祖先 state-variant 匹配 ∧ 所有祖先 role-variant 匹配 ∧ **版本区间匹配**（§5.8）。

### 5.4 场景引擎
- **启动**（点击 `[data-scenario]`）：
  1. 派发 `document` 级 CustomEvent `prd:reset`（产品 JS 必须恢复演示基线，§5.7）；
  2. 清空 done 集合与 `.hint`；设角色（scenario.role 有则切，无则保持）；设状态（preconditions.state 有则切，无则 default）；
  3. `showPage(scenario.start)`；派发 `prd:scenario-start`（detail={scenario}，产品 JS 可预置场景专属演示数据）；
  4. 渲染引导（§5.5），更新 scenario-nav aria-pressed，重算 hint。
- **进度**：`window.prdStepDone(key)`——当前场景内标记该步 done，更新引导，重算 hint。无激活场景时调用为 no-op。`go:<page-id>` 步在 showPage 命中时自动 done。
- **hint**：找第一个未完成步 → 用 `step.sel` 在 `#prototype` 查询（先激活页面块内，再全 proto）：
  - 命中且可见 → 加 `.hint` 类（CSS：`outline:2px solid var(--success); outline-offset:2px;`），移除旧 hint；
  - 命中但隐藏或不存在 → 不加框，引导区显示 `.guide-error`「引导目标不可见：<sel>」（显式报错，不静默）。
- **完成**：全部 steps done → 引导区显示 `.guide-complete` 成功语（「这个场景走通了。可以换一个场景，或点左侧页面逐个看。」）+ 重新开始按钮。
- **重新开始**：引导区 `[data-guide-action="restart"]` → 以当前场景重新执行启动流程。
- **自由探索**：无激活场景时引导区显示提示语（「先点左侧一个验收场景，右边会一步步带你走。也可以直接点左侧页面逐个看。」）；页面导航/状态/角色照常可用。场景激活期间点**页面导航**不退出场景（go: 步照常自动完成）；手动点**状态切换器/身份 chip** 则退出场景回自由探索（§5.3）。

### 5.5 引导区与页面注记 DOM（引擎渲染，口径固定）
```html
<!-- #scenario-guide 激活时 -->
<h2 class="guide-title">S-01 · 标题</h2>
<p class="guide-goal">goal</p>
<ol class="guide-steps">
  <li class="done|next|todo"><span class="step-mark">✓|序号</span>步骤人话指令</li>
</ol>
<div class="guide-actions">
  <button type="button" class="helper-btn" data-helper="<key>">label <span class="helper-tag">演示专用</span></button> <!-- 仅下一步带 btn 时 -->
  <button type="button" class="guide-restart" data-guide-action="restart">重新开始</button>
</div>
<p class="guide-complete">…</p>  <!-- 全部完成时 -->
<p class="guide-error">…</p>     <!-- hint 目标不可见时 -->
<!-- #page-note 永远渲染当前页 -->
<h2 class="page-note-title">页面名 <span class="change-badge change-…">…</span></h2>
<p class="page-entry">入口：…</p>  <!-- entry 非空时 -->
<p class="page-desc">description</p>
<p class="page-reqs">关联需求：<a href="#doc-R-xxx">R-xxx</a>…</p>  <!-- 点击滚到对应卡片 -->
<!-- .version-banner：#proto-pane 的首个子元素（引擎创建；versions[] 多于 1 条时存在，单版不渲染） -->
<div class="version-banner" data-chrome="true" data-version-banner="<active id>">
  <span class="vbn-label">label</span><span class="vbn-date">date</span><span class="vbn-summary">summary</span>
</div>
```
helper-btn 点击 → 派发 `prd:helper`（detail={key, scenarioId, stepKey}），产品 JS 处理；按钮本身不标记步骤完成。
`.version-banner` 样式：`background:var(--accent-soft)`、`border-left:3px solid var(--accent)`、`border-radius:var(--radius)`、`padding:var(--space-2) var(--space-3)`、`margin-bottom:var(--space-3)`；`.vbn-label` 12/20·600 `var(--accent)`，`.vbn-date` 与 `.vbn-summary` 12/20·400 `var(--text-muted)`（date 后留间隔）。内容全部取自 active 版本的 `label`/`date`/`summary`；标 `data-chrome="true"` 使其豁免交互校验（§2/E4），但它不是产品数据，产品 JS 不得改写。

### 5.6 移动端 Tabs / 大纲
- `[data-tab]` → 设 `.layout.dataset.activeView` + aria-pressed（rail/proto/doc 三态）。
- 大纲点击 → 阻止默认，doc 栏内平滑滚动到目标章节；滚动高亮当前章节（IntersectionObserver 或 scroll 监听任选）。`#page-note` 的关联需求链接同口径滚动。

### 5.7 产品示意 JS 义务（生成者写，SLOT:product-js）
1. 按 IX 条目实现示意交互（内联、纯前端、操作 DOM 假数据），不接任何后端。
2. **必须**监听 `prd:reset`：把产品演示状态恢复基线（列表假数据复原、表单清空、已批准/驳回的行还原等）。场景可重复走查的前提。
3. **必须**在每个动作步完成点调用 `prdStepDone("<k>")`——字面量形式（单/双引号），E8 按字面扫描。禁止别名包装调用。
4. **必须**处理所有声明过的 `btn.key`：监听 `prd:helper`，按 key 分支执行演示辅助（如时间快进、自动填表）。
5. 可监听 `prd:scenario-start` 预置场景专属演示数据（按 detail.scenario.id 分支）。
6. 产品 JS 不得修改 chrome 容器（rail/guide/page-note/state-switcher/topbar）内容。
7. 页内导航（产品原型内部跳转，如列表行→详情）通过 `window.prdNavigate(pageId)` 触发，不要自行切换 `.proto-page` 的 hidden（会绕过引擎状态）。`go:<page-id>` 步的 sel 指向触发导航的产品元素，其点击处理器调 `prdNavigate` 后引擎自动完成该步。
8. **查看/确认类步骤的完成挂钩**：进入详情、看到空态、确认提示等没有点击事件可挂的步骤，产品 JS 必须在引擎状态变化后调 `prdStepDone("<k>")`。金样做法：`MutationObserver` 观察 `#prototype` 的 `data-active-page` / `data-active-state` / `data-active-version`（`attributeFilter`），属性命中目标页/态时标记；无 `MutationObserver` 时用等价值轮询。另在 `prd:scenario-start` 兜底一次——重复进入同一状态时属性值不变，观察器不会再次触发。

### 5.8 版本引擎（时间线 / 区间显隐 / 变更日志）

- `setVersion(id)`：设 `#prototype.dataset.activeVersion`；对**原型区与 doc 区（`#doc-body`）**内所有 `[data-version]` 与 `[data-version-remove]` 元素重算 hidden；重渲染 `#version-panel` 中选中版 changelog；`refresh()`（重算 hint）。默认激活版＝`meta.version` 对应版本。
- **区间语义**：元素标 `data-version="<id>"`＝自该版本起存在、向后延续；可选 `data-version-remove="<id>"`＝自该版本起移除；无版本属性＝首版即存在。可见＝`addIdx <= activeIdx` 且（无 remove 或 `activeIdx < removeIdx`），下标以 versions 数组顺序为准。
- **快照语义（累加、不改旧版）**：产物按版本快照呈现——查看某版时只显示该版及更早版本已存在的全部内容；任何晚于该版才引入/改写的内容必须用 `data-version="<引入版>"` 标注（改写型：旧块 `data-version-remove` 隐藏＋新块 `data-version` 引入），禁止在旧版视图露出。**doc 区同样适用**：需求卡规则/验收条目、验收场景表行、tldr/scope 条目等若属某版新增，必须带 `data-version`；否则切到旧版会「时间穿越」。
- `#version-panel` 渲染：版本列表（每版 `<button type="button" data-version-opt="<id>">` 含 label/date/base），选中版高亮；其下渲染选中版 `changes[]`：每 feature 一块，feature 名＋`type-badge`（`type-new|type-mod|type-removed`，文案新增/改造/移除，soft 底同 §3）＋`points` 列表＋`req_refs` 链到 doc 卡片（`href="#doc-R-xxx"`）。
- **版本差异联动**（init 与每次 `setVersion` 都执行，顺序固定）：
  1. rail：重算每个 `scen-item` / `page-item` 的隐藏态与 `.v-new-dot`（§5.2「rail 版本态」）；
  2. 原型横幅：渲染/更新 `.version-banner`（§5.5）为 active 版 `label`/`date`/`summary`；`versions[]` 仅 1 条时不渲染（已存在则移除）；
  3. doc 版本历史：`.version-current` 的 `data-version-current` 与「本版变化（label）」标题、摘要列表换成 active 版 `changes`；`.version-block.is-active` 移到 active 版块；
  4. doc 需求卡：命中 active 版 `changes[].req_refs` 的 `.req-card` 加 `.is-current-change` 与 `.req-version-badge`（new→「本版新增」、mod→「本版改造」，同 R 多命中 new 优先），其余卡移除两者（§3 需求卡红标）；
  5. `#version-panel` 选中态与 changelog（上条）；
  6. 最后 `refresh()`。
- **与场景正交**：版本不随场景改变（场景启动不预置版本）；场景步骤针对当前版元素，目标被版本隐藏时 hint 显式报错（§5.4）。本版不适用的场景/页面在 rail 隐藏，不可启动或导航（§5.2）。
- **doc 版本历史（引擎渲染，生成者不写）**：`data-doc-id="version-history"` 章节由引擎创建并维护（§3），生成者不在 SLOT:doc-body 中写它；E1 不校验该章节存在性（引擎兜底创建）。旧口径 `data-doc-id="versions"` 不再使用。

### 5.9 布局控件 · Spec 视图 · 导出（引擎实现）

- **折叠**：`#toggle-rail` / `#toggle-doc` 点击切换 `body.rail-collapsed` / `body.doc-collapsed`，同步 `aria-pressed`；不改任何数据或状态。
- **拖拽**：`#doc-splitter` 上 pointerdown（setPointerCapture）→ pointermove 时 `layout.style.setProperty('--doc-w', clamp(window.innerWidth - e.clientX, 320, 720) + 'px')` → pointerup 释放；仅在 `window.innerWidth > 899` 生效。
- **文档栏三视图**：`.doc-tabs [data-docview="doc|spec|json"]` 切换；`doc` 显示 `#doc-outline`＋`#doc-body`，`spec` 隐藏它们并显示 `#spec-doc`（可读规格），`json` 隐藏它们并显示 `#spec-view`（原始 JSON）。默认 `doc`。切换只改显示，不影响版本/场景状态。
- **Spec 视图（可读规格，引擎渲染，v0.3.5）**：`#spec-doc` 由引擎 init 时从 SPEC 渲染（生成者不写其内容），版式为「一个功能点一大节」：
  1. 头部概述：`meta.title`、版本列表（`versions[].id + label`）、数据口径（`data_policy`）；
  2. **功能点节**（每个 R-xxx 一节，按 SPEC 顺序）：id＋标题＋优先级/状态徽标（＋适用版本标注，若该 R 带 `versions`）→ 描述 → 规则清单（`rules[]`）→ 状态（`states[]`，经 stateName）→ 界面锚点（`ui_anchors[]`，等宽）→ 关联交互（`interactions[]` 按 `requirement_id` 分组，`IX-id`＋trigger→behavior）→ 验收标准（`acceptance[]` 解析到 `acceptance_criteria`，`AC-id`＋text＋manual_only 标记）；
  3. **验收场景节**：每个 S-xx：标题/goal/STAR 或 steps（有序列表）/ac_refs；**未决问题节**：`open_questions[]`。
  全部文案经 `t()`/CHROME_STRINGS 双语；字符串一律用 DOM API/textContent 注入（防注入、免转义）；展示**完整** spec（含全部历史版本），不受版本门控；样式用 tokens（卡片、徽标、表格线同 doc 区口径）。
- **JSON 视图**：`#spec-view` 为 `<pre>`，引擎 init 时写入 `JSON.stringify(SPEC, null, 2)`（与内嵌 `#prd-spec` 同源），只读、等宽、可滚动、可选中复制。它展示**完整** spec 原始数据——这是给开发 Agent 逐字段核对的机器可读层。
- **一键导出**：`#export-spec` 点击 → `new Blob([JSON.stringify(SPEC,null,2)], {type:'application/json'})` → 触发下载 `spec.json`（`URL.createObjectURL` + 隐藏 `<a download>`，用后 revoke）。导出内容与 JSON 视图、内嵌 JSON 完全一致。
- **窄屏走查视图联动**：窄屏（`<900px`，单列 `data-active-view` 模式）下，`startScenario` / `exitScenario` 完成后自动 `setView('proto')`，避免停留在左栏（`rail`）视图导致原型与文档均不可见；场景步骤引导仍渲染在文档栏，用户可经「文档」tab 查看。
- **窄屏折叠控件**：窄屏下顶栏隐藏 `#toggle-rail` / `#toggle-doc`（折叠在单列模式无意义），`#export-spec` 保留可见。

## 6. agent-guide 预置内容（模板内固定，双语）

章节 `data-doc-id="agent-guide"`，标题「给开发 Agent 的阅读指引 / Reading guide for coding agents」，要点（生成时逐字保留）：
1. 提取 `<script type="application/json" id="prd-spec">` 的文本并 JSON.parse，即完整需求事实源；旁车 `spec.json`（若交付）与之逐字段一致。
2. ID 约定：R-xxx 需求 / IX-xxx 交互 / AC-xxx 验收 / Q-xxx 未决 / S-xx 验收场景；DOM 锚点 `data-spec-id`（原型）↔ `data-doc-id`（文档）；页面块 `data-page`。
3. `data_policy="illustrative"`：页面所有数据为示意假数据，**不是接口契约**；不要从中反推字段名/表结构。
4. 需求边界以 `requirements` + `acceptance_criteria` 为准；`open_questions` 中 blocking=true 的项未澄清前不要实现相关细节。`manual_only=true` 的 AC 无法在原型走查，须人工验证。
5. `scenarios` 是可执行验收走查：steps 是业务动作序列，`ac_refs` 把场景挂到 AC；`pages` 是原型导航单元，`change`（new/mod/old）与 `entry` 表达改造范围（delta PRD），old＝显式范围外。
6. 页面内的场景引擎与产品示意 JS（prd:reset / prd:scenario-start / prd:helper / prdStepDone）是**演示脚手架**，不是生产架构建议；实现时按需求与 AC 自行设计。
7. 本文件不是生产代码、不是最终视觉稿、不是验收证据；视觉定稿走团队设计工具链。
8. 视觉通道：直接截图本页即为高保真参考；文本通道：读 JSON。两通道同源。

## 7. 检查器语义（check_prd_proto.py 实现口径）

CLI：`python3 scripts/check_prd_proto.py <output.html> [--spec <spec.json>] [--json]`
退出码：0 = 无 E 级违规；1 = 有 E 级违规；2 = 用法/文件/解析硬错误。
逐条输出 `[E1] PASS|FAIL 说明`…，末行 `PRD-PROTO OK requirements=N interactions=M scenarios=S pages=P warnings=K` 或 `PRD-PROTO FAIL errors=N warnings=M`。`--json` 输出机器可读报告。

- **E1 结构与事实源**：HTML 可解析；`script#prd-spec[type="application/json"]` 存在且可 JSON.parse；§4 必填字段齐全（含 scenarios/pages）、id 正则与引用完整性通过；无 `SLOT:` / `{{` 残留；`--spec` 时旁车与内嵌**深度相等**。必备 chrome 节点（18 个 id）：`#rail`、`#scenario-nav`、`#page-nav`、`#proto-pane`、`#doc-pane`、`#prototype`、`#doc-body`、`#scenario-guide`、`#page-note`、`#annotate-toggle`、`#version-switch`、`#version-panel`、`#toggle-rail`、`#toggle-doc`、`#doc-splitter`、`#spec-view`、`#export-spec`、`#spec-doc`；另有 `[data-illustrative-badge]` 与 `.state-switcher` 两项。
- **E2 需求覆盖**：每条 R 在 `#doc-pane` 内有 `[data-doc-id=R]`，且在 `#proto-pane` 内有 ≥1 `[data-spec-id=R]`（任意页面块）；`ui_anchors` 非空且至少一个选择器按 v0.1 近似口径命中 proto 区。附带：大纲链接无孤儿。
- **E3 无孤儿锚点**：DOM 中每个 R- 前缀 `data-spec-id` / `data-doc-id` 解析到 requirements；`data-interaction` 解析到 interactions；`.proto-page` 的 `data-page` 解析到 pages。
- **E4 交互有出处**：proto 区每个交互元素（§2 定义，chrome/decorative 豁免）必须有可解析的 `data-interaction`。
- **E5 示意数据纪律**：`data_policy=="illustrative"` 且 ≥1 `[data-illustrative-badge]` 文本含「示意」或 illustrative（不敏感）。
- **E6 离线单文件**：同 v0.1（href/src/data/action/poster/xlink:href 的 http(s) 外链、CSS url(http…)、外部 link/script 均违规；xmlns 豁免；纯文本 URL 不算）。
- **E7 场景与页面完整性**（JSON+DOM）：
  - scenarios/pages/roles 字段齐全、id 正则、唯一性；start/role/preconditions.state/req_refs/ac_refs/step.btn 等引用全部解析；
  - steps 非空、k 场景内唯一且合正则、t/sel 非空；go: 步的 page-id 解析且非 old；
  - 每个非 old 页面在 `#prototype` 内有 `.proto-page[data-page=<id>]` 块；old 页面无块且 req_refs 为空；
  - 所有 `data-state-variant` 值 ∈ 全局状态集合；`data-role-variant` 值 ∈ roles（无 roles 时不得出现 role-variant）；
  - ac_refs ≥1；非 old 页面 req_refs ≥1。
- **E8 步骤可达**：每个 step.sel 按简单选择器口径命中 `#prototype` markup ≥1 元素；每个非 go 步的 k 在内联 JS 文本中有字面 `prdStepDone("k")` 或 `prdStepDone('k')` 调用；每个 btn.key 在内联 JS 文本中字面出现。
- **E9 场景↔AC 覆盖**：每个 AC 被 ≥1 场景 ac_refs 覆盖，或 `manual_only==true`。未覆盖且未标 manual_only → FAIL 并列出 AC id。
- **E10 版本完整性**：`versions[]` ≥1；id 匹配 `^v\d+\.\d+$` 且唯一、按升序；首版 `base` 为 null、其余解析到前序版本 id；`meta.version` ∈ versions id 且等于末条；`changes` 非空、`feature` 非空、`type` ∈ new/mod/removed、`points` 非空、`req_refs` 可解析；DOM 中所有 `data-version` / `data-version-remove` 值均可解析到 versions id。**扩展**：`pages[].versions` / `scenarios[].versions` 若存在，必须为数组，每项匹配 `^v\d+\.\d+$` 且解析到 `versions[].id`；非数组、值不合正则或解析失败 → E10 FAIL 并列出条目 id 与非法值。字段缺省＝全部版本适用，不报。`data-version-banner` 值若存在须解析到 versions id。
- **E11 布局骨架**：`#doc-splitter` 必须存在，且父元素必须是 `.layout`（直接子元素，占第 3 个 6px 轨道，位于 proto 与 doc-pane 之间）；`.doc-tabs`、`#doc-outline`、`#doc-body`、`#spec-view` 必须位于 `#doc-pane` 内。缺 `.layout` / `#doc-pane` 或节点缺失 → FAIL 报缺项；父级或归属不符 → FAIL 并报源码行号。（实现只验父子/祖先关系，不验 CSS 轨道宽度；轨道正确性由 §1.3 与 E15 样式一致性兜底。）
- **E12 文档结构**：`#doc-body` 内每个 `section.doc-section` 必须有 `id`，且章节间 id 不重复；每个章节 id 必须在 `#doc-outline` 内有 `href="#<id>"` 的对应锚（不要求锚唯一）；大纲锚点指向不存在的章节 → FAIL（`doc-version-history` 例外：该章节由引擎运行期创建，允许静态缺席）；`agent-guide` 章节必须存在（`data-doc-id="agent-guide"` 或 `id="doc-agent-guide"`）；doc-section 数量不得少于大纲锚点数的一半（`2×章节数 ≥ 锚点数`）。章节 id 重复、章节无对应锚、agent-guide 缺失、锚点孤儿、章节数低于下限 → FAIL 并报行号。
- **E13 版本引用**：`requirements[].versions` 若出现，必须是数组，每项匹配 `^v\d+\.\d+$` 且解析到 `versions[].id`（schema 已声明为可选字段，三方一致）；`versions[]` ≥2 时，DOM 必须至少有一处 `data-version` 或 `data-version-remove` 标注。DOM 标注值的解析仍由 E10 统一负责，E13 不重复报。缺省＝全部版本适用；E13 的主拦截是第二条（多版本却删光标注）。
- **E15 tokens 一致**：产物内联 `<style>` 的首个 `:root` 与 `assets/tokens.css` 的 `:root` 变量名集合、值、顺序一致；变量缺失、多出、值不同或顺序不同 → FAIL（缺/多列变量名，值不同附产物行号；顺序不一致在无缺/多/值差时单独报）。`assets/tokens.css` 默认相对检查器脚本解析（`ROOT/assets/tokens.css`）；文件不存在或读取失败 → WARN 并跳过。
- **W1 告警**：`[data-doc-id="tldr"]` 存在非空；每条 R 的 acceptance 非空。
- **W2 告警**：`meta.prd_mode=="delta"` 时：所有页面 change 均为 new → 告警；mod/old 页面 entry 为空 → 告警。
- **W3 引擎关键行为痕迹（告警）**：契约 JS 块文本必须包含 `prd:reset`、`applyRailVersionState`、`PRD_ENGINE_VERSION`；缺失逐项 WARN，不影响退出码。W3 即原 E14 降级而来；待 template 与金样均稳定带引擎版本戳后，「缺 `PRD_ENGINE_VERSION`」一项可升回 E14 阻塞退出码（§9）。

错误级编号为 E1–E13、E15（E14 已并入 W3，不单列）；告警级为 W1–W3。

实现提示：沿用 v0.1 的 HTMLParser 标签栈（区域归属 proto/doc/chrome/rail、祖先关系、void 元素不入栈、script 原始文本收集）。内联 JS 文本 = 所有无 src 的 `<script>`（排除 application/json）内容拼接。选择器引擎复用 E2 实现。

## 8. 生成纪律（SKILL.md S3 的硬约束）

1. 复制 template.html 为产物，只替换 §1.1 占位符与 SLOT，不重绘壳、不改契约 ID/属性名、不写引擎自渲染容器。
2. 品牌化：整块替换 tokens:begin/end 之间内容（变量名不变），同步 spec.json tokens。
3. spec.json 先行（S2）：先写 requirements/AC，再写 pages，再写 scenarios（步骤从 AC 反推走查路径），最后 IX/Q。doc 卡片与 proto 锚点都从它派生；内嵌 JSON 与旁车逐字段一致。
4. 一条 R 至少一个 proto 锚点 + 一个 doc 卡片；一个交互元素一条 IX 或 decorative；一个 AC 至少一个场景覆盖或 manual_only。
5. 场景步骤必须是真实可走的交互序列：sel 指向真实存在的元素，动作步有 prdStepDone 挂钩，辅助按钮有 prd:helper 处理。写不出可走步骤的 AC → manual_only，不编造交互。
6. 产品 JS 履行 §5.7 全部义务（尤其 prd:reset 基线恢复——场景可重复走查的前提）。
7. 产物语言随 PRD；chrome 文案由引擎字符串表自动选择；属性名与 ID 不变。
8. 多页产品仍按页/流程拆分多文件＋索引页（共享 tokens）；单文件内的 pages 是同一页面/流程内的导航单元，不是整站。
9. 原型遵循 **Seakoi Design** 视觉规范：token 按 §1.2、正文 14/22、圆角控件 4／卡片 8／徽标 3，组件外观（button / input / select / table / card / tag / badge / empty / alert）按 `references/seakoi-design.md` §5 用静态 CSS 复现 antd 形制，**不引入 React/antd 库**（原型是离线单文件，交互为示意）；品牌覆写走 §8.2 整块换 tokens（变量名不变）。
10. 版本标注纪律：S1 接单先问「本次 PRD 是否基于该技能产出的前置版本、前置产物在哪」，有则建 versions[] 时间线并在 proto 元素上标 `data-version`（引入版）/`data-version-remove`（移除版）；写不出真实双版本时仍保留单版 versions[]；版本 id 按 PRD 时间线递增，当前版＝末条。页面/场景只在某版之后才提供时，用可选 `versions` 数组声明（rail 隐藏本版不适用的项，当前版首次引入项加红点）；版本历史章节、版本横幅与需求卡红标全由引擎渲染，生成者只需保证 `changes[].req_refs` 指向真实 R。**快照纪律：查看旧版时不得出现更晚版本的任何内容**（含 doc 正文与版本历史条目）——快照式累加，绝不改写旧版文本；doc 中属某版新增的片段须标 `data-version`，改写型用 `data-version-remove` 隐藏旧块＋新块 `data-version` 引入。

## 9. 模板同步与引擎版本戳（生成后必跑）

**单一事实源＝`assets/template.html`**；`examples/leave-approval/output.html` 的三块共享内容由 `scripts/sync_assets.py` 逐字同步：

| 块 | 标记（每文件恰好一对） | 覆盖内容 |
| --- | --- | --- |
| `tokens` | `/* tokens:begin */` … `/* tokens:end */` | 首个 `<style>` 内的 `:root` 默认 tokens（§1.2） |
| `style` | `<!-- @@sync:style@@ -->` `<style>…</style>` `<!-- @@end:style@@ -->` | 整块布局/组件样式 |
| `engine` | `<!-- @@sync:engine@@ -->` `<script>…</script>` `<!-- @@end:engine@@ -->` | 契约 JS 引擎（§5） |

- `python3 scripts/sync_assets.py --check`：逐字比对三块；exit 0＝全等，1＝有差异（打印首处差异行），2＝标记缺失/重复/包裹标签不合规。`--write` 以模板覆盖金样。
- **生成器禁止修改标记之间的内容**：产物从模板复制后，`style` 与 `engine` 两块必须与模板逐字一致；品牌化只允许替换 `tokens:begin/end` 之间的值（变量名与顺序不变，§8.2），并同步 `spec.json.tokens`。
- **生成后必跑**：`python3 scripts/sync_assets.py --check --golden <产物.html>` 的 `style` / `engine` 两块必须 OK；默认品牌产物三块全等。金样作为默认品牌基准，`python3 scripts/sync_assets.py --check` 必须整体 exit 0。品牌化产物 `tokens` 块预期有差异，仅此一块允许，且 `spec.json.tokens` 必须与之同步。
- **引擎版本戳**：契约 JS 顶部 `var PRD_ENGINE_VERSION = "x.y.z";`，`<body data-engine-version="x.y.z">` 同值；`x.y.z` 随技能发布更新。W3 侦测 `PRD_ENGINE_VERSION` 字面存在（缺失告警，不阻塞）。发布前两者必须存在且一致——用户报 bug 时以该版本判定引擎代际。
- **E14 → W3 升降条件**：当前原 E14（引擎关键痕迹）并入 W3。当 template 与金样均带引擎版本戳、且连续两次发布 `sync_assets.py --check` 全绿（标记与引擎块稳定），可把「缺 `PRD_ENGINE_VERSION`」单项升回 E14 阻塞退出码；`prd:reset`、`applyRailVersionState` 两项继续留 W3，因产品 JS 与引擎边界可能正当变动。
