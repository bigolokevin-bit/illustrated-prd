#!/usr/bin/env python3
"""Verify or sync the blocks shared by the template and the golden sample.

The template (assets/template.html) is the single source of truth; the golden
sample (examples/leave-approval/output.html) is derived from it. Each shared
block is delimited by a pair of markers that must appear exactly once per file:

  tokens : /* tokens:begin */ ... /* tokens:end */      (inside the first <style>)
  style  : <!-- @@sync:style@@ --> <style>...</style> <!-- @@end:style@@ -->
  engine : <!-- @@sync:engine@@ --> <script>...</script> <!-- @@end:engine@@ -->

Usage:
  python3 scripts/sync_assets.py --check   # exit 0 equal, 1 mismatch, 2 bad markers
  python3 scripts/sync_assets.py --write   # copy template blocks into golden
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TEMPLATE = ROOT / "assets" / "template.html"
DEFAULT_GOLDEN = ROOT / "examples" / "leave-approval" / "output.html"

# name, open marker, close marker, element tag wrapping the block (None = bare)
BLOCKS = (
    ("tokens", "/* tokens:begin */", "/* tokens:end */", None),
    ("style", "<!-- @@sync:style@@ -->", "<!-- @@end:style@@ -->", "style"),
    ("engine", "<!-- @@sync:engine@@ -->", "<!-- @@end:engine@@ -->", "script"),
)


class MarkerError(Exception):
    pass


def locate(text: str, name: str) -> tuple[int, int, str]:
    """Return (start, end, content) of the inner block content."""
    for bname, open_marker, close_marker, tag in BLOCKS:
        if bname != name:
            continue
        if text.count(open_marker) != 1:
            raise MarkerError(
                "block %r: open marker %r appears %d times (expected 1)"
                % (name, open_marker, text.count(open_marker))
            )
        if text.count(close_marker) != 1:
            raise MarkerError(
                "block %r: close marker %r appears %d times (expected 1)"
                % (name, close_marker, text.count(close_marker))
            )
        outer_start = text.index(open_marker) + len(open_marker)
        outer_end = text.index(close_marker)
        if outer_end < outer_start:
            raise MarkerError("block %r: close marker precedes open marker" % name)
        body = text[outer_start:outer_end]
        if tag is None:
            return outer_start, outer_end, body
        open_tag = "<%s>" % tag
        close_tag = "</%s>" % tag
        i = body.find(open_tag)
        j = body.rfind(close_tag)
        if i < 0 or j < 0 or j < i:
            raise MarkerError("block %r: missing <%s>...</%s>" % (name, tag, tag))
        if body[:i].strip() or body[j + len(close_tag):].strip():
            raise MarkerError(
                "block %r: unexpected content outside <%s>...</%s>" % (name, tag, tag)
            )
        start = outer_start + i + len(open_tag)
        end = outer_start + j
        return start, end, text[start:end]
    raise MarkerError("unknown block %r" % name)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def first_diff_line(a: str, b: str) -> tuple[int, str, str]:
    """Return (1-based line in a, a line, b line) of the first difference."""
    n = min(len(a), len(b))
    pos = n
    for i in range(n):
        if a[i] != b[i]:
            pos = i
            break
    line_no = a.count("\n", 0, pos) + 1
    a_line = a.splitlines()[line_no - 1] if line_no - 1 < len(a.splitlines()) else a[pos:pos + 80]
    b_line = b.splitlines()[line_no - 1] if line_no - 1 < len(b.splitlines()) else b[pos:pos + 80]
    return line_no, a_line, b_line


def cmd_check(template_text: str, golden_text: str) -> int:
    mismatches = 0
    for name, _, _, _ in BLOCKS:
        try:
            _, _, t = locate(template_text, name)
            _, _, g = locate(golden_text, name)
        except MarkerError as exc:
            print("ERROR " + str(exc), file=sys.stderr)
            return 2
        if t == g:
            print("%-7s OK   %d chars" % (name, len(t)))
        else:
            mismatches += 1
            line_no, tl, gl = first_diff_line(t, g)
            print(
                "%-7s DIFF template=%d chars golden=%d chars first diff at line %d"
                % (name, len(t), len(g), line_no)
            )
            print("  template: %s" % tl)
            print("  golden  : %s" % gl)
    if mismatches:
        print("SYNC FAIL %d block(s) differ" % mismatches, file=sys.stderr)
        return 1
    print("SYNC OK 3 blocks identical")
    return 0


def cmd_write(template_path: Path, golden_path: Path) -> int:
    template_text = read(template_path)
    golden_text = read(golden_path)
    changed = 0
    for name, _, _, _ in BLOCKS:
        try:
            _, _, new_content = locate(template_text, name)
            start, end, old_content = locate(golden_text, name)
        except MarkerError as exc:
            print("ERROR " + str(exc), file=sys.stderr)
            return 2
        if old_content == new_content:
            print("%-7s unchanged %d chars" % (name, len(old_content)))
            continue
        golden_text = golden_text[:start] + new_content + golden_text[end:]
        changed += 1
        print("%-7s written %d -> %d chars" % (name, len(old_content), len(new_content)))
    golden_path.write_text(golden_text, encoding="utf-8")
    print("SYNC WRITE done, %d block(s) updated in %s" % (changed, golden_path))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify blocks (default)")
    parser.add_argument("--write", action="store_true", help="write template blocks into golden")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    parser.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN)
    args = parser.parse_args(argv)
    if args.check and args.write:
        parser.error("use either --check or --write, not both")
    if not args.template.is_file():
        print("ERROR template not found: %s" % args.template, file=sys.stderr)
        return 2
    if not args.golden.is_file():
        print("ERROR golden not found: %s" % args.golden, file=sys.stderr)
        return 2
    if args.write:
        return cmd_write(args.template, args.golden)
    return cmd_check(read(args.template), read(args.golden))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
