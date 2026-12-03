#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""run_fixtures.py — check_prd_proto.py 自测夹具（B2）。

一命令跑完：
    python3 scripts/fixtures/run_fixtures.py

做法：
1. 用 make_mutants.py 从金样生成合规基线与 12 个定点破坏变体（临时目录）；
2. 基线（带 --spec）断言 exit 0；
3. 每个违例断言 exit 1 且输出含对应规则编号（W3 是告警，断言 exit 0 + [W3] WARN）；
4. 含 3 个旧规则回归断言（E1 结构 / E3 孤儿锚点 / E10 版本引用），证明旧行为未改坏。

末行固定为 `FIXTURES OK n/m`（全绿）或 `FIXTURES FAIL k/m`（有失败）。
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CHECKER = os.path.join(ROOT, "scripts", "check_prd_proto.py")

sys.path.insert(0, HERE)
from make_mutants import build_mutants  # noqa: E402


def run_checker(html, spec=None):
    cmd = [sys.executable, CHECKER, html]
    if spec:
        cmd += ["--spec", spec]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def has_rule_status(output, rule, status):
    return re.search(r"^\[%s\] %s\b" % (re.escape(rule), status), output, re.M) is not None


def main(argv=None):
    ap = argparse.ArgumentParser(description="check_prd_proto.py 自测夹具")
    ap.add_argument("--out", help="变体输出目录（默认临时目录；给定时不自动删除）")
    ap.add_argument("--keep", action="store_true", help="保留临时目录并打印路径")
    args = ap.parse_args(argv)

    started = time.time()
    out_dir = args.out or tempfile.mkdtemp(prefix="prd-fixtures-")
    try:
        try:
            base, spec, made = build_mutants(out_dir)
        except RuntimeError as exc:
            print("FIXTURES FAIL 0/%d — 基线漂移: %s" % (1, exc))
            return 1

        total = 0
        failed = 0
        details = []

        # 1) 合规基线
        total += 1
        code, out, err = run_checker(base, spec)
        ok = code == 0 and "PRD-PROTO OK" in out
        if ok:
            print("ok   baseline (exit 0, PRD-PROTO OK)")
        else:
            failed += 1
            print("FAIL baseline: exit=%d" % code)
            details.append("[baseline]\n%s%s" % (out, err))

        # 2) 变体断言
        for name, rule, path in made:
            total += 1
            code, out, err = run_checker(path)
            text = out + err
            if rule == "W3":
                # W3 是告警规则：不阻塞退出码，只能断言 WARN 出现
                ok = code == 0 and has_rule_status(text, "W3", "WARN")
                expect = "exit 0 + [W3] WARN"
            else:
                ok = code == 1 and has_rule_status(text, rule, "FAIL")
                expect = "exit 1 + [%s] FAIL" % rule
            if ok:
                print("ok   %-40s %s" % (name, expect))
            else:
                failed += 1
                print("FAIL %-40s 期望 %s，实际 exit=%d" % (name, expect, code))
                details.append("[%s]\n%s%s" % (name, out, err))

        n_ok = total - failed
        elapsed = time.time() - started
        if failed:
            print("\n" + "\n\n".join(details))
            print("FIXTURES FAIL %d/%d (%.2fs)" % (n_ok, total, elapsed))
            return 1
        print("FIXTURES OK %d/%d (%.2fs)" % (n_ok, total, elapsed))
        return 0
    finally:
        if args.keep:
            print("fixtures kept: %s" % out_dir)
        elif not args.out:
            import shutil
            shutil.rmtree(out_dir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
