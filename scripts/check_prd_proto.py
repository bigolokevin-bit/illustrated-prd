#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_prd_proto.py — illustrated-prd 产物检查器（纯 python3 标准库，契约 v0.3）。

契约唯一依据：references/output-contract.md §7（E1–E13、E15 错误、W1–W3 告警），
结构/ID/属性口径见 §1–5.8，占位符残留口径见 §1.1。
v0.3.8 扩展（补审查漏网，契约 §7 E11–E15 现行文本）：
- E11 布局骨架：#doc-splitter 必须是 .layout 直接子元素；.doc-tabs/#doc-outline/
  #doc-body/#spec-view 必须在 #doc-pane 内；
- E12 文档结构：doc-section id 唯一、与 #doc-outline 1:1、agent-guide 存在、
  章节数不少于大纲项数一半；
- E13 版本引用：requirements[].versions 可解析；versions≥2 时 DOM 不得没有任何
  data-version/data-version-remove 标注（成员值解析仍由 E10 统一负责，不重复报）；
- E14 降级为 W3（引擎痕迹 prd:reset/applyRailVersionState/PRD_ENGINE_VERSION）——
  版本戳可能后落地，先告警不阻塞；版本戳稳定后可把 PRD_ENGINE_VERSION 一项升 E；
- E15 tokens 一致：产物 :root 与 assets/tokens.css 的 :root 变量名/值一致；
  tokens.css 默认相对脚本解析（ROOT/assets/tokens.css），缺失时告警跳过。

v0.3.1 扩展（相对 v0.3，契约 §4/§7 E10 现行文本）：
- E10 增 pages[].versions / scenarios[].versions：存在时必须为数组，每项匹配 ^v\\d+\\.\\d+$
  且解析到 versions[].id（非数组、格式非法、解析失败 → E10 FAIL 并给出条目字段路径）；
  字段缺省＝全部版本适用，不报；
- E10 DOM 侧增 data-version-banner 值解析（§5.5 引擎版本横幅），不可解析 → E10 FAIL；
- 末行 versions 计数、--json 结构、退出码 0/1/2 均不变。

v0.3 变化（相对 v0.2）：
- E1 顶层必填加 versions（10 项）；chrome 必备清单尾加 #version-switch、#version-panel；
- 新增 E10 版本完整性：versions[] 时间线（id 正则/唯一/升序、base 链、meta.version＝末条）、
  changes[] 字段与 req_refs、DOM 中 data-version / data-version-remove 全部可解析；
- 末行摘要加 versions 计数（OK/FAIL 均带）。

v0.2 变化（相对 v0.1）：
- E1 必备字段加 scenarios/pages；chrome 节点换新清单；
- E2 去掉 state-buttons 集合校验（状态切换器改引擎自渲染，DOM 静态不存在）；
- E3 加 .proto-page 的 data-page 孤儿校验；
- 新增 E7 场景与页面完整性、E8 步骤可达、E9 场景↔AC 覆盖、W2 改造范围告警；
- 末行 OK 格式带 scenarios/pages 计数。

用法：
    python3 check_prd_proto.py <output.html> [--spec spec.json] [--json]

退出码：
    0 = 无 E 级违规
    1 = 有 E 级违规
    2 = 用法 / 文件 / 硬解析错误

实现要点（契约 §7 实现提示）：
- 用 html.parser.HTMLParser 维护标签栈构建轻量 DOM：void 元素不入栈；
  script/style 走 CDATA 模式，文本按原始字符收集（不转义实体）。
- 区域归属按祖先判定：#proto-pane 内 = proto、#doc-pane 内 = doc、
  data-chrome="true" 祖先内 = chrome；data-decorative 豁免按「自身或最近祖先」。
- 选择器仅支持简单形式：#id、.class、tag、[attr]、[attr=value] 的组合
  （复合且语义），复杂选择器记 FAIL 并说明不支持。
- 内联 JS 文本 = 所有无 src 且 type 非 application/json 的 <script> 内容拼接（E8）。
"""

import argparse
import json
import os
import re
import sys
from collections import deque
from html.parser import HTMLParser

# ---------------------------------------------------------------- 常量（契约 §1–§4、§7）

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
# 契约 §2：proto 区交互元素定义
INTERACTIVE_TAGS = {"button", "a", "input", "select", "textarea"}
# 契约 §7 E6：外链属性集合（xmlns 不在其中，天然豁免；href="#..." 合法）
URL_ATTRS = ("href", "src", "data", "action", "poster", "xlink:href")
# 契约 §7 E1（v0.3 清单）：必备 chrome 节点（id 类；另有 [data-illustrative-badge] 与 .state-switcher 两项在 E1 内检查）
CHROME_NODE_IDS = ("rail", "scenario-nav", "page-nav", "proto-pane", "doc-pane",
                   "prototype", "doc-body", "scenario-guide", "page-note",
                   "annotate-toggle", "version-switch", "version-panel",
                   "toggle-rail", "toggle-doc", "doc-splitter", "spec-view", "export-spec", "spec-doc")

# 契约 §4 顶层必填（v0.3：10 项，含 versions）
REQUIRED_TOP = ("meta", "data_policy", "tokens", "requirements",
                "interactions", "acceptance_criteria", "open_questions",
                "scenarios", "pages", "versions")

RE_R = re.compile(r"^R-\d{3}$")
RE_AC = re.compile(r"^AC-\d{3}$")
RE_IX = re.compile(r"^IX-\d{3}$")
RE_Q = re.compile(r"^Q-\d{3}$")
RE_S = re.compile(r"^S-\d{2}$")                       # 契约 §4 场景 id
RE_SLUG = re.compile(r"^[a-z][a-z0-9-]{0,31}$")       # 契约 §4 页面/角色/helper key
RE_STEP_K = re.compile(r"^[a-z0-9][a-z0-9:-]{0,63}$")  # 契约 §4 步骤键
RE_VERSION = re.compile(r"^v(\d+)\.(\d+)$")           # 契约 §4 版本 id

PRIORITY_ENUM = ("P0", "P1", "P2")
STATUS_ENUM = ("confirmed", "draft", "open")
PAGE_CHANGE_ENUM = ("new", "mod", "old")               # 契约 §4 页面改造标记
CHANGE_TYPE_ENUM = ("new", "mod", "removed")           # 契约 §4 versions[].changes[].type

MAX_MSG_PER_RULE = 12  # 文本模式下每条规则最多展示的明细条数

# E15 默认 tokens.css：相对脚本解析（ROOT/assets/tokens.css），产物可能被复制到他处使用
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
DEFAULT_TOKENS_CSS = os.path.join(ROOT_DIR, "assets", "tokens.css")

# ---------------------------------------------------------------- 轻量 DOM


class Element(object):
    __slots__ = ("tag", "attrs", "children", "parent", "texts", "line")

    def __init__(self, tag, attrs, parent, line=0):
        self.tag = tag
        self.attrs = attrs
        self.children = []
        self.parent = parent
        self.texts = []
        self.line = line

    def get(self, name):
        return self.attrs.get(name)

    def classes(self):
        v = self.attrs.get("class")
        return v.split() if v else []

    def is_root(self):
        return self.tag == "#root"


def walk(el):
    """广度优先遍历（含 el 自身）。"""
    dq = deque((el,))
    while dq:
        n = dq.popleft()
        yield n
        dq.extend(n.children)


class DomBuilder(HTMLParser):
    """HTMLParser → Element 树。script/style 内容经 CDATA 模式原样收集到 texts。"""

    def __init__(self):
        # convert_charrefs=True：普通文本实体转义；script/style（rawtext）不受影响，
        # 保证内嵌 JSON 原文完整。
        super().__init__(convert_charrefs=True)
        self.root = Element("#root", {}, None)
        self.stack = [self.root]

    def _make(self, tag, attrs):
        d = {}
        for k, v in attrs:
            key = k.lower()
            if key not in d:  # 重复属性取首个，贴近浏览器行为
                d[key] = "" if v is None else v
        el = Element(tag.lower(), d, self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(el)
        return el

    def handle_starttag(self, tag, attrs):
        el = self._make(tag, attrs)
        # void 元素不入栈；script/style 由 HTMLParser 自动进入 CDATA 模式，
        # 其文本会落到栈顶（即该元素自身）。
        if el.tag not in VOID_ELEMENTS:
            self.stack.append(el)

    def handle_startendtag(self, tag, attrs):
        self._make(tag, attrs)  # 自闭合：只挂载，不入栈

    def handle_endtag(self, tag):
        # 容错隐式闭合：向下找同名开标签，找到则截断栈；找不到则忽略。
        t = tag.lower()
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == t:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].texts.append(data)


class Dom(object):
    """解析结果 + 常用索引。"""

    def __init__(self, raw, root):
        self.raw = raw
        self.root = root
        self.els = [e for e in walk(root) if not e.is_root()]
        self.ids = {}
        for e in self.els:
            i = e.get("id")
            if i and i not in self.ids:
                self.ids[i] = e
        proto = self.ids.get("proto-pane")
        doc = self.ids.get("doc-pane")
        self.proto_els = [e for e in self.els if proto and has_ancestor(e, proto)]
        self.doc_els = [e for e in self.els if doc and has_ancestor(e, doc)]
        # #prototype 后代（E7 页面块 / E8 步骤目标检索域，契约 §7）
        prototype = self.ids.get("prototype")
        self.prototype_els = [e for e in self.els if prototype and has_ancestor(e, prototype)]
        # 内联 JS 文本 = 所有无 src 且 type 非 application/json 的 script 内容拼接（E8，契约 §7 实现提示）
        js_parts = []
        for e in self.els:
            if e.tag != "script" or e.get("src") is not None:
                continue
            if (e.get("type") or "").strip().lower() == "application/json":
                continue
            js_parts.append("".join(e.texts))
        self.inline_js = "\n".join(js_parts)
        # 内联 <style> 原文（E6 用）
        self.style_texts = ["".join(e.texts) for e in self.els if e.tag == "style"]

    def by_attr(self, attr, pool=None):
        pool = self.els if pool is None else pool
        return [e for e in pool if e.get(attr) is not None]

    def first(self, predicate):
        for e in self.els:
            if predicate(e):
                return e
        return None


def has_ancestor(el, node):
    n = el.parent
    while n is not None:
        if n is node:
            return True
        n = n.parent
    return False


def in_chrome(el):
    """chrome 判定：严格祖先中有 data-chrome="true"。"""
    n = el.parent
    while n is not None:
        if not n.is_root() and n.get("data-chrome") == "true":
            return True
        n = n.parent
    return False


def is_decorative(el):
    """data-decorative="true" 自身或祖先豁免（契约 §2，按最近祖先即可）。"""
    n = el
    while n is not None:
        if not n.is_root() and n.get("data-decorative") == "true":
            return True
        n = n.parent
    return False


def is_interactive(el):
    return (el.tag in INTERACTIVE_TAGS
            or "onclick" in el.attrs
            or el.get("role") == "button")


def text_of(el):
    """聚合后代可见文本（跳过 script/style）。"""
    parts = []
    for n in walk(el):
        if n.tag in ("script", "style"):
            continue
        parts.extend(n.texts)
    return "".join(parts)


def describe(el):
    bits = [el.tag]
    if el.get("id"):
        bits.append("#" + el.get("id"))
    cls = el.classes()
    if cls:
        bits.append("." + ".".join(cls[:2]))
    for a in ("data-spec-id", "data-doc-id", "data-interaction"):
        if el.get(a):
            bits.append("[%s=%s]" % (a, el.get(a)))
    return "<" + "".join(bits) + ">"


def line_of(raw, needle, start=0):
    """返回 needle 在 raw 中首次出现的 1-based 行号；找不到返回 0。"""
    pos = raw.find(needle, start)
    return raw.count("\n", 0, pos) + 1 if pos >= 0 else 0

# ---------------------------------------------------------------- 简单选择器


SEL_TOKEN_RE = re.compile(
    r"\#(?P<id>[\w-]+)"
    r"|\.(?P<cls>[\w-]+)"
    r"|\[(?P<attr>[\w-]+)(?:\s*=\s*(?:\"(?P<dv>[^\"]*)\"|'(?P<sv>[^']*)'|(?P<uv>[^\]\s]+)))?\]"
    r"|(?P<tag>[a-zA-Z][\w-]*)"
)
SEL_COMPLEX_CHARS = set(" >+~,()")


def parse_selector(sel):
    """把简单选择器拆成 token 列表；复杂选择器（后代/子代/伪类/分组等）返回 None。

    支持 #id、.class、tag、[attr]、[attr=value] 的原样组合（且语义），
    例如 "#leave-form.card[data-spec-id=R-001]"。
    """
    if any(c in sel for c in SEL_COMPLEX_CHARS) or ":" in sel:
        return None
    tokens, pos = [], 0
    while pos < len(sel):
        m = SEL_TOKEN_RE.match(sel, pos)
        if not m or m.end() == pos:
            return None
        if m.group("id") is not None:
            tokens.append(("id", m.group("id")))
        elif m.group("cls") is not None:
            tokens.append(("cls", m.group("cls")))
        elif m.group("attr") is not None:
            val = m.group("dv")
            if val is None:
                val = m.group("sv")
            if val is None:
                val = m.group("uv")  # 可能为 None：仅判存在
            tokens.append(("attr", m.group("attr"), val))
        else:
            tokens.append(("tag", m.group("tag")))
        pos = m.end()
    return tokens or None


def elem_matches(el, tokens):
    classes = el.classes()
    for t in tokens:
        kind = t[0]
        if kind == "id":
            # 契约 §7 E2：#x 匹配 id=x 或 data-spec-id=x
            if el.get("id") != t[1] and el.get("data-spec-id") != t[1]:
                return False
        elif kind == "cls":
            if t[1] not in classes:
                return False
        elif kind == "tag":
            if el.tag != t[1]:
                return False
        elif kind == "attr":
            if t[1] not in el.attrs:
                return False
            if t[2] is not None and el.attrs[t[1]] != t[2]:
                return False
    return True

# ---------------------------------------------------------------- 深度相等 diff（E1 --spec）


def deep_diff(a, b, path, out):
    if len(out) >= 10:
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append("%s: 内嵌缺失（旁车=%s）" % (path + "." + k, _short(b[k])))
            elif k not in b:
                out.append("%s: 旁车缺失（内嵌=%s）" % (path + "." + k, _short(a[k])))
            else:
                deep_diff(a[k], b[k], path + "." + k, out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append("%s: 数组长度不一致（内嵌=%d 旁车=%d）" % (path, len(a), len(b)))
        else:
            for i in range(len(a)):
                deep_diff(a[i], b[i], "%s[%d]" % (path, i), out)
    elif a != b:
        out.append("%s: 内嵌=%s 旁车=%s" % (path, _short(a), _short(b)))


def _short(v):
    s = json.dumps(v, ensure_ascii=False)
    return s if len(s) <= 80 else s[:77] + "..."

# ---------------------------------------------------------------- spec 结构校验（E1，契约 §4）


def _str_field(container, key, where, errs, allow_empty=False):
    v = container.get(key)
    if not isinstance(v, str):
        errs.append("%s.%s 必须是字符串" % (where, key))
        return None
    if not v.strip() and not allow_empty:
        errs.append("%s.%s 不能为空" % (where, key))
    return v


def validate_spec(spec):
    """返回 (errors, ctx)。errors 为字符串列表；ctx 为尽量可用的索引信息。"""
    errs = []
    ctx = {"req_ids": set(), "ac_ids": set(), "ix_ids": set(), "q_ids": set(),
           "requirements": [], "interactions": [],
           "acceptance_criteria": [], "scenarios": [], "pages": [], "roles": [],
           "versions": [], "version_ids": set(), "state_set": {"default"}}
    if not isinstance(spec, dict):
        return ["spec 顶层必须是 JSON 对象"], ctx

    for k in REQUIRED_TOP:
        if k not in spec:
            errs.append("缺顶层必填字段: %s" % k)

    # ---- meta
    meta = spec.get("meta")
    if isinstance(meta, dict):
        for k in ("title", "version", "source", "scope"):
            _str_field(meta, k, "meta", errs)
        lang = meta.get("language")
        if not isinstance(lang, str) or len(lang.strip()) < 2:
            errs.append("meta.language 必须是至少 2 字符的字符串")
    elif "meta" in spec:
        errs.append("meta 必须是对象")

    # ---- data_policy
    if spec.get("data_policy") != "illustrative":
        errs.append('data_policy 必须是 "illustrative"（实际: %s）'
                    % json.dumps(spec.get("data_policy"), ensure_ascii=False))

    # ---- tokens
    tokens = spec.get("tokens")
    if isinstance(tokens, dict):
        for k in ("colors", "spacing"):
            m = tokens.get(k)
            if isinstance(m, dict):
                for kk, vv in m.items():
                    if not isinstance(vv, str):
                        errs.append("tokens.%s.%s 值必须是字符串" % (k, kk))
            elif m is not None:
                errs.append("tokens.%s 必须是对象" % k)
        for k in ("radius", "font"):
            if k not in tokens:
                errs.append("tokens.%s 缺失" % k)
    elif "tokens" in spec:
        errs.append("tokens 必须是对象")

    # ---- requirements
    reqs = spec.get("requirements")
    req_list = []
    if isinstance(reqs, list):
        if not reqs:
            errs.append("requirements 不能为空数组")
        for i, r in enumerate(reqs):
            where = "requirements[%d]" % i
            if not isinstance(r, dict):
                errs.append(where + " 必须是对象")
                continue
            rid = r.get("id")
            if not isinstance(rid, str) or not RE_R.match(rid):
                errs.append("%s.id 必须匹配 ^R-\\d{3}$（实际: %s）" % (where, json.dumps(rid)))
                continue
            where = "requirements[%d](%s)" % (i, rid)
            if rid in ctx["req_ids"]:
                errs.append("%s.id 重复" % where)
            ctx["req_ids"].add(rid)
            for k in ("title", "description"):
                _str_field(r, k, where, errs)
            rules = r.get("rules")
            if not isinstance(rules, list) or any(not isinstance(x, str) for x in rules):
                errs.append(where + ".rules 必须是字符串数组")
            anchors = r.get("ui_anchors")
            if not isinstance(anchors, list) or not anchors or any(not isinstance(x, str) for x in anchors):
                errs.append(where + ".ui_anchors 必须是至少 1 个字符串的数组（契约 §4）")
            states = r.get("states")
            if not isinstance(states, list) or any(not isinstance(x, str) for x in states):
                errs.append(where + ".states 必须是字符串数组")
            acc = r.get("acceptance")
            if not isinstance(acc, list):
                errs.append(where + ".acceptance 必须是数组")
            else:
                for x in acc:
                    if not isinstance(x, str) or not RE_AC.match(x):
                        errs.append("%s.acceptance 含非法 AC 引用: %s" % (where, json.dumps(x)))
            prio = r.get("priority")
            if prio not in PRIORITY_ENUM:
                errs.append("%s.priority 必须是 P0/P1/P2（实际: %s）" % (where, json.dumps(prio)))
            status = r.get("status")
            if status not in STATUS_ENUM:
                errs.append("%s.status 必须是 confirmed/draft/open（实际: %s）" % (where, json.dumps(status)))
            req_list.append(r)
    elif "requirements" in spec:
        errs.append("requirements 必须是数组")
    ctx["requirements"] = req_list

    # ---- acceptance_criteria（双向引用完整性）
    acs = spec.get("acceptance_criteria")
    ac_map = {}
    ac_list = []
    if isinstance(acs, list):
        for i, ac in enumerate(acs):
            where = "acceptance_criteria[%d]" % i
            if not isinstance(ac, dict):
                errs.append(where + " 必须是对象")
                continue
            aid = ac.get("id")
            if not isinstance(aid, str) or not RE_AC.match(aid):
                errs.append("%s.id 必须匹配 ^AC-\\d{3}$（实际: %s）" % (where, json.dumps(aid)))
                continue
            where = "acceptance_criteria[%d](%s)" % (i, aid)
            if aid in ac_map:
                errs.append(where + ".id 重复")
            ac_map[aid] = ac
            ctx["ac_ids"].add(aid)
            _str_field(ac, "text", where, errs)
            rid = ac.get("requirement_id")
            if not isinstance(rid, str) or not RE_R.match(rid):
                errs.append("%s.requirement_id 必须匹配 ^R-\\d{3}$" % where)
            elif rid not in ctx["req_ids"]:
                errs.append("%s.requirement_id=%s 无法解析到 requirements" % (where, rid))
            if "manual_only" in ac and not isinstance(ac["manual_only"], bool):
                errs.append(where + ".manual_only 必须是布尔（契约 §4：E9 覆盖豁免的唯一途径）")
            ac_list.append(ac)
    elif "acceptance_criteria" in spec:
        errs.append("acceptance_criteria 必须是数组")
    ctx["acceptance_criteria"] = ac_list

    for r in req_list:
        for aid in (r.get("acceptance") or []):
            if not isinstance(aid, str):
                continue
            ac = ac_map.get(aid)
            if ac is None:
                errs.append("%s.acceptance 引用了不存在的 %s（修复：补 AC 条目或删引用）" % (r["id"], aid))
            elif ac.get("requirement_id") != r["id"]:
                errs.append("%s.acceptance 引用 %s，但 %s.requirement_id=%s（双向不一致）"
                            % (r["id"], aid, aid, ac.get("requirement_id")))
    for aid, ac in ac_map.items():
        rid = ac.get("requirement_id")
        r = next((x for x in req_list if x.get("id") == rid), None)
        if r is not None and aid not in (r.get("acceptance") or []):
            errs.append("%s 声称属于 %s，但 %s.acceptance 未引用它（修复：加引用或改正归属）" % (aid, rid, rid))

    # ---- interactions
    ixs = spec.get("interactions")
    ix_list = []
    if isinstance(ixs, list):
        for i, ix in enumerate(ixs):
            where = "interactions[%d]" % i
            if not isinstance(ix, dict):
                errs.append(where + " 必须是对象")
                continue
            iid = ix.get("id")
            if not isinstance(iid, str) or not RE_IX.match(iid):
                errs.append("%s.id 必须匹配 ^IX-\\d{3}$（实际: %s）" % (where, json.dumps(iid)))
                continue
            where = "interactions[%d](%s)" % (i, iid)
            if iid in ctx["ix_ids"]:
                errs.append(where + ".id 重复")
            ctx["ix_ids"].add(iid)
            _str_field(ix, "trigger", where, errs)
            _str_field(ix, "behavior", where, errs)
            rid = ix.get("requirement_id")
            if not isinstance(rid, str) or not RE_R.match(rid):
                errs.append("%s.requirement_id 必须匹配 ^R-\\d{3}$" % where)
            elif rid not in ctx["req_ids"]:
                errs.append("%s.requirement_id=%s 无法解析到 requirements" % (where, rid))
            ix_list.append(ix)
    elif "interactions" in spec:
        errs.append("interactions 必须是数组")
    ctx["interactions"] = ix_list

    # ---- open_questions
    qs = spec.get("open_questions")
    if isinstance(qs, list):
        for i, q in enumerate(qs):
            where = "open_questions[%d]" % i
            if not isinstance(q, dict):
                errs.append(where + " 必须是对象")
                continue
            qid = q.get("id")
            if not isinstance(qid, str) or not RE_Q.match(qid):
                errs.append("%s.id 必须匹配 ^Q-\\d{3}$（实际: %s）" % (where, json.dumps(qid)))
                continue
            where = "open_questions[%d](%s)" % (i, qid)
            if qid in ctx["q_ids"]:
                errs.append(where + ".id 重复")
            ctx["q_ids"].add(qid)
            _str_field(q, "question", where, errs)
            if not isinstance(q.get("blocking"), bool):
                errs.append(where + ".blocking 必须是布尔")
    elif "open_questions" in spec:
        errs.append("open_questions 必须是数组")

    # ---- scenarios / pages / versions / roles 顶层类型（E1 只查存在与类型；字段级校验见 E7/E10）
    for key in ("scenarios", "pages", "versions"):
        v = spec.get(key)
        if v is not None and not isinstance(v, list):
            errs.append("%s 必须是数组（契约 §4 顶层必填）" % key)
    if "roles" in spec and not isinstance(spec.get("roles"), list):
        errs.append("roles 必须是数组（可选顶层，存在则 ≥1 条，契约 §4）")

    return errs, ctx

# ---------------------------------------------------------------- E7 JSON 字段级校验（契约 §4/§7）


def validate_scenario_page_fields(spec, ctx):
    """pages/roles/scenarios 字段齐全、id 正则、唯一性、引用解析。

    就地填充 ctx["pages"] / ctx["roles"] / ctx["scenarios"] / ctx["state_set"]，
    返回错误消息列表（由 E7 汇报；ctx 供 E3/E8/E9/W2 复用）。
    spec 非对象时返回空列表（E1 已报错）。
    """
    errs = []
    if not isinstance(spec, dict):
        return errs

    # ---- pages（≥1 条）
    page_ids = []
    page_list = []
    pages = spec.get("pages")
    if isinstance(pages, list):
        if not pages:
            errs.append("pages 不能为空数组（契约 §4：≥1 条）")
        for i, pg in enumerate(pages):
            where = "pages[%d]" % i
            if not isinstance(pg, dict):
                errs.append(where + " 必须是对象")
                continue
            pid = pg.get("id")
            if not isinstance(pid, str) or not RE_SLUG.match(pid):
                errs.append("%s.id 必须匹配 ^[a-z][a-z0-9-]{0,31}$（实际: %s）"
                            % (where, json.dumps(pid, ensure_ascii=False)))
                continue
            where = "pages[%d](%s)" % (i, pid)
            if pid in page_ids:
                errs.append(where + ".id 重复")
            page_ids.append(pid)
            _str_field(pg, "title", where, errs)
            _str_field(pg, "entry", where, errs, allow_empty=True)
            _str_field(pg, "description", where, errs)
            change = pg.get("change")
            if change not in PAGE_CHANGE_ENUM:
                errs.append("%s.change 必须是 new/mod/old（实际: %s）"
                            % (where, json.dumps(change, ensure_ascii=False)))
            refs = pg.get("req_refs")
            if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
                errs.append(where + ".req_refs 必须是字符串数组")
                refs = []
            for x in refs:
                if x not in ctx["req_ids"]:
                    errs.append("%s.req_refs 引用了不存在的 %s（修复：补 R 条目或删引用）" % (where, x))
            if change and change != "old" and not refs:
                errs.append("%s 非 old 页面 req_refs 至少 1 条（契约 §4）" % where)
            if change == "old" and refs:
                errs.append("%s old 页面 req_refs 必须为空（契约 §4：范围外不挂需求）" % where)
            page_list.append(pg)
    elif "pages" in spec:
        errs.append("pages 必须是数组")
    else:
        errs.append("缺顶层必填字段: pages")
    page_map = {p["id"]: p for p in page_list if isinstance(p.get("id"), str)}
    ctx["pages"] = page_list

    # ---- roles（可选；存在则 ≥1 条）
    roles_list = []
    role_ids = set()
    roles = spec.get("roles")
    if "roles" in spec:
        if isinstance(roles, list):
            if not roles:
                errs.append("roles 存在则必须 ≥1 条（契约 §4）")
            for i, r in enumerate(roles):
                where = "roles[%d]" % i
                if not isinstance(r, dict):
                    errs.append(where + " 必须是对象")
                    continue
                rid = r.get("id")
                if not isinstance(rid, str) or not RE_SLUG.match(rid):
                    errs.append("%s.id 必须匹配 ^[a-z][a-z0-9-]{0,31}$（实际: %s）"
                                % (where, json.dumps(rid, ensure_ascii=False)))
                    continue
                where = "roles[%d](%s)" % (i, rid)
                if rid in role_ids:
                    errs.append(where + ".id 重复")
                role_ids.add(rid)
                _str_field(r, "label", where, errs)
                roles_list.append(r)
    ctx["roles"] = roles_list

    # ---- 全局状态集合 = requirements[].states 并集 ∪ {default}（契约 §4）
    state_set = set(ctx.get("state_set") or set())
    state_set.add("default")
    for r in ctx["requirements"]:
        for s in (r.get("states") or []):
            if isinstance(s, str):
                state_set.add(s)
    ctx["state_set"] = state_set

    # ---- scenarios（≥1 条）
    scen_list = []
    sc_ids = set()
    scenarios = spec.get("scenarios")
    if isinstance(scenarios, list):
        if not scenarios:
            errs.append("scenarios 不能为空数组（契约 §4：≥1 条）")
        for i, sc in enumerate(scenarios):
            where = "scenarios[%d]" % i
            if not isinstance(sc, dict):
                errs.append(where + " 必须是对象")
                continue
            sid = sc.get("id")
            if not isinstance(sid, str) or not RE_S.match(sid):
                errs.append("%s.id 必须匹配 ^S-\\d{2}$（实际: %s）"
                            % (where, json.dumps(sid, ensure_ascii=False)))
                continue
            where = "scenarios[%d](%s)" % (i, sid)
            if sid in sc_ids:
                errs.append(where + ".id 重复")
            sc_ids.add(sid)
            for k in ("title", "short", "goal"):
                _str_field(sc, k, where, errs)
            if not isinstance(sc.get("star"), bool):
                errs.append(where + ".star 必须是布尔（rail 显示 ★）")
            start = sc.get("start")
            if not isinstance(start, str) or not RE_SLUG.match(start):
                errs.append("%s.start 必须是页面 slug（实际: %s）"
                            % (where, json.dumps(start, ensure_ascii=False)))
            elif start not in page_map:
                errs.append("%s.start=%s 无法解析到 pages（修复：指向已声明页面）" % (where, start))
            elif page_map[start].get("change") == "old":
                errs.append("%s.start=%s 指向 old 页面（契约 §4：起始页必须非 old）" % (where, start))
            if "role" in sc:
                rl = sc.get("role")
                if not roles_list:
                    errs.append("%s 带 role=%s 但 spec 未声明 roles（契约 §4：无 roles 不得出现）"
                                % (where, json.dumps(rl, ensure_ascii=False)))
                elif not isinstance(rl, str) or rl not in role_ids:
                    errs.append("%s.role=%s 无法解析到 roles" % (where, json.dumps(rl, ensure_ascii=False)))
            pre = sc.get("preconditions")
            if pre is not None:
                if not isinstance(pre, dict):
                    errs.append(where + ".preconditions 必须是对象")
                elif "state" in pre:
                    st = pre.get("state")
                    if not isinstance(st, str) or st not in state_set:
                        errs.append("%s.preconditions.state=%s 不在全局状态集合 %s（契约 §4）"
                                    % (where, json.dumps(st, ensure_ascii=False), sorted(state_set)))
            steps = sc.get("steps")
            if not isinstance(steps, list) or not steps:
                errs.append(where + ".steps 必须是至少 1 条的数组（契约 §4）")
                steps = []
            seen_k = set()
            for j, st in enumerate(steps):
                sw = "%s.steps[%d]" % (where, j)
                if not isinstance(st, dict):
                    errs.append(sw + " 必须是对象")
                    continue
                key = st.get("k")
                if not isinstance(key, str) or not RE_STEP_K.match(key):
                    errs.append("%s.k 必须匹配 ^[a-z0-9][a-z0-9:-]{0,63}$（实际: %s）"
                                % (sw, json.dumps(key, ensure_ascii=False)))
                else:
                    if key in seen_k:
                        errs.append("%s.k=%s 场景内重复（契约 §4：k 场景内唯一）" % (sw, key))
                    seen_k.add(key)
                    if key.startswith("go:"):
                        gpid = key[3:]
                        if gpid not in page_map:
                            errs.append("%s 导航步 go:%s 的目标页面不存在（修复：指向已声明页面）" % (sw, gpid))
                        elif page_map[gpid].get("change") == "old":
                            errs.append("%s 导航步 go:%s 指向 old 页面（契约 §4：go 目标必须非 old）" % (sw, gpid))
                _str_field(st, "t", sw, errs)
                _str_field(st, "sel", sw, errs)
                btn = st.get("btn")
                if btn is not None:
                    if not isinstance(btn, dict):
                        errs.append(sw + ".btn 必须是对象 {key, label}")
                    else:
                        bk = btn.get("key")
                        if not isinstance(bk, str) or not RE_SLUG.match(bk):
                            errs.append("%s.btn.key 必须匹配 ^[a-z][a-z0-9-]{0,31}$（实际: %s）"
                                        % (sw, json.dumps(bk, ensure_ascii=False)))
                        _str_field(btn, "label", sw + ".btn", errs)
            refs = sc.get("ac_refs")
            if not isinstance(refs, list) or not refs:
                errs.append(where + ".ac_refs 必须是至少 1 个 AC 引用的数组（契约 §4）")
                refs = []
            for x in refs:
                if not isinstance(x, str) or not RE_AC.match(x):
                    errs.append("%s.ac_refs 含非法 AC 引用: %s" % (where, json.dumps(x, ensure_ascii=False)))
                elif x not in ctx["ac_ids"]:
                    errs.append("%s.ac_refs 引用了不存在的 %s（修复：补 AC 条目或删引用）" % (where, x))
            scen_list.append(sc)
    elif "scenarios" in spec:
        errs.append("scenarios 必须是数组")
    else:
        errs.append("缺顶层必填字段: scenarios")
    ctx["scenarios"] = scen_list

    return errs

# ---------------------------------------------------------------- E10 JSON 字段级校验（契约 §4 versions[]、§7 E10）


def validate_versions(spec, ctx):
    """versions[] 完整性：时间线、base 链、changes、meta.version 一致性。

    就地填充 ctx["versions"] / ctx["version_ids"]（供 rule_e10 的 DOM 侧解析与计数复用），
    返回错误消息列表（由 E10 汇报）。DOM 侧 data-version 标注在 rule_e10 内处理。
    """
    errs = []
    ctx["versions"] = []
    ctx["version_ids"] = set()
    if not isinstance(spec, dict):
        return errs

    versions = spec.get("versions")
    if not isinstance(versions, list):
        errs.append("versions 必须是数组（契约 §4：≥1 条，按时间线升序；写不出双版本时仍保留单版）")
        return errs
    if not versions:
        errs.append("versions 不能为空数组（契约 §4：≥1 条；写不出真实双版本时仍保留单版）")

    version_list = []
    seen = set()
    order = []  # [(index, id, (major, minor))]，按数组顺序
    for i, v in enumerate(versions):
        where = "versions[%d]" % i
        if not isinstance(v, dict):
            errs.append(where + " 必须是对象 {id,label,date,base,summary,changes}")
            continue
        vid = v.get("id")
        key = None
        if not isinstance(vid, str) or not RE_VERSION.match(vid):
            errs.append("%s.id 必须匹配 ^v\\d+\\.\\d+$（实际: %s）"
                        % (where, json.dumps(vid, ensure_ascii=False)))
        else:
            m = RE_VERSION.match(vid)
            key = (int(m.group(1)), int(m.group(2)))
            where = "versions[%d](%s)" % (i, vid)
            if vid in seen:
                errs.append(where + ".id 重复（契约 §4：version id 唯一）")
            seen.add(vid)

        for k in ("label", "date", "summary"):
            _str_field(v, k, where, errs)

        # base：首版 null，其余解析到前序版本 id（契约 §4）
        prior_ids = [x for x in (u.get("id") for u in versions[:i] if isinstance(u, dict))
                     if isinstance(x, str)]
        if "base" not in v:
            errs.append(where + ".base 缺失（契约 §4：首版为 null，其余为前序版本 id）")
        else:
            base = v.get("base")
            if i == 0:
                if base is not None:
                    errs.append("%s.base 首版必须为 null（实际: %s）"
                                % (where, json.dumps(base, ensure_ascii=False)))
            elif base is None:
                errs.append(where + ".base 不能为 null（第一版之后必须指向前序版本 id）")
            elif not isinstance(base, str) or base not in prior_ids:
                errs.append("%s.base=%s 无法解析到前序版本 id（已声明前序: %s；修复：指向更早版本）"
                            % (where, json.dumps(base, ensure_ascii=False), prior_ids or "无"))

        # changes[]（≥1）：feature 非空、type 枚举、points 非空字符串数组、req_refs 可解析
        changes = v.get("changes")
        if not isinstance(changes, list) or not changes:
            errs.append(where + ".changes 必须是至少 1 条的对象数组（契约 §4：逐功能主要变化点）")
            changes = []
        for j, ch in enumerate(changes):
            cw = "%s.changes[%d]" % (where, j)
            if not isinstance(ch, dict):
                errs.append(cw + " 必须是对象 {feature,type,points,req_refs?}")
                continue
            feature = ch.get("feature")
            if not isinstance(feature, str) or not feature.strip():
                errs.append(cw + ".feature 必须是非空字符串（功能名）")
            ctype = ch.get("type")
            if ctype not in CHANGE_TYPE_ENUM:
                errs.append("%s.type 必须是 new/mod/removed（实际: %s）"
                            % (cw, json.dumps(ctype, ensure_ascii=False)))
            points = ch.get("points")
            if (not isinstance(points, list) or not points
                    or any(not isinstance(x, str) for x in points)):
                errs.append(cw + ".points 必须是非空字符串数组（主要变化点）")
            if "req_refs" in ch:
                refs = ch.get("req_refs")
                if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
                    errs.append(cw + ".req_refs 必须是字符串数组")
                else:
                    for x in refs:
                        if x not in ctx["req_ids"]:
                            errs.append("%s.req_refs 引用了不存在的 %s（修复：补 R 条目或删引用）"
                                        % (cw, x))

        version_list.append(v)
        if key is not None:
            order.append((i, vid, key))

    # 升序（严格递增；重复 id 已单列，避免同一缺陷重复报）
    for prev, cur in zip(order, order[1:]):
        if prev[1] == cur[1]:
            continue
        if cur[2] <= prev[2]:
            errs.append("versions 必须按时间线升序（契约 §4/§7 E10）：versions[%d](%s) 不高于前一条 versions[%d](%s)"
                        % (cur[0], cur[1], prev[0], prev[1]))

    # meta.version 必须等于 versions 末条 id（契约 §4/§7 E10）
    meta = spec.get("meta")
    if version_list and isinstance(meta, dict):
        last = version_list[-1].get("id")
        mv = meta.get("version")
        if isinstance(last, str) and isinstance(mv, str) and mv != last:
            errs.append("meta.version=%s 必须等于 versions 末条 id=%s（契约 §4：末条＝当前版本）"
                        % (mv, last))

    ctx["versions"] = version_list
    ctx["version_ids"] = seen
    return errs


def validate_item_versions(spec, ctx):
    """pages[].versions / scenarios[].versions 引用校验（契约 §4、§7 E10 扩展）。

    存在时必须为数组，每项匹配 ^v\\d+\\.\\d+$ 且解析到 versions[].id；
    字段缺省＝全部版本适用，不报。错误并入 E10 汇报（含条目 id 与非法值）。
    ctx["version_ids"] 由 validate_versions 填充，本函数须在其后调用。
    """
    errs = []
    if not isinstance(spec, dict):
        return errs
    version_ids = ctx.get("version_ids") or set()
    declared = sorted(version_ids) if version_ids else "无"
    for key, label in (("pages", "页面"), ("scenarios", "场景")):
        items = spec.get(key)
        if not isinstance(items, list):
            continue  # 顶层类型错误由 E1 报
        for i, item in enumerate(items):
            if not isinstance(item, dict) or "versions" not in item:
                continue  # 缺省＝全部版本适用（契约 §4：不报）
            iid = item.get("id")
            where = "%s[%d]" % (key, i)
            if isinstance(iid, str) and iid:
                where += "(%s)" % iid
            fw = where + ".versions"
            vers = item.get("versions")
            if not isinstance(vers, list):
                errs.append("%s 必须是数组（契约 §7 E10：该%s的适用版本 id 集合，缺省＝全部版本适用；实际: %s）"
                            % (fw, label, _short(vers)))
                continue
            for j, v in enumerate(vers):
                if not isinstance(v, str) or not RE_VERSION.match(v):
                    errs.append("%s[%d]=%s 必须匹配 ^v\\d+\\.\\d+$（契约 §4/§7 E10）"
                                % (fw, j, json.dumps(v, ensure_ascii=False)))
                    continue
                if v not in version_ids:
                    errs.append("%s[%d]=%s 无法解析到 versions[].id（已声明: %s；修复：指向时间线内的版本 id）"
                                % (fw, j, json.dumps(v, ensure_ascii=False), declared))
    return errs

# ---------------------------------------------------------------- 规则结果容器


class RuleResult(object):
    def __init__(self, rid, title):
        self.id = rid
        self.title = title
        self.status = "PASS"
        self.messages = []

    def fail(self, msg):
        if self.status == "PASS":
            self.status = "FAIL"
        self.messages.append(msg)

    def warn(self, msg):
        if self.status == "PASS":
            self.status = "WARN"
        self.messages.append(msg)

    def ok(self, msg):
        if self.status == "PASS":
            self.messages.append(msg)

# ---------------------------------------------------------------- E1–E10、W1–W2（契约 §7）


def rule_e1(dom, spec, spec_errs, sidecar, sidecar_path):
    """E1 结构与事实源（契约 §7）。spec=None 表示内嵌 JSON 缺失或不可解析。"""
    res = RuleResult("E1", "结构与事实源")
    msgs = []

    # 1) 必备 chrome 节点
    missing = [i for i in CHROME_NODE_IDS if i not in dom.ids]
    for i in missing:
        msgs.append("缺少必备节点 #%s（修复：按 template.html §1 骨架补齐，勿删壳）" % i)
    if not dom.by_attr("data-illustrative-badge"):
        msgs.append("缺少 [data-illustrative-badge] 示意数据徽标")
    if dom.first(lambda e: "state-switcher" in e.classes()) is None:
        msgs.append("缺少 .state-switcher 状态切换器")

    # 2) 内嵌 JSON 存在与可解析
    if spec is None:
        msgs.extend(spec_errs or ["无法取得内嵌 spec JSON"])
    else:
        msgs.extend(spec_errs)

    # 3) 占位符残留（契约 §1.1：全文不得出现 SLOT: 与 {{，含 JSON 字符串值内）
    hits = []
    for ln, line in enumerate(dom.raw.splitlines(), 1):
        if "SLOT:" in line or "{{" in line:
            snippet = line.strip()
            hits.append("第%d行残留: %s" % (ln, snippet[:100]))
        if len(hits) >= 5:
            break
    if hits:
        msgs.append("存在未替换的占位符残留（修复：SLOT/模板变量必须全部填实，契约 §1.1）：")
        msgs.extend("  - " + h for h in hits)

    # 4) 旁车深度相等
    if sidecar is not None:
        if spec is None:
            msgs.append("已给 --spec 但内嵌 JSON 无效，无法比对")
        else:
            diffs = []
            deep_diff(spec, sidecar, "$", diffs)
            if diffs:
                msgs.append("内嵌 JSON 与旁车 %s 不一致（契约 §8.3 要求逐字段一致）：" % sidecar_path)
                msgs.extend("  - " + d for d in diffs)

    if msgs:
        for m in msgs:
            res.fail(m)
    else:
        res.ok("内嵌 spec 可解析、字段与引用完整、chrome 节点齐全、无占位符残留"
               + ("、旁车一致" if sidecar is not None else ""))
    return res


def rule_e2(dom, spec, sctx):
    """E2 需求覆盖（契约 §7）。"""
    res = RuleResult("E2", "需求覆盖")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验需求覆盖（先修 E1）")
        return res
    reqs = sctx["requirements"]
    if not reqs:
        res.fail("requirements 为空或非法，无法校验覆盖")
        return res

    anchor_map = {}
    for e in dom.proto_els:
        v = e.get("data-spec-id")
        if v:
            anchor_map.setdefault(v, []).append(e)
    doc_card_ids = set(e.get("data-doc-id") for e in dom.doc_els if e.get("data-doc-id"))

    for r in reqs:
        rid = r.get("id")
        if not isinstance(rid, str):
            continue
        if rid not in doc_card_ids:
            res.fail("%s 缺 doc 卡片：#doc-pane 内无 [data-doc-id=%s]（修复：按 §3 加 req-card）" % (rid, rid))
        if rid not in anchor_map:
            res.fail("%s 缺 proto 锚点：#proto-pane 内无 [data-spec-id=%s]（修复：§2 承载元素打标）" % (rid, rid))
        anchors = r.get("ui_anchors")
        if not isinstance(anchors, list) or not anchors:
            res.fail("%s.ui_anchors 为空，无法验证选择器命中" % rid)
            continue
        hit = False
        notes = []
        for sel in anchors:
            if not isinstance(sel, str):
                continue
            tokens = parse_selector(sel)
            if tokens is None:
                notes.append("%s（复杂选择器，检查器仅支持 #id/.class/tag/[attr]/[attr=v]）" % sel)
                continue
            if any(elem_matches(e, tokens) for e in dom.proto_els):
                hit = True
        if not hit:
            res.fail("%s.ui_anchors 无选择器命中 proto 区元素: %s%s（修复：锚点选择器须指向 #proto-pane 内真实元素）"
                     % (rid, [s for s in anchors], ("；" + "、".join(notes)) if notes else ""))

    # 附带校验（v0.2）：状态切换器改引擎自渲染，DOM 静态按钮集合不再校验（状态集合口径移至 E7）；
    # 大纲链接无孤儿
    outline = dom.ids.get("doc-outline")
    if outline is not None:
        orphans = []
        for e in dom.els:
            if not has_ancestor(e, outline) or e.tag != "a":
                continue
            href = e.get("href") or ""
            if href.startswith("#") and len(href) > 1 and href[1:] not in dom.ids:
                orphans.append(href)
        if orphans:
            res.fail("大纲存在孤儿链接（指向不存在的章节 id）：%s（修复：补章节或删链接，§3）" % orphans)

    if not res.messages:
        res.ok("每条 R 均有 doc 卡片与 proto 锚点，ui_anchors 命中，大纲无孤儿（requirements=%d）" % len(reqs))
    return res


def rule_e3(dom, spec, sctx):
    """E3 无孤儿锚点（契约 §7）。"""
    res = RuleResult("E3", "无孤儿锚点")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验锚点（先修 E1）")
        return res
    req_ids, ix_ids = sctx["req_ids"], sctx["ix_ids"]
    page_ids = set(p.get("id") for p in sctx["pages"] if isinstance(p.get("id"), str))
    bad = []
    for e in dom.els:
        v = e.get("data-spec-id")
        if v and v.startswith("R-") and v not in req_ids:
            bad.append("%s 的 data-spec-id=%s 不在 requirements" % (describe(e), v))
        v = e.get("data-doc-id")
        if v and v.startswith("R-") and v not in req_ids:
            bad.append("%s 的 data-doc-id=%s 不在 requirements" % (describe(e), v))
        v = e.get("data-interaction")
        if v is not None and v not in ix_ids:
            bad.append("%s 的 data-interaction=%s 不在 interactions" % (describe(e), v))
        # v0.2：.proto-page 的 data-page 必须解析到 pages（契约 §7 E3）
        if "proto-page" in e.classes():
            v = e.get("data-page")
            if v and v not in page_ids:
                bad.append("%s 的 data-page=%s 不在 pages" % (describe(e), v))
    if bad:
        for m in bad:
            res.fail(m + "（修复：删除该打标或在 spec 中补登记）")
    else:
        res.ok("所有 R- 前缀 data-spec-id/data-doc-id、data-interaction 与 .proto-page data-page 均可解析")
    return res


def rule_e4(dom, spec, sctx):
    """E4 交互有出处（契约 §2/§7）。"""
    res = RuleResult("E4", "交互有出处")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验交互出处（先修 E1）")
        return res
    ix_ids = sctx["ix_ids"]
    bad = []
    n_checked = 0
    for e in dom.proto_els:
        if e.get("data-chrome") == "true" or in_chrome(e):
            continue  # chrome 容器豁免（如状态切换器）
        if not is_interactive(e):
            continue
        n_checked += 1
        if is_decorative(e):
            continue  # 自身或祖先 data-decorative="true" 豁免
        v = e.get("data-interaction")
        if not v:
            bad.append("proto 区交互元素 %s 缺 data-interaction"
                       "（修复：绑定 IX-xxx，或纯装饰标 data-decorative=\"true\"）" % describe(e))
        elif v not in ix_ids:
            bad.append("proto 区交互元素 %s 的 data-interaction=%s 不可解析（见 E3）" % (describe(e), v))
    if bad:
        for m in bad:
            res.fail(m)
    else:
        res.ok("proto 区 %d 个交互元素均有 IX 出处或 decorative 标记（chrome 豁免）" % n_checked)
    return res


def rule_e5(dom, spec):
    """E5 示意数据纪律（契约 §7）。"""
    res = RuleResult("E5", "示意数据纪律")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验 data_policy（先修 E1）")
        return res
    policy = spec.get("data_policy")
    if policy != "illustrative":
        res.fail("data_policy=%s 非 illustrative（契约 §4 固定值，见 E1）" % json.dumps(policy))
        return res
    badges = dom.by_attr("data-illustrative-badge")
    for b in badges:
        t = text_of(b)
        if "示意" in t or "illustrative" in t.lower():
            res.ok("[data-illustrative-badge] 文本可见示意数据声明（%d 个徽标）" % len(badges))
            return res
    if not badges:
        res.fail("data_policy=illustrative 但无任何 [data-illustrative-badge] 徽标（修复：按 §1 骨架加徽标）")
    else:
        res.fail("[data-illustrative-badge] 徽标文本不含「示意」或 illustrative：%s（修复：写「示意数据」/\"Illustrative data\"）"
                 % [text_of(b).strip()[:40] for b in badges])
    return res


def rule_e6(dom):
    """E6 离线单文件（契约 §7）。"""
    res = RuleResult("E6", "离线单文件")
    bad = []
    for e in dom.els:
        for a in URL_ATTRS:
            v = e.get(a)
            # 契约 §7 E6：仅 http(s):// 前缀算外链；data:/# 锚点/mailto 合法，xmlns 不在属性集合内
            if v and v.lower().startswith(("http://", "https://")):
                bad.append("%s 的 %s=\"%s\" 是外部资源（修复：内联化或删外链；xmlns 豁免、# 锚点合法）"
                           % (describe(e), a, v[:90]))
    url_http_re = re.compile(r"url\(\s*[\"']?\s*https?://", re.I)
    for i, s in enumerate(dom.style_texts):
        if url_http_re.search(s):
            bad.append("内联 <style> #%d 含 url(http…) 外部资源（修复：改内联 SVG/data URI 或删除）" % (i + 1))
    if bad:
        for m in bad:
            res.fail(m)
    else:
        res.ok("无外部 http(s) 资源引用，产物离线单文件")
    return res


def rule_w1(dom, spec, sctx):
    """W1 告警：tldr 非空；每条 R acceptance 非空（不阻塞退出码）。"""
    res = RuleResult("W1", "告警")
    if spec is not None:
        tldrs = [e for e in dom.doc_els if e.get("data-doc-id") == "tldr"]
        if not tldrs:
            res.warn("文档区缺 [data-doc-id=tldr] 0-速读章节（契约 §3 必备）")
        elif not text_of(tldrs[0]).strip():
            res.warn("tldr 章节存在但无正文文本")
        for r in sctx["requirements"]:
            acc = r.get("acceptance")
            if not isinstance(acc, list) or not acc:
                res.warn("%s 无验收标准（acceptance 为空，建议补 AC 或写明原因）" % r.get("id"))
    else:
        res.warn("内嵌 spec 不可用，无法校验 tldr/acceptance 告警项")
    if not res.messages:
        res.messages.append("告警项全部通过")
        res.status = "PASS"
    return res

def rule_e7(dom, spec, sctx, scen_errs):
    """E7 场景与页面完整性（JSON+DOM，契约 §7）。"""
    res = RuleResult("E7", "场景与页面完整性")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验场景与页面（先修 E1）")
        return res
    for m in scen_errs:
        res.fail(m)

    prototype = dom.ids.get("prototype")
    if prototype is None:
        res.fail("缺 #prototype，无法校验页面块（先修 E1）")
        return res

    # 页面块清点：#prototype 内 .proto-page 的 data-page（契约 §2）
    blocks = {}
    for e in dom.prototype_els:
        if "proto-page" not in e.classes():
            continue
        pid = e.get("data-page")
        if not pid:
            res.fail("#prototype 内存在无 data-page 的 .proto-page 块（修复：§2 页面块必须标 data-page）")
        else:
            blocks[pid] = blocks.get(pid, 0) + 1
    for p in sctx["pages"]:
        pid, change = p.get("id"), p.get("change")
        if not isinstance(pid, str):
            continue
        if change in ("new", "mod") and pid not in blocks:
            res.fail("页面 %s（change=%s）缺 proto 页面块：#prototype 内无 .proto-page[data-page=%s]（修复：§2 建块）"
                     % (pid, change, pid))
        if change == "old" and pid in blocks:
            res.fail("old 页面 %s 不应建 .proto-page 块（修复：§2 范围外不建块，rail 点击弹 toast）" % pid)

    # 状态/角色变体标记（契约 §4/§7 E7）
    states = sctx.get("state_set") or {"default"}
    role_ids = set(r.get("id") for r in sctx["roles"] if isinstance(r.get("id"), str))
    for e in dom.els:
        v = e.get("data-state-variant")
        if v is not None and v not in states:
            res.fail("%s 的 data-state-variant=%s 不在全局状态集合 %s（修复：状态 id 须有 requirements.states 声明）"
                     % (describe(e), v, sorted(states)))
        v = e.get("data-role-variant")
        if v is not None:
            if not sctx["roles"]:
                res.fail("%s 出现 data-role-variant=%s 但 spec 未声明 roles（契约 §4：无 roles 不得出现）"
                         % (describe(e), v))
            elif v not in role_ids:
                res.fail("%s 的 data-role-variant=%s 不在 roles id 集合 %s（修复：对齐 roles）"
                         % (describe(e), v, sorted(role_ids)))

    if not res.messages:
        res.ok("scenarios=%d pages=%d roles=%d，字段/引用/页面块/变体标记全部闭合"
               % (len(sctx["scenarios"]), len(sctx["pages"]), len(sctx["roles"])))
    return res


def step_hook_pattern(key):
    """prdStepDone 字面调用扫描口径（契约 §7 E8）：prdStepDone("k") 或 prdStepDone('k')。"""
    return re.compile(r"prdStepDone\(\s*[\"']" + re.escape(key) + r"[\"']\s*\)")


def rule_e8(dom, spec, sctx):
    """E8 步骤可达（契约 §7）：sel 命中 #prototype、动作步有字面挂钩、btn.key 在 JS 出现。"""
    res = RuleResult("E8", "步骤可达")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验步骤可达（先修 E1）")
        return res
    if dom.ids.get("prototype") is None:
        res.fail("缺 #prototype，无法校验步骤目标（先修 E1）")
        return res
    scenarios = sctx["scenarios"]
    if not scenarios:
        res.fail("scenarios 缺失或全部非法，无法校验步骤可达（先修 E1/E7）")
        return res

    pool = dom.prototype_els
    n_sel = 0
    n_hooks = 0
    for sc in scenarios:
        sid = sc.get("id")
        for j, st in enumerate(sc.get("steps") or []):
            if not isinstance(st, dict):
                continue
            where = "场景 %s steps[%d]" % (sid, j)
            key = st.get("k") if isinstance(st.get("k"), str) else ""
            sel = st.get("sel")
            if isinstance(sel, str) and sel:
                n_sel += 1
                tokens = parse_selector(sel)
                if tokens is None:
                    res.fail("%s（k=%s）.sel=%s 为复杂选择器，检查器仅支持 #id/.class/tag/[attr]/[attr=v]"
                             "（契约 §4 简单选择器口径）" % (where, key, sel))
                elif not any(elem_matches(e, tokens) for e in pool):
                    res.fail("%s（k=%s）.sel=%s 在 #prototype 内未命中任何元素"
                             "（修复：sel 指向真实原型元素）" % (where, key, sel))
            if key and not key.startswith("go:"):  # go: 步免 hook 扫描（契约 §7 E8）
                n_hooks += 1
                if not step_hook_pattern(key).search(dom.inline_js):
                    res.fail("%s 动作步 k=%s 在内联 JS 中无字面 prdStepDone(\"%s\") 调用"
                             "（契约 §5.7.3，禁止别名包装）" % (where, key, key))
            btn = st.get("btn")
            if isinstance(btn, dict) and isinstance(btn.get("key"), str) and btn.get("key"):
                bk = btn["key"]
                if not re.search(re.escape(bk), dom.inline_js):
                    res.fail("%s 辅助按钮 key=%s 未在内联 JS 文本中字面出现"
                             "（产品 JS 须处理 prd:helper 该 key，契约 §5.7.4/E8）" % (where, bk))
    if not res.messages:
        res.ok("%d 个步骤选择器全部命中 #prototype，%d 个动作步均有字面 prdStepDone 挂钩，辅助按钮 key 已处理"
               % (n_sel, n_hooks))
    return res


def rule_e9(dom, spec, sctx):
    """E9 场景↔AC 覆盖（契约 §7）：每个 AC 被 ≥1 场景 ac_refs 覆盖或标 manual_only。"""
    res = RuleResult("E9", "场景与AC覆盖")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验 AC 覆盖（先修 E1）")
        return res
    covered = set()
    for sc in sctx["scenarios"]:
        for a in (sc.get("ac_refs") or []):
            if isinstance(a, str):
                covered.add(a)
    uncovered = []
    n_manual = 0
    for ac in sctx["acceptance_criteria"]:
        aid = ac.get("id")
        if not isinstance(aid, str):
            continue
        if ac.get("manual_only") is True:
            n_manual += 1
            continue  # 覆盖豁免的唯一途径（契约 §4）
        if aid not in covered:
            uncovered.append(aid)
    if uncovered:
        res.fail("以下 AC 未被任何场景 ac_refs 覆盖且未标 manual_only（修复：补场景覆盖，或确认无法走查后标 "
                 "manual_only=true，契约 §7 E9）：%s" % uncovered)
    else:
        n_ac = len(sctx["acceptance_criteria"])
        res.ok("acceptance_criteria=%d，场景覆盖 %d 条、manual_only 豁免 %d 条"
               % (n_ac, n_ac - n_manual, n_manual))
    return res


def rule_e10(dom, spec, sctx, version_errs):
    """E10 版本完整性（契约 §4 versions[]、§7 E10、§5.8 区间语义）。"""
    res = RuleResult("E10", "版本完整性")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验版本完整性（先修 E1）")
        return res

    # JSON 侧：时间线 / base 链 / meta.version / changes（validate_versions）
    #         + pages[].versions / scenarios[].versions 引用（validate_item_versions）
    for m in version_errs:
        res.fail(m)

    # DOM 侧：data-version / data-version-remove / data-version-banner 值必须解析到 versions id
    # （§5.8 区间语义、§5.5 版本横幅，§7 E10）
    version_ids = sctx.get("version_ids") or set()
    declared = sorted(version_ids) if version_ids else "无"
    for e in dom.els:
        for attr in ("data-version", "data-version-remove", "data-version-banner"):
            v = e.get(attr)
            if v is None:
                continue
            if v in version_ids:
                continue
            res.fail("%s 的 %s=%s 无法解析到 versions id（契约 §5.5/§5.8/§7 E10；已声明: %s）"
                     % (describe(e), attr, v if v else "(空值)", declared))

    if not res.messages:
        n = len(sctx.get("versions") or [])
        res.ok("versions=%d：升序、base 链与 meta.version 一致、changes 完整；DOM 版本标注（data-version/"
               "data-version-remove/data-version-banner）与 pages/scenarios 的 versions 引用全部可解析" % n)
    return res


def rule_e11(dom):
    """E11 布局骨架（契约 §1.3）：splitter 是 .layout 直接子元素，doc 栏四件套在 #doc-pane 内。"""
    res = RuleResult("E11", "布局骨架")
    layout = dom.first(lambda e: "layout" in e.classes())
    splitter = dom.ids.get("doc-splitter")
    if splitter is None:
        res.fail("缺少 #doc-splitter（契约 §1.3：.layout 的第 3 个 6px 轨道，位于 proto 与 doc-pane 之间）")
    elif layout is None:
        res.fail("缺少 .layout 容器，无法确认 #doc-splitter 的父级（契约 §1 骨架）")
    elif splitter.parent is not layout:
        res.fail("第%d行 #doc-splitter 的父元素是 %s，不是 .layout 的直接子元素（契约 §1.3：放进 aside/pane 内不占轨道，会把 #doc-pane 挤进 6px 列）"
                 % (splitter.line, describe(splitter.parent) if splitter.parent is not None else "(无父级)"))

    doc_pane = dom.ids.get("doc-pane")
    doc_tabs = dom.first(lambda e: "doc-tabs" in e.classes())
    targets = [
        (".doc-tabs", doc_tabs),
        ("#doc-outline", dom.ids.get("doc-outline")),
        ("#doc-body", dom.ids.get("doc-body")),
        ("#spec-view", dom.ids.get("spec-view")),
    ]
    for label, el in targets:
        if el is None:
            res.fail("缺少 %s（契约 §1 骨架：必须位于 #doc-pane 内）" % label)
        elif doc_pane is None:
            res.fail("缺少 #doc-pane，无法确认 %s 归属（先修骨架）" % label)
        elif not has_ancestor(el, doc_pane):
            res.fail("第%d行 %s 不在 #doc-pane 内（契约 §1：%s 必须是 #doc-pane 的后代）"
                     % (el.line, describe(el), label))

    if not res.messages:
        res.ok("#doc-splitter 是 .layout 直接子元素；.doc-tabs/#doc-outline/#doc-body/#spec-view 均在 #doc-pane 内")
    return res


def rule_e12(dom, spec):
    """E12 文档结构（契约 §3）：章节 id 唯一、与大纲 1:1、agent-guide 存在、章节数量下限。"""
    res = RuleResult("E12", "文档结构")
    doc_body = dom.ids.get("doc-body")
    outline = dom.ids.get("doc-outline")
    if doc_body is None:
        res.fail("缺少 #doc-body，无法校验文档章节（先修 E1/E11）")
        return res

    sections = [e for e in dom.els
                if e.tag == "section" and "doc-section" in e.classes() and has_ancestor(e, doc_body)]
    seen = set()
    for e in sections:
        sid = e.get("id")
        if not sid:
            res.fail("第%d行 %s 缺 id（契约 §3：每个章节 id=\"doc-<data-doc-id>\"）"
                     % (e.line, describe(e)))
            continue
        if sid in seen:
            res.fail("第%d行 章节 id 重复：%s（契约 §3：章节 id 必须唯一）" % (e.line, sid))
            continue
        seen.add(sid)

    anchors = []
    if outline is not None:
        for e in dom.els:
            if e.tag != "a" or not has_ancestor(e, outline):
                continue
            href = e.get("href") or ""
            if href.startswith("#") and len(href) > 1:
                anchors.append((href[1:], e))
    anchor_set = set(t for t, _ in anchors)

    for e in sections:
        sid = e.get("id")
        if sid and sid not in anchor_set:
            res.fail("第%d行 章节 %s 在 #doc-outline 内无对应锚（契约 §3：每个 doc 章节一条大纲链接）"
                     % (e.line, sid))

    # 1:1 失配：大纲指向不存在的章节。#doc-version-history 由引擎运行期创建，允许静态缺席。
    for target, e in anchors:
        if target not in seen and target != "doc-version-history":
            res.fail("第%d行 大纲锚点 #%s 指向不存在的 doc-section（契约 §3：大纲与章节 1:1；修复：补章节或删链接）"
                     % (e.line, target))

    has_agent = any((e.get("data-doc-id") == "agent-guide") or (e.get("id") == "doc-agent-guide")
                    for e in sections)
    if not has_agent:
        res.fail("缺少 agent-guide 章节（契约 §3/§6：<section class=\"doc-section\" data-doc-id=\"agent-guide\" id=\"doc-agent-guide\"> 恒在最后）")

    n_sections, n_outline = len(sections), len(anchors)
    if n_outline and n_sections * 2 < n_outline:
        res.fail("doc-section 仅 %d 个，少于大纲 %d 项的一半（阈值：2×章节数 ≥ 大纲项数；明显删章节必须拦）"
                 % (n_sections, n_outline))

    if not res.messages:
        res.ok("doc-section=%d、大纲锚=%d，id 唯一且 1:1 对齐，agent-guide 存在" % (n_sections, n_outline))
    return res


def rule_e13(dom, spec, sctx):
    """E13 版本引用（契约 §5.8/§8.10）：requirements[].versions 可解析；多版本产物不得删光版本标注。

    DOM 中 data-version/data-version-remove/data-version-banner 的值解析已由 E10 统一校验，
    此处不再重复报；本规则补两个缺口：requirements[].versions 引用、双版本以上却无任何标注。
    """
    res = RuleResult("E13", "版本引用")
    if spec is None:
        res.fail("内嵌 spec 不可用，无法校验版本引用（先修 E1）")
        return res
    version_ids = sctx.get("version_ids") or set()
    declared = sorted(version_ids) if version_ids else "无"

    n_checked = 0
    for i, r in enumerate(sctx["requirements"]):
        if "versions" not in r:
            continue
        rid = r.get("id")
        where = "requirements[%d](%s).versions" % (i, rid)
        ln = line_of(dom.raw, '"id": "%s"' % rid) if isinstance(rid, str) else 0
        prefix = ("第%d行 " % ln) if ln else ""
        vers = r.get("versions")
        if not isinstance(vers, list):
            res.fail("%s%s 必须是数组（适用版本 id 集合，缺省＝全部版本适用；实际: %s）"
                     % (prefix, where, _short(vers)))
            continue
        for j, v in enumerate(vers):
            n_checked += 1
            if not isinstance(v, str) or not RE_VERSION.match(v):
                res.fail("%s%s[%d]=%s 必须匹配 ^v\\d+\\.\\d+$（契约 §4）"
                         % (prefix, where, j, json.dumps(v, ensure_ascii=False)))
                continue
            if v not in version_ids:
                res.fail("%s%s[%d]=%s 无法解析到 versions[].id（已声明: %s；修复：指向时间线内的版本 id）"
                         % (prefix, where, j, json.dumps(v, ensure_ascii=False), declared))

    if len(version_ids) >= 2:
        markers = [e for e in dom.els
                   if e.get("data-version") is not None or e.get("data-version-remove") is not None]
        if not markers:
            res.fail("versions=%d 但 DOM 中没有任何 data-version/data-version-remove 标注"
                     "（契约 §5.8/§8.10：删光标注会导致旧版视图出现更晚版本内容；修复：给引入/移除片段打标）"
                     % len(version_ids))

    if not res.messages:
        res.ok("requirements 的 versions 引用可解析（%d 项），%d 个版本的 DOM 版本标注齐全"
               % (n_checked, len(version_ids)))
    return res



def rule_w2(dom, spec, sctx):
    """W2 告警：delta 模式改造范围可疑（契约 §7），不阻塞退出码。"""
    res = RuleResult("W2", "改造范围告警")
    if spec is not None:
        meta = spec.get("meta")
        if isinstance(meta, dict) and meta.get("prd_mode") == "delta":
            pages = sctx["pages"]
            if pages and all(p.get("change") == "new" for p in pages):
                res.warn("prd_mode=delta 但所有页面 change 均为 new（改造 PRD 应有 mod/old，契约 §4）")
            for p in pages:
                if p.get("change") in ("mod", "old") and not (p.get("entry") or "").strip():
                    res.warn("页面 %s（change=%s）entry 为空（delta 模式应写明入口路径，契约 §4/W2）"
                             % (p.get("id"), p.get("change")))
    if not res.messages:
        res.messages.append("无改造范围告警（非 delta 模式或范围齐备）")
        res.status = "PASS"
    return res


def rule_w3(dom):
    """W3（原 E14）引擎关键行为痕迹，不阻塞退出码。

    契约 §5.4/§5.9 要求场景可重复走查（prd:reset）、rail 版本态（applyRailVersionState）、
    引擎可溯源（PRD_ENGINE_VERSION）。版本戳可能由另一车道稍后落地，故先做告警；
    版本戳在 template/golden 稳定后可将 PRD_ENGINE_VERSION 一项升为 E。
    """
    res = RuleResult("W3", "引擎关键行为痕迹")
    markers = [
        ("prd:reset", "场景重置监听（契约 §5.4：场景可重复走查的前提）"),
        ("applyRailVersionState", "rail 版本态刷新（契约 §5.2/§5.8）"),
        ("PRD_ENGINE_VERSION", "引擎版本戳（契约 §5.9：产物可溯源）"),
    ]
    missing = [(m, why) for m, why in markers if m not in dom.inline_js]
    if missing:
        for m, why in missing:
            res.warn("契约 JS 块缺少 %s —— %s（修复：从 template.html 原样恢复引擎代码，勿删监听）" % (m, why))
    else:
        res.ok("契约 JS 含 prd:reset、applyRailVersionState、PRD_ENGINE_VERSION 三项关键痕迹")
    return res


def extract_root_decls(css_text):
    """取第一个 :root{...} 块，返回 (decls_ordered_list, raw_body) 或 (None, None)。"""
    m = re.search(r":root\s*\{(.*?)\}", css_text, re.S)
    if not m:
        return None, None
    body = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
    decls = []
    for part in body.split(";"):
        decl = part.strip()
        if not decl or ":" not in decl:
            continue
        name, value = decl.split(":", 1)
        name = name.strip()
        if name.startswith("--"):
            decls.append((name, value.strip()))
    return decls, body


def rule_e15(dom, tokens_path=None):
    """E15 tokens 一致（契约 §1.2/§8.2）：产物 :root 与 assets/tokens.css 变量值一致。"""
    res = RuleResult("E15", "tokens一致")
    path = tokens_path or DEFAULT_TOKENS_CSS
    if not os.path.isfile(path):
        res.warn("未找到 %s，跳过 :root 品牌 tokens 一致性检查（产物可能被复制到他处使用）" % path)
        return res
    try:
        with open(path, "r", encoding="utf-8") as f:
            css_text = f.read()
    except OSError as exc:
        res.warn("无法读取 %s: %s，跳过 tokens 一致性检查" % (path, exc))
        return res

    ref_pairs, _ = extract_root_decls(css_text)
    if not ref_pairs:
        res.warn("%s 中未找到 :root 块，跳过 tokens 一致性检查" % path)
        return res
    prod_pairs, _ = extract_root_decls("\n".join(dom.style_texts))
    if not prod_pairs:
        res.fail("产物内联 <style> 中未找到 :root 默认 tokens 块（契约 §1.2：与 assets/tokens.css 逐字一致）")
        return res

    ref = dict(ref_pairs)
    prod = dict(prod_pairs)
    missing = [k for k, _ in ref_pairs if k not in prod]
    extra = [k for k, _ in prod_pairs if k not in ref]
    changed = [(k, ref[k], prod[k]) for k, _ in ref_pairs if k in prod and ref[k] != prod[k]]
    if missing:
        res.fail("产物 :root 缺 tokens.css 变量：%s（契约 §1.2：变量名集合不得增删改）" % missing)
    if extra:
        res.fail("产物 :root 多出 tokens.css 未声明的变量：%s（契约 §1.2：变量名集合不得增删改）" % extra)
    for name, expected, actual in changed:
        ln = line_of(dom.raw, name + ":")
        res.fail("%s产物 :root 的 %s=%s 与 assets/tokens.css 的 %s 不一致（契约 §1.2/§8.2：品牌化只换值也要同步 tokens.css 口径）"
                 % (("第%d行 " % ln) if ln else "", name, actual, expected))
    if not (missing or extra or changed) and [k for k, _ in ref_pairs] != [k for k, _ in prod_pairs]:
        res.fail("产物 :root 变量顺序与 assets/tokens.css 不一致（契约 §1.2：整块替换时保持同一顺序与变量名集合）")
    if not res.messages:
        res.ok("产物 :root 与 %s 的 %d 个变量名与值逐项一致" % (os.path.basename(path), len(ref_pairs)))
    return res


# ---------------------------------------------------------------- 收集内嵌 spec


def extract_spec(dom):
    """返回 (spec_or_None, error_msgs)。找 <script type="application/json" id="prd-spec"> 原文。"""
    candidates = [e for e in dom.els if e.tag == "script" and e.get("id") == "prd-spec"]
    if not candidates:
        return None, ["缺 <script type=\"application/json\" id=\"prd-spec\">（修复：按 §1 骨架嵌入完整 spec）"]
    right_type = [e for e in candidates if (e.get("type") or "").strip() == "application/json"]
    target = right_type[0] if right_type else candidates[0]
    if not right_type:
        return None, ["script#prd-spec 的 type 必须是 application/json（实际: %s）" % target.get("type")]
    text = "".join(target.texts).strip()
    if not text:
        return None, ["script#prd-spec 内容为空"]
    try:
        return json.loads(text), []
    except ValueError as exc:
        return None, ["script#prd-spec 文本无法 JSON.parse: %s（修复：检查 < 是否转义为 \\u003c、是否残留注释）" % exc]

# ---------------------------------------------------------------- 主流程


def run(html_path, sidecar_path, json_out):
    # 读文件：硬错误 → exit 2
    try:
        with open(html_path, "r", encoding="utf-8") as f:
            raw = f.read()
    except OSError as exc:
        sys.stderr.write("ERROR: 无法读取产物 %s: %s\n" % (html_path, exc))
        return 2
    sidecar = None
    if sidecar_path:
        try:
            with open(sidecar_path, "r", encoding="utf-8") as f:
                sidecar = json.load(f)
        except OSError as exc:
            sys.stderr.write("ERROR: 无法读取旁车 spec %s: %s\n" % (sidecar_path, exc))
            return 2
        except ValueError as exc:
            sys.stderr.write("ERROR: 旁车 spec %s 解析失败: %s\n" % (sidecar_path, exc))
            return 2

    # 解析 HTML：硬解析错误 → exit 2；常规畸形按能解析的部分继续
    builder = DomBuilder()
    try:
        builder.feed(raw)
        builder.close()
    except Exception as exc:  # noqa: BLE001 —— HTMLParser 内部异常视为硬解析错误
        sys.stderr.write("ERROR: HTML 无法解析: %s\n" % exc)
        return 2
    dom = Dom(raw, builder.root)
    if not dom.els:
        sys.stderr.write("ERROR: HTML 解析结果为空文件/无元素: %s\n" % html_path)
        return 2

    spec, spec_errs = extract_spec(dom)
    empty_ctx = {"req_ids": set(), "ac_ids": set(), "ix_ids": set(), "q_ids": set(),
                 "requirements": [], "interactions": [], "acceptance_criteria": [],
                 "scenarios": [], "pages": [], "roles": [],
                 "versions": [], "version_ids": set(), "state_set": {"default"}}
    # spec 不可用时把 extract_spec 的详细错误透传给 E1；可用时跑 §4 结构校验
    if spec is not None:
        sctx_errs, sctx = validate_spec(spec)
        scen_errs = validate_scenario_page_fields(spec, sctx)  # 填充 sctx 供 E3/E7/E8/E9/W2
        version_errs = validate_versions(spec, sctx)           # 填充 sctx 供 E10
        version_errs += validate_item_versions(spec, sctx)    # pages/scenarios 的 versions（E10 扩展）
    else:
        sctx_errs, sctx = spec_errs, empty_ctx
        scen_errs = []
        version_errs = []

    results = [
        rule_e1(dom, spec, sctx_errs, sidecar, sidecar_path),
        rule_e2(dom, spec, sctx),
        rule_e3(dom, spec, sctx),
        rule_e4(dom, spec, sctx),
        rule_e5(dom, spec),
        rule_e6(dom),
        rule_e7(dom, spec, sctx, scen_errs),
        rule_e8(dom, spec, sctx),
        rule_e9(dom, spec, sctx),
        rule_e10(dom, spec, sctx, version_errs),
        rule_e11(dom),
        rule_e12(dom, spec),
        rule_e13(dom, spec, sctx),
        rule_e15(dom),
        rule_w1(dom, spec, sctx),
        rule_w2(dom, spec, sctx),
        rule_w3(dom),
    ]

    errors = sum(1 for r in results if r.status == "FAIL")
    warnings = sum(len(r.messages) for r in results if r.status == "WARN")
    n_req = len(sctx["requirements"])
    n_ix = len(sctx["interactions"])
    n_sc = len(sctx["scenarios"])
    n_pg = len(sctx["pages"])
    n_ver = len(sctx.get("versions") or [])

    if errors:
        final_line = ("PRD-PROTO FAIL errors=%d warnings=%d versions=%d"
                      % (errors, warnings, n_ver))
    else:
        final_line = ("PRD-PROTO OK requirements=%d interactions=%d scenarios=%d pages=%d versions=%d warnings=%d"
                      % (n_req, n_ix, n_sc, n_pg, n_ver, warnings))

    if json_out:
        report = {
            "ok": errors == 0,
            "exit_code": 1 if errors else 0,
            "file": html_path,
            "sidecar": sidecar_path,
            "rules": [{
                "id": r.id,
                "title": r.title,
                "status": {"PASS": "pass", "FAIL": "fail", "WARN": "warn"}[r.status],
                "messages": r.messages,
            } for r in results],
            "summary": {
                "errors": errors,
                "warnings": warnings,
                "requirements": n_req,
                "interactions": n_ix,
                "scenarios": n_sc,
                "pages": n_pg,
                "versions": n_ver,
            },
            "final_line": final_line,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        out = []
        for r in results:
            msgs = r.messages
            shown = msgs[:MAX_MSG_PER_RULE]
            if len(msgs) > MAX_MSG_PER_RULE:
                shown = shown + ["... 另有 %d 条同类违规" % (len(msgs) - MAX_MSG_PER_RULE)]
            head = "[%s] %s %s" % (r.id, r.status, shown[0] if shown else r.title)
            out.append(head)
            for m in shown[1:]:
                out.append("      · " + m.strip())
        out.append(final_line)
        print("\n".join(out))

    return 1 if errors else 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="check_prd_proto.py",
        description="illustrated-prd 产物检查器（契约 §7）。退出码 0=无 E 违规, 1=有 E 违规, 2=用法/文件/硬解析错误。")
    ap.add_argument("html", metavar="output.html", help="待检查的产物 HTML")
    ap.add_argument("--spec", metavar="spec.json", help="可选旁车 spec.json，与内嵌 JSON 做深度相等比对")
    ap.add_argument("--json", action="store_true", dest="json_out", help="输出机器可读 JSON 报告")
    # argparse 的用法错误（缺参数 / 未知参数）默认 exit 2，符合契约
    args = ap.parse_args(argv)
    return run(args.html, args.spec, args.json_out)


if __name__ == "__main__":
    sys.exit(main())
