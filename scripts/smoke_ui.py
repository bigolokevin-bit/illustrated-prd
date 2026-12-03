#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""smoke_ui.py — illustrated-prd 运行时行为探针（SKILL S5 必跑）。

用法：
    python3 scripts/smoke_ui.py [HTML路径]
    默认 HTML = examples/leave-approval/output.html（金样）

只依赖 python3 标准库 + 本机 Chrome/Chromium。找不到浏览器时打印 SKIP 并 exit 0，
保证无 Chrome 的机器不会因本探针变红。

实现方式（零 pip 依赖，不手写 CDP WebSocket）：
  1. 把产物 HTML 复制到临时目录，在 <body> 后注入 console/error 收集器，
     在 </body> 前注入自检脚本；
  2. 用 Chrome headless `--dump-dom --virtual-time-budget=...` 跑一遍；
  3. 自检脚本把断言结果（base64 JSON）写进 <div id="smoke-result">，
     Python 从 dump 出来的 DOM 里取回并判定。

退出码：
  0  14 条基本断言全 PASS（PENDING-D 允许失败，会打印警告）
  1  任一基本断言 FAIL，或自检脚本没跑出结果
  2  HTML 路径不存在
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_HTML = os.path.join(ROOT, "examples", "leave-approval", "output.html")

VIEWPORT = "1440,900"

# 断言标题（编号 -> 文案）。PENDING 两项单列（B1/B2，车道 D 修复中）。
ASSERTIONS = {
    1: "无 console error",
    2: ".layout 计算栅格 >=2 列非零轨",
    3: "折叠左栏后 #prototype 宽度 >500px（防轨道错位回归）",
    4: "双折叠（左栏+文档）后 #prototype 仍非零宽",
    5: "展开恢复后 #prototype 宽度与初始一致",
    6: "#doc-splitter 是 .layout 直接子元素",
    7: "Spec/JSON 页签：可读规格非空、#spec-view JSON.parse 成功且含 versions",
    8: "切回文档页签后 #doc-body 可见",
    9: "#export-spec 点击不抛错，导出 blob >10KB 且与内嵌 spec 语义等价",
    10: "顶栏版本按钮文本恰含一个 vX.Y",
    11: "rail 快照门控：切到 v1.0 后 v1.1 独有项 hidden 且 rail 文本不含 v1.1",
    12: "body[data-engine-version] == 0.3.8",
    13: "<meta name=viewport> 存在",
    14: "所有 [data-scenario] 可点击且首屏场景引导文本非空",
}

PENDING_TITLES = {
    "A": "四条列表行分别进详情，申请人/理由文本互不相同（B1）",
    "B": "S-05 结束后经 CTA 进 apply，#leave-form 宽度 >0（B2）",
}


# --------------------------------------------------------------------------
# 注入脚本：收集器（在产物自己的脚本之前执行）
# --------------------------------------------------------------------------
JS_COLLECTOR = r"""
(function () {
  'use strict';
  var errs = window.__smokeErrors = [];
  function push(msg) { errs.push(String(msg)); }
  window.addEventListener('error', function (e) {
    push('error: ' + (e.message || '') + ' @' + (e.filename || '') + ':' + (e.lineno || 0));
  });
  window.addEventListener('unhandledrejection', function (e) {
    var r = e && e.reason;
    push('unhandledrejection: ' + String((r && (r.stack || r.message)) || r));
  });
  var origErr = console.error;
  console.error = function () {
    var parts = [];
    for (var i = 0; i < arguments.length; i++) {
      try { parts.push(String(arguments[i])); } catch (x) { parts.push('[unstringifiable]'); }
    }
    push('console.error: ' + parts.join(' '));
    return origErr.apply(console, arguments);
  };
})();
"""


# --------------------------------------------------------------------------
# 注入脚本：自检 runner（在 </body> 前、产物 init 之后执行）
# --------------------------------------------------------------------------
JS_RUNNER = r"""
(function () {
  'use strict';
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function txt(el) { return el ? (el.textContent || '') : ''; }
  function rect(el) { return el ? el.getBoundingClientRect() : { width: 0, height: 0 }; }
  function visible(el) {
    if (!el || el.hidden) return false;
    var cs = window.getComputedStyle(el);
    if (!cs || cs.display === 'none' || cs.visibility === 'hidden') return false;
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  }
  function click(el) { if (!el) throw new Error('click target missing'); el.click(); }
  function sleep(ms) { return new Promise(function (res) { window.setTimeout(res, ms || 0); }); }
  function b64(str) {
    var bytes = new TextEncoder().encode(str);
    var bin = '';
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return window.btoa(bin);
  }
  function deepEqual(a, b) {
    if (a === b) return true;
    if (typeof a !== typeof b) return false;
    if (a === null || b === null || typeof a !== 'object') return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    var ka = Object.keys(a), kb = Object.keys(b);
    if (ka.length !== kb.length) return false;
    for (var i = 0; i < ka.length; i++) {
      if (!Object.prototype.hasOwnProperty.call(b, ka[i])) return false;
      if (!deepEqual(a[ka[i]], b[ka[i]])) return false;
    }
    return true;
  }

  var out = { results: [], consoleErrors: [], info: {}, fatal: '', pendingA: null, pendingB: null };
  function rec(id, ok, detail) {
    out.results.push({ id: id, ok: !!ok, detail: detail == null ? '' : String(detail) });
  }

  async function run() {
    var layout = $('.layout');
    var proto = $('#prototype');
    if (!layout || !proto) throw new Error('.layout / #prototype missing');

    /* ---- 2 布局栅格 ---- */
    var cols = window.getComputedStyle(layout).gridTemplateColumns || '';
    var tracks = cols.split(/\s+/).filter(function (t) { return parseFloat(t) > 0; });
    rec(2, tracks.length >= 2, 'gridTemplateColumns="' + cols + '"');

    /* ---- 3/4/5 折叠轨道 ---- */
    var w0 = rect(proto).width;
    out.info.protoWidthInitial = w0;
    click($('#toggle-rail'));
    await sleep(40);
    var wRail = rect(proto).width;
    rec(3, wRail > 500, 'protoWidth=' + wRail.toFixed(1) + 'px (rail collapsed)');

    click($('#toggle-doc'));
    await sleep(40);
    var wBoth = rect(proto).width;
    rec(4, wBoth > 0, 'protoWidth=' + wBoth.toFixed(1) + 'px (rail+doc collapsed)');

    click($('#toggle-rail'));
    click($('#toggle-doc'));
    await sleep(40);
    var wBack = rect(proto).width;
    var bodyCls = document.body.className || '';
    rec(5, Math.abs(wBack - w0) <= 2 && !/rail-collapsed|doc-collapsed/.test(bodyCls),
      'restored=' + wBack.toFixed(1) + 'px initial=' + w0.toFixed(1) + 'px bodyClass="' + bodyCls + '"');

    /* ---- 6 splitter 父子 ---- */
    var splitter = $('#doc-splitter');
    rec(6, !!splitter && splitter.parentElement === layout,
      splitter ? 'parent=<' + splitter.parentElement.tagName.toLowerCase() + ' class="' + splitter.parentElement.className + '">' : '#doc-splitter missing');

    /* ---- 7 spec/json 页签 ---- */
    var specOk = false, jsonOk = false, jsonHasVersions = false;
    click($('[data-docview="spec"]'));
    await sleep(40);
    var specDoc = $('#spec-doc');
    specOk = !!specDoc && visible(specDoc) && txt(specDoc).replace(/\s+/g, '').length > 50;
    click($('[data-docview="json"]'));
    await sleep(40);
    var specView = $('#spec-view');
    if (specView && visible(specView)) {
      try {
        var parsedView = JSON.parse(txt(specView));
        jsonOk = true;
        jsonHasVersions = Array.isArray(parsedView.versions) && parsedView.versions.length > 0;
      } catch (e) { jsonOk = false; }
    }
    rec(7, specOk && jsonOk && jsonHasVersions,
      'readableSpecVisible=' + specOk + ' jsonParsed=' + jsonOk + ' hasVersions=' + jsonHasVersions);

    /* ---- 8 文档页签恢复 ---- */
    click($('[data-docview="doc"]'));
    await sleep(40);
    var docBody = $('#doc-body');
    rec(8, visible(docBody), '#doc-body visible=' + visible(docBody));

    /* ---- 9 导出 spec ---- */
    var cap = { blob: null, download: '', threw: '' };
    var origCreate = URL.createObjectURL, origRevoke = URL.revokeObjectURL;
    var origAnchorClick = HTMLAnchorElement.prototype.click;
    URL.createObjectURL = function (b) { cap.blob = b; return origCreate.call(URL, b); };
    URL.revokeObjectURL = function () { /* 保留 blob 供检查 */ };
    HTMLAnchorElement.prototype.click = function () {
      if (this.hasAttribute && this.hasAttribute('download')) { cap.download = this.getAttribute('download'); return; }
      return origAnchorClick.apply(this, arguments);
    };
    try { click($('#export-spec')); } catch (e) { cap.threw = String((e && e.message) || e); }
    URL.createObjectURL = origCreate;
    URL.revokeObjectURL = origRevoke;
    HTMLAnchorElement.prototype.click = origAnchorClick;
    var exportOk = false, exportDetail = 'no blob intercepted; threw=' + (cap.threw || 'none');
    if (cap.blob) {
      var exText = '';
      try { exText = await cap.blob.text(); } catch (e) { exText = ''; }
      var embeddedTxt = txt($('#prd-spec'));
      var embeddedBytes = new TextEncoder().encode(embeddedTxt).length;
      var exParsed = null, embParsed = null, semEq = false;
      try { exParsed = JSON.parse(exText); } catch (e) { exParsed = null; }
      try { embParsed = JSON.parse(embeddedTxt); } catch (e) { embParsed = null; }
      if (exParsed && embParsed) semEq = deepEqual(exParsed, embParsed);
      exportOk = !cap.threw && cap.blob.size > 10240 && semEq;
      exportDetail = 'blob=' + cap.blob.size + 'B embeddedText=' + embeddedBytes +
        'B download=' + (cap.download || '-') + ' semanticEqual=' + semEq + ' threw=' + (cap.threw || 'none');
      out.info.exportBytes = cap.blob.size;
      out.info.embeddedBytes = embeddedBytes;
    }
    rec(9, exportOk, exportDetail);

    /* ---- 10 版本按钮文本 ---- */
    var vsTxt = txt($('#version-switch')).trim();
    var vMatches = vsTxt.match(/v\d+\.\d+/g) || [];
    rec(10, vMatches.length === 1, 'text="' + vsTxt + '" vMatches=' + JSON.stringify(vMatches));

    /* ---- 11 rail 快照门控 ---- */
    function openVersionPanel() { click($('#version-switch')); }
    openVersionPanel();
    await sleep(40);
    var opts = $$('[data-version-opt]').map(function (b) { return b.getAttribute('data-version-opt'); });
    out.info.versionOptions = opts;
    var v10 = $('[data-version-opt="v1.0"]');
    var gateOk = false, gateDetail = 'v1.0 option missing; opts=' + JSON.stringify(opts);
    if (v10) {
      click(v10);
      await sleep(60);
      var detailNav = $('#page-nav [data-page-nav="detail"]');
      var s04 = $('#scenario-nav [data-scenario="S-04"]');
      var railInner = '';
      try { railInner = $('#rail').innerText || ''; } catch (e) { railInner = ''; }
      var detailHidden = !!detailNav && detailNav.hidden === true;
      var s04Hidden = !!s04 && s04.hidden === true;
      var railHasV11 = railInner.indexOf('v1.1') >= 0;
      gateOk = detailHidden && s04Hidden && !railHasV11;
      gateDetail = 'detailHidden=' + (detailNav ? detailNav.hidden : 'missing') +
        ' S-04Hidden=' + (s04 ? s04.hidden : 'missing') +
        ' railMentionsV11=' + railHasV11 +
        ' railText="' + railInner.replace(/\s+/g, ' ').slice(0, 70) + '"';
      /* 恢复 v1.1，供后续断言与 PENDING 检查 */
      openVersionPanel();
      await sleep(40);
      var v11 = $('[data-version-opt="v1.1"]');
      if (v11) { click(v11); await sleep(60); }
    }
    rec(11, gateOk, gateDetail);

    /* ---- 12 引擎版本戳 ---- */
    var eng = document.body.getAttribute('data-engine-version') || '';
    rec(12, eng === '0.3.8', 'data-engine-version="' + eng + '"');

    /* ---- 13 viewport ---- */
    var vp = $('meta[name="viewport"]');
    rec(13, !!vp, vp ? 'content="' + (vp.getAttribute('content') || '') + '"' : 'missing');

    /* ---- 14 场景可点击 + 引导非空 ---- */
    var scenBtns = $$('[data-scenario]');
    var bad = [];
    for (var i = 0; i < scenBtns.length; i++) {
      if (scenBtns[i].hidden || !visible(scenBtns[i])) bad.push(scenBtns[i].getAttribute('data-scenario'));
    }
    var guideTxt = '';
    if (scenBtns.length) {
      scenBtns[0].click();
      await sleep(60);
      guideTxt = txt($('#scenario-guide')).replace(/\s+/g, ' ').trim();
    }
    rec(14, scenBtns.length > 0 && bad.length === 0 && guideTxt.length > 0,
      'scenarios=' + scenBtns.length + ' hiddenOrZero=' + JSON.stringify(bad) + ' guideLen=' + guideTxt.length);

    /* ---- PENDING-D A：详情按行渲染（B1） ---- */
    var pendA = { ok: false, detail: '' };
    try {
      /* B1 复现在「审批人视角」列表（4 行）；先把身份切回 approver */
      var roleApprover = $('[data-role="approver"]');
      if (roleApprover) { click(roleApprover); await sleep(50); }
      var listNav = $('#page-nav [data-page-nav="approval-list"]');
      if (listNav) { click(listNav); await sleep(50); }
      var rows0 = $$('#prototype .request-row').filter(visible);
      var sigs = [];
      for (var r = 0; r < rows0.length; r++) {
        var rowNow = rows0[r];
        if (!rowNow || !document.documentElement.contains(rowNow)) {
          rowNow = $$('#prototype .request-row').filter(visible)[r];
        }
        if (!rowNow) break;
        rowNow.click();
        await sleep(50);
        var applicant = txt($('#detail-applicant')) || txt($('#detail-card dd'));
        var reasonBox = $('#detail-reason-box');
        var reasonVisible = false;
        if (reasonBox) {
          var rcs = window.getComputedStyle(reasonBox);
          reasonVisible = !reasonBox.hidden && rcs.display !== 'none' && rcs.visibility !== 'hidden';
        }
        var reason = reasonVisible ? txt($('#detail-reason')) : '';
        sigs.push(applicant.replace(/\s+/g, ' ').trim() + ' | ' + reason.replace(/\s+/g, ' ').trim());
        var back = $('#back-to-list');
        if (back) { click(back); await sleep(50); }
      }
      var uniq = {}, emptyApplicant = 0;
      for (var s = 0; s < sigs.length; s++) {
        uniq[sigs[s]] = 1;
        if (!sigs[s].split('|')[0].trim()) emptyApplicant++;
      }
      var uniqCount = Object.keys(uniq).length;
      pendA.ok = rows0.length >= 4 && sigs.length >= 4 && uniqCount === sigs.length && emptyApplicant === 0;
      pendA.detail = 'rows=' + rows0.length + ' captured=' + sigs.length +
        ' unique=' + uniqCount + ' emptyApplicant=' + emptyApplicant +
        ' signatures=' + JSON.stringify(sigs);
    } catch (e) {
      pendA.detail = 'threw: ' + String((e && e.message) || e);
    }
    out.pendingA = pendA;

    /* ---- PENDING-D B：S-05 空态 CTA 后表单可见（B2） ---- */
    var pendB = { ok: false, detail: '' };
    try {
      var s05 = $('#scenario-nav [data-scenario="S-05"]');
      if (s05) { click(s05); await sleep(80); }
      var cta = $('#empty-cta');
      if (cta) { click(cta); await sleep(80); }
      var formR = rect($('#leave-form'));
      pendB.ok = formR.width > 0;
      pendB.detail = 'formWidth=' + formR.width.toFixed(1) + 'px page="' +
        (proto.getAttribute('data-active-page') || '') + '" state="' +
        (proto.getAttribute('data-active-state') || '') + '"';
    } catch (e) {
      pendB.detail = 'threw: ' + String((e && e.message) || e);
    }
    out.pendingB = pendB;

    /* ---- 1 console error（最后结算；favicon 之类噪声不算） ---- */
    var errs = (window.__smokeErrors || []).slice().filter(function (m) {
      return !/favicon/i.test(m);
    });
    out.consoleErrors = errs;
    rec(1, errs.length === 0, errs.length ? JSON.stringify(errs.slice(0, 3)) : 'no console errors');

    out.results.sort(function (a, b) { return a.id - b.id; });
  }

  function finish() {
    var div = document.createElement('div');
    div.id = 'smoke-result';
    try {
      div.textContent = b64(JSON.stringify(out));
    } catch (e) {
      div.textContent = 'ENCODE_ERROR:' + String((e && e.message) || e);
    }
    document.body.appendChild(div);
  }

  window.addEventListener('load', function () {
    window.setTimeout(function () {
      run().then(finish).catch(function (e) {
        out.fatal = String((e && e.stack) || e);
        finish();
      });
    }, 0);
  });
})();
"""


def find_chrome():
    """按固定顺序探测浏览器；返回可执行路径或 None。"""
    candidates = [
        "chrome",
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    ]
    for c in candidates:
        if os.path.sep in c:
            if os.path.isfile(c) and os.access(c, os.X_OK):
                return c
        else:
            p = shutil.which(c)
            if p:
                return p
    return None


def inject(html):
    """在 <body> 后插入收集器、</body> 前插入 runner。"""
    m = re.search(r"<body\b[^>]*>", html, re.I)
    if not m:
        raise ValueError("no <body> tag")
    collector = "\n<script>\n" + JS_COLLECTOR + "\n</script>\n"
    runner = "\n<script>\n" + JS_RUNNER + "\n</script>\n"
    html = html[: m.end()] + collector + html[m.end():]
    idx = html.lower().rfind("</body>")
    if idx < 0:
        raise ValueError("no </body> tag")
    return html[:idx] + runner + html[idx:]


def chrome_flags(profile_dir):
    return [
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--disable-extensions",
        "--disable-background-networking",
        "--no-first-run",
        "--no-default-browser-check",
        "--mute-audio",
        "--window-size=" + VIEWPORT,
        "--virtual-time-budget=5000",
        "--run-all-compositor-stages-before-draw",
        "--user-data-dir=" + profile_dir,
    ]


def run_chrome(chrome, url, workdir):
    last = ""
    for headless in ("--headless=new", "--headless"):
        profile_dir = os.path.join(workdir, "profile-" + headless.strip("-").replace("=", "-"))
        flags = [f for f in chrome_flags(profile_dir) if not f.startswith("--headless")]
        cmd = [chrome, headless] + flags + ["--dump-dom", url]
        try:
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=90,
            )
        except subprocess.TimeoutExpired:
            last = "chrome timeout after 90s"
            continue
        dom = proc.stdout.decode("utf-8", "replace")
        last = proc.stderr.decode("utf-8", "replace")[-800:]
        if "id=\"smoke-result\"" in dom:
            return dom, ""
    return "", last


def main():
    ap = argparse.ArgumentParser(description="illustrated-prd 运行时 UI 探针（headless Chrome）")
    ap.add_argument("html", nargs="?", default=DEFAULT_HTML, help="产物 HTML 路径（默认金样）")
    ap.add_argument("--keep", action="store_true", help="保留临时目录（调试用）")
    args = ap.parse_args()

    html_path = os.path.abspath(os.path.expanduser(args.html))
    if not os.path.isfile(html_path):
        print("SMOKE FAIL: HTML not found: " + html_path)
        return 2

    chrome = find_chrome()
    print("illustrated-prd UI smoke — headless runtime probe")
    print("HTML   : " + html_path)
    if not chrome:
        print("Chrome : not found (tried chrome / google-chrome / chromium / " +
              "/Applications/Google Chrome.app/...)")
        print("SMOKE SKIP: no Chrome/Chromium on this machine (exit 0)")
        return 0
    print("Chrome : " + chrome)
    print("Viewport: " + VIEWPORT.replace(",", "x"))
    print("")

    t0 = time.time()
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    workdir = tempfile.mkdtemp(prefix="illo-smoke-")
    try:
        probe_path = os.path.join(workdir, "probe.html")
        with open(probe_path, "w", encoding="utf-8") as f:
            f.write(inject(html))
        url = "file://" + probe_path
        dom, stderr_tail = run_chrome(chrome, url, workdir)
        elapsed = time.time() - t0

        m = re.search(r'<div id="smoke-result">([A-Za-z0-9+/=]+)</div>', dom or "")
        if not m:
            print("SMOKE FAIL: no #smoke-result in dumped DOM (probe script did not finish)")
            if stderr_tail:
                print("chrome stderr tail:\n" + stderr_tail)
            return 1

        payload = json.loads(base64.b64decode(m.group(1)).decode("utf-8"))
        results = {int(r["id"]): r for r in payload.get("results", [])}
        console_errors = payload.get("consoleErrors") or []
        fatal = payload.get("fatal") or ""

        pending = []
        for i in range(1, 15):
            r = results.get(i)
            if not r:
                print("FAIL  %02d %s — 未产出结果（探针中断）" % (i, ASSERTIONS.get(i, "?")))
                pending.append(None)
                continue
            status = "PASS " if r.get("ok") else "FAIL "
            print("%s %02d %s" % (status, i, ASSERTIONS.get(i, "?")))
            print("        " + (r.get("detail") or ""))
        if fatal:
            print("FAIL  fatal: " + fatal)

        pa = payload.get("pendingA") or {}
        pb = payload.get("pendingB") or {}
        for key, data in (("A", pa), ("B", pb)):
            if data.get("ok"):
                print("PASS  P-%s %s（已修复，原 PENDING-D）" % (key, PENDING_TITLES[key]))
            else:
                print("PENDING-D P-%s %s — 允许失败（车道 D 修复中）" % (key, PENDING_TITLES[key]))
            print("        " + (data.get("detail") or ""))

        pending_fail = sum(1 for d in (pa, pb) if not d.get("ok"))
        failed = [i for i in range(1, 15) if not results.get(i) or not results[i].get("ok")]
        passed = 14 - len(failed)

        info = payload.get("info") or {}
        print("")
        print("info: protoWidth(initial)=%s exportBytes=%s embeddedTextBytes=%s versionOptions=%s" % (
            fmt_num(info.get("protoWidthInitial")),
            fmt_num(info.get("exportBytes")),
            fmt_num(info.get("embeddedBytes")),
            json.dumps(info.get("versionOptions"), ensure_ascii=False),
        ))
        if console_errors:
            print("consoleErrors: " + json.dumps(console_errors[:5], ensure_ascii=False))
        print("elapsed: %.2fs" % elapsed)

        if failed:
            print("SMOKE FAIL %d/14 (+%d PENDING-D)" % (passed, pending_fail))
            print("failed assertions: " + ", ".join("%02d" % i for i in failed))
            return 1
        print("SMOKE OK 14/14 (+%d PENDING-D)" % pending_fail)
        return 0
    finally:
        if args.keep:
            print("workdir kept: " + workdir)
        else:
            shutil.rmtree(workdir, ignore_errors=True)


def fmt_num(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return "%.1f" % v
    return str(v)


if __name__ == "__main__":
    sys.exit(main())
