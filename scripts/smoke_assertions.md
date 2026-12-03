# smoke_ui.py 断言清单（illustrated-prd 运行时探针 · SKILL S5）

工具：`python3 scripts/smoke_ui.py [HTML路径]`（默认 `examples/leave-approval/output.html`）。
运行环境要求：本机 Chrome/Chromium（按 `chrome` → `google-chrome` → `google-chrome-stable` → `chromium` → `/Applications/Google Chrome.app/...` → Chromium/Edge/Brave 顺序探测）。找不到浏览器 → `SMOKE SKIP` 且 exit 0，绝不让无 Chrome 的机器变红。
判定值来源：1440×900 视口下的真实 computed style / 元素矩形 / 事件处理结果，而不是静态源码扫描。

## 断言（编号 / 内容 / 当前状态）

| # | 断言 | 判定方法（运行时） | 当前状态 |
|---|---|---|---|
| 01 | 无 console error | `window.onerror` + `unhandledrejection` + `console.error` 收集器（在产物脚本前注入），末尾结算；favicon 噪声除外 | PASS |
| 02 | `.layout` 计算栅格 ≥2 列非零轨 | `getComputedStyle(.layout).gridTemplateColumns` 解析，>0 的轨道数 ≥2 | PASS |
| 03 | 点 `#toggle-rail` 后 `#prototype` 宽度 >500px（防轨道错位回归） | 点击后强制布局，`getBoundingClientRect().width` | PASS |
| 04 | 双折叠（左栏+文档）后 `#prototype` 仍非零宽 | 再点 `#toggle-doc`，宽度 >0 | PASS |
| 05 | 展开恢复后 `#prototype` 宽度与初始一致 | 再点两次恢复，宽度差 ≤2px 且 body 无 `rail-collapsed/doc-collapsed` | PASS |
| 06 | `#doc-splitter` 是 `.layout` 直接子元素 | `splitter.parentElement === .layout` | PASS |
| 07 | Spec/JSON 页签：可读规格非空、`#spec-view` JSON.parse 成功且含 `versions` | 点 `[data-docview=spec]` → `#spec-doc` 可见且去空白长度 >50；点 `[data-docview=json]` → `#spec-view` 可见，`JSON.parse` 后 `versions` 非空 | PASS |
| 08 | 切回文档页签后 `#doc-body` 可见 | 点 `[data-docview=doc]`，`#doc-body` 有非零矩形且未 hidden | PASS |
| 09 | `#export-spec` 点击不抛错，导出 blob >10KB 且与内嵌 spec 语义等价 | 拦截 `URL.createObjectURL` 取得 Blob、拦截 `<a download>` 的 click 阻止真下载；`blob.size>10240`，`JSON.parse` 后与 `#prd-spec` 文本深比较相等 | PASS |
| 10 | 顶栏版本按钮文本恰含一个 `vX.Y` | `#version-switch` 文本中 `/v\d+\.\d+/g` 匹配数 == 1 | PASS |
| 11 | rail 快照门控：切到 v1.0 后 v1.1 独有项 hidden 且 rail 文本不含「v1.1」 | 版本面板选 v1.0；`[data-page-nav=detail]` 与 `[data-scenario=S-04]` 的 `hidden===true`；`#rail.innerText`（忽略 hidden 文本）不含 `v1.1` | PASS |
| 12 | `body[data-engine-version] == 0.3.8` | 读取属性值严格等值 | PASS |
| 13 | `<meta name="viewport">` 存在 | `document.querySelector('meta[name="viewport"]')` 非空 | PASS |
| 14 | 所有 `[data-scenario]` 可点击且首屏场景引导文本非空 | 每个场景按钮非 hidden 且有非零矩形；点第一个场景后 `#scenario-guide` 去空白文本长度 >0 | PASS |
| P-A | （原 PENDING-D）四条列表行分别进详情，申请人/理由文本互不相同（B1） | 切回 approver 身份 → 审批列表 4 行逐行点击 → 读 `#detail-applicant` 与「可见的」`#detail-reason`，要求 4 条签名全不同且申请人非空 | PASS（车道 D 已修） |
| P-B | （原 PENDING-D）S-05 结束后经 CTA 进 apply，`#leave-form` 宽度 >0（B2） | 点 S-05（前置 state=empty）→ 点 `#empty-cta` → 读 `#leave-form` 矩形宽度 | PASS（车道 D 已修） |

> P-A / P-B 是「允许失败」项：失败时打印 `PENDING-D …` 但不改变退出码（其余全过即 exit 0）；已修复则打印 `PASS`。因此 P3 引用末行时可能看到 `(+2 PENDING-D)`、`(+1 PENDING-D)` 或 `(+0 PENDING-D)`，以实际运行结果为准。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 14 条基本断言全 PASS（PENDING-D 允许失败）；或未找到 Chrome（`SMOKE SKIP`） |
| 1 | 任一基本断言 FAIL，或自检脚本未产出结果（探针中断） |
| 2 | 传入的 HTML 路径不存在 |

末行固定为机器可读格式：`SMOKE OK 14/14 (+N PENDING-D)` / `SMOKE FAIL X/14 (+N PENDING-D)`。

## 实现方式与取舍

- **注入而非 CDP**：Chrome headless 的 `--dump-dom` 只能看初始 DOM，不能点击。手写 CDP WebSocket 帧可行但重；这里改成向临时副本注入两段脚本：`<body>` 后注入错误收集器（保证产物的 init 错误也能抓到），`</body>` 前注入自检 runner（在产物 `init()` 与 `load` 之后执行）。
- runner 用真实 `el.click()` 驱动折叠、页签、版本切换、导出与场景/行点击；断言结果含中文详情，base64 编码后写进 `<div id="smoke-result">`，由 Python 从 `--dump-dom` 产物中取回。零 pip 依赖。
- 临时目录用完即删（`--keep` 可保留调试）；Chrome 使用独立 `--user-data-dir`，不污染用户配置。
- 原断言文本的三处调整（均以「检意图、不检无关噪声」为准，已在报告中同步）：
  1. **#7** 引擎把 `[data-docview=spec]` 映射到可读规格 `#spec-doc`，`[data-docview=json]` 才映射到 `#spec-view`。探针两个页签都测，覆盖原意「Spec 视图可用且 JSON 可解析」。
  2. **#9** 导出实现是 `JSON.stringify(SPEC,null,2)` 重新序列化，与内嵌原文只差格式化（示例：blob 16545B vs 内嵌 14103B），逐字节相等会误报。探针要求「>10KB + JSON 可解析 + 与内嵌 spec 深度相等」，并打印两者字节数供核对。
  3. **#10** 当前按钮文本是 `v1.1 审批增强 ▾ ·2`（含人工标签与版本数后缀），不是裸 `^vX.Y$`。探针要求「恰有一个 vX.Y 匹配」，用于拦截 `v1.1 v1.1` 这类重复版本号回归；不因文案后缀误报。

## 自验记录（2026-12-03）

```
$ python3 scripts/smoke_ui.py
Chrome : /Applications/Google Chrome.app/Contents/MacOS/Google Chrome
Viewport: 1440x900
... 14 条 PASS ...
PASS  P-A 四条列表行分别进详情，申请人/理由文本互不相同（B1）（已修复，原 PENDING-D）
PASS  P-B S-05 结束后经 CTA 进 apply，#leave-form 宽度 >0（B2）（已修复，原 PENDING-D）
SMOKE OK 14/14 (+0 PENDING-D)
```

```
$ python3 scripts/smoke_ui.py /tmp/definitely-not-here.html
SMOKE FAIL: HTML not found: /tmp/definitely-not-here.html
EXIT=2
```

实测耗时约 3.5s（含 Chrome 启动）。反证：把 `#toggle-rail` 改名后重跑，相关断言 FAIL 且 exit 1，证明失败路径不是空绿。
