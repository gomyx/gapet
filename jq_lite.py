#!/usr/bin/env python3
"""gapet: query and reshape JSON data from the shell."""
import argparse
import json
import operator
import re
import sys

STEP = re.compile(r"\.?([A-Za-z_][\w-]*)|\[(\d*|-\d+)\]|\[\"([^\"]*)\"\]")
OPS = {"==": operator.eq, "!=": operator.ne, ">=": operator.ge, "<=": operator.le,
       ">": operator.gt, "<": operator.lt, "~": lambda a, b: re.search(str(b), str(a)) is not None}
WHERE = re.compile(r"^\s*(.+?)\s*(==|!=|>=|<=|>|<|~)\s*(.+?)\s*$")


def compile_path(path):
    if path in ("", "."):
        return []
    steps, pos = [], 0
    while pos < len(path):
        m = STEP.match(path, pos)
        if not m:
            raise ValueError(f"bad path {path!r} at position {pos}")
        if m[2] is not None:
            steps.append(None if m[2] == "" else int(m[2]))
        else:
            steps.append(m[1] if m[1] is not None else m[3])
        pos = m.end()
    return steps


def walk(value, steps):
    """Yield every value reached by steps; None means 'each element'."""
    if not steps:
        yield value
        return
    step, rest = steps[0], steps[1:]
    if step is None:
        items = value.values() if isinstance(value, dict) else value if isinstance(value, list) else []
        for item in items:
            yield from walk(item, rest)
    elif isinstance(step, int):
        if isinstance(value, list) and -len(value) <= step < len(value):
            yield from walk(value[step], rest)
    elif isinstance(value, dict) and step in value:
        yield from walk(value[step], rest)


def first(value, path):
    return next(walk(value, compile_path(path)), None)


def parse_where(text):
    m = WHERE.match(text)
    if not m:
        raise ValueError(f"bad condition {text!r}")
    try:
        literal = json.loads(m[3])
    except json.JSONDecodeError:
        literal = m[3]
    path, op = m[1], OPS[m[2]]

    def test(row):
        found = list(walk(row, compile_path(path)))
        try:
            return any(op(v, literal) for v in found)
        except TypeError:
            return False
    return test


def project(row, spec):
    out = {}
    for field in spec.split(","):
        name, eq, path = field.partition("=")
        if not eq:
            path = name
            name = re.split(r"[.\[]", name.rstrip("]\""))[-1] or name
        out[name.strip()] = first(row, path.strip())
    return out


def main():
    ap = argparse.ArgumentParser(prog="jq_lite.py", description="Query and reshape JSON.")
    ap.add_argument("path", help="path such as .orders[].id")
    ap.add_argument("file", nargs="?", help="defaults to stdin")
    ap.add_argument("--where", action="append", default=[], metavar="EXPR")
    ap.add_argument("--select", metavar="FIELDS", help="a,b,new=old.path")
    ap.add_argument("--sort", metavar="PATH")
    ap.add_argument("--desc", action="store_true")
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--format", choices=["json", "lines", "tsv"], default="json")
    args = ap.parse_args()
    try:
        if args.file:
            with open(args.file, encoding="utf-8") as handle:
                data = json.load(handle)
        else:
            data = json.load(sys.stdin)
        rows = list(walk(data, compile_path(args.path)))
        for condition in args.where:
            rows = list(filter(parse_where(condition), rows))
        if args.sort:
            keyed = [(first(r, args.sort), r) for r in rows]
            present = sorted((k for k in keyed if k[0] is not None), key=lambda k: k[0], reverse=args.desc)
            rows = [r for _, r in present] + [r for k, r in keyed if k is None]
        if args.select:
            rows = [project(r, args.select) for r in rows]
    except (OSError, ValueError, TypeError, re.error) as exc:
        print(f"jq_lite: {exc}", file=sys.stderr)
        return 2
    if args.count:
        print(len(rows))
    elif args.format == "json":
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        if args.format == "tsv" and rows and isinstance(rows[0], dict):
            print("\t".join(rows[0]))
        for row in rows:
            if args.format == "tsv" and isinstance(row, dict):
                print("\t".join(v if isinstance(v, str) and not set(v) & {"\t", "\n"} else json.dumps(v) for v in row.values()))
            else:
                print(row if isinstance(row, str) else json.dumps(row, ensure_ascii=False))
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())
