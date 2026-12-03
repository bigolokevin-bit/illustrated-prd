#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_mutants.py — 从金样派生检查器自测变体（B2）。

不复制金样进 fixtures：基线直接用 examples/leave-approval/output.html + spec.json
（契约允许「直接用金样做合规基线」）。本脚本按定点破坏生成变体，每个变体只破坏
一条（或一组同源）规则，供 run_fixtures.py 断言拦截。

用法：
    python3 scripts/fixtures/make_mutants.py --out /tmp/prd-fixtures
    python3 scripts/fixtures/make_mutants.py --out /tmp/prd-fixtures \
        --baseline examples/leave-approval/output.html \
        --spec examples/leave-approval/spec.json
"""
import argparse
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DEFAULT_BASELINE = os.path.join(ROOT, "examples", "leave-approval", "output.html")
DEFAULT_SPEC = os.path.join(ROOT, "examples", "leave-approval", "spec.json")

DOC_SECTION_RE = re.compile(
    r'<section\b[^>]*class="[^"]*doc-section[^"]*"[^>]*>.*?</section>[ \t]*\r?\n?',
    re.S)


def _replace_once(text, old, new, label):
    if text.count(old) < 1:
        raise RuntimeError("基线漂移：找不到 %s（%r）" % (label, old[:80]))
    return text.replace(old, new, 1)


def _sub_once(text, pattern, repl, label, flags=0):
    out, n = re.subn(pattern, repl, text, count=1, flags=flags)
    if n != 1:
        raise RuntimeError("基线漂移：%s 未命中（pattern=%r）" % (label, pattern))
    return out


def _mutate_splitter_in_aside(raw):
    m = re.search(r'(?m)^[ \t]*(<div id="doc-splitter".*?</div>)[ \t]*\r?\n', raw)
    if not m:
        raise RuntimeError("基线漂移：找不到 #doc-splitter 单行")
    splitter = m.group(1)
    raw = raw[:m.start()] + raw[m.end():]
    return _sub_once(raw, r'(?m)^([ \t]*<aside id="doc-pane"[^>]*>\r?\n)',
                     lambda mm: mm.group(1) + "    " + splitter + "\n",
                     "doc-pane 开标签")


def _mutate_doc_tabs_outside(raw):
    m = re.search(r'(?m)^[ \t]*(<div class="doc-tabs".*?</div>)[ \t]*\r?\n', raw)
    if not m:
        raise RuntimeError("基线漂移：找不到 .doc-tabs 单行")
    tabs = m.group(1)
    raw = raw[:m.start()] + raw[m.end():]
    return _sub_once(raw, r'(?m)^(</main>)', lambda mm: "    " + tabs + "\n" + mm.group(1),
                     "</main>")


def _mutate_missing_agent_guide(raw):
    blocks = list(DOC_SECTION_RE.finditer(raw))
    for m in blocks:
        if 'data-doc-id="agent-guide"' in m.group(0):
            return raw[:m.start()] + raw[m.end():]
    raise RuntimeError("基线漂移：找不到 agent-guide doc-section")


def _mutate_outline_mismatch(raw):
    return _sub_once(raw, r'(?m)^[ \t]*<a href="#doc-tldr"[^\n]*\r?\n', "",
                     "大纲 tldr 链接")


def _mutate_half_sections(raw):
    blocks = list(DOC_SECTION_RE.finditer(raw))
    if len(blocks) < 6:
        raise RuntimeError("基线漂移：doc-section 少于 6 个（实际 %d）" % len(blocks))
    drop = blocks[:5]
    for m in reversed(drop):
        raw = raw[:m.start()] + raw[m.end():]
    return raw


def _mutate_bad_requirement_version(raw):
    # 只在 requirements 首条 R-001 后插入 versions；不改 JSON 其他字段，避免依赖序列化格式。
    if '"id": "R-001"' not in raw:
        raise RuntimeError("基线漂移：内嵌 JSON 找不到 R-001")
    return _replace_once(raw, '"id": "R-001"',
                         '"id": "R-001", "versions": ["v9.9"]',
                         "R-001 版本引用")


def _mutate_no_version_markers(raw):
    out = re.sub(r'\s+data-version(?:-remove)?="[^"]*"', "", raw)
    if out == raw:
        raise RuntimeError("基线漂移：找不到 data-version/data-version-remove 标注")
    return out


def _mutate_missing_prd_reset(raw):
    if "prd:reset" not in raw:
        raise RuntimeError("基线漂移：找不到 prd:reset")
    return raw.replace("prd:reset", "prd:removed")


def _mutate_accent_black(raw):
    m = re.search(r":root\s*\{.*?\}", raw, re.S)
    if not m:
        raise RuntimeError("基线漂移：产物找不到 :root 块")
    block = m.group(0)
    new_block, n = re.subn(r"--accent\s*:\s*#[0-9A-Fa-f]{6}\s*;", "--accent: #000000;", block)
    if n != 1:
        raise RuntimeError("基线漂移：:root 内 --accent 命中 %d 次" % n)
    return raw[:m.start()] + new_block + raw[m.end():]


def _mutate_orphan_doc_id(raw):
    return _replace_once(raw, 'data-doc-id="R-001"', 'data-doc-id="R-099"',
                         "doc 卡片 R-001")


def _mutate_missing_chrome(raw):
    return _replace_once(raw, '<div id="scenario-nav"></div>', '', "#scenario-nav")


def _mutate_bad_data_version(raw):
    return _replace_once(raw, 'data-version="v1.1"', 'data-version="v9.9"',
                         "首个 data-version")


MUTATIONS = [
    ("e11_splitter_in_aside.html", "E11", _mutate_splitter_in_aside),
    ("e11_doc_tabs_outside.html", "E11", _mutate_doc_tabs_outside),
    ("e12_missing_agent_guide.html", "E12", _mutate_missing_agent_guide),
    ("e12_outline_mismatch.html", "E12", _mutate_outline_mismatch),
    ("e12_half_sections.html", "E12", _mutate_half_sections),
    ("e13_bad_requirement_version.html", "E13", _mutate_bad_requirement_version),
    ("e13_no_version_markers.html", "E13", _mutate_no_version_markers),
    ("e15_accent_black.html", "E15", _mutate_accent_black),
    ("w3_missing_prd_reset.html", "W3", _mutate_missing_prd_reset),
    # 旧规则回归（证明新规则没有改坏旧行为）
    ("old_e1_missing_chrome.html", "E1", _mutate_missing_chrome),
    ("old_e3_orphan_doc_id.html", "E3", _mutate_orphan_doc_id),
    ("old_e10_bad_data_version.html", "E10", _mutate_bad_data_version),
]


def build_mutants(out_dir, baseline=DEFAULT_BASELINE, spec_path=DEFAULT_SPEC):
    """生成基线与全部变体，返回 (baseline_html, spec_copy, [(name, rule, path)])。"""
    if not os.path.isfile(baseline):
        raise RuntimeError("找不到基线产物: %s" % baseline)
    if not os.path.isfile(spec_path):
        raise RuntimeError("找不到基线 spec: %s" % spec_path)
    os.makedirs(out_dir, exist_ok=True)
    with open(baseline, "r", encoding="utf-8") as f:
        raw = f.read()

    base_out = os.path.join(out_dir, "baseline.html")
    spec_out = os.path.join(out_dir, "baseline.spec.json")
    with open(base_out, "w", encoding="utf-8") as f:
        f.write(raw)
    shutil.copyfile(spec_path, spec_out)

    made = []
    for name, rule, fn in MUTATIONS:
        mutated = fn(raw)
        if mutated == raw:
            raise RuntimeError("变体 %s 没有产生任何改动" % name)
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(mutated)
        made.append((name, rule, path))
    return base_out, spec_out, made


def main(argv=None):
    ap = argparse.ArgumentParser(description="从金样派生检查器自测变体")
    ap.add_argument("--out", required=True, help="输出目录（会被创建/覆盖同名文件）")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE, help="基线产物 HTML")
    ap.add_argument("--spec", default=DEFAULT_SPEC, help="基线旁车 spec.json")
    args = ap.parse_args(argv)
    try:
        base, spec, made = build_mutants(args.out, args.baseline, args.spec)
    except RuntimeError as exc:
        sys.stderr.write("ERROR: %s\n" % exc)
        return 1
    print("baseline: %s" % base)
    print("spec: %s" % spec)
    for name, rule, path in made:
        print("mutant: %-40s rule=%s" % (name, rule))
    print("MUTANTS OK %d" % (len(made) + 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
