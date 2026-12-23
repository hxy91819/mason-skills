#!/usr/bin/env python3
"""Build an offline, annotated Skill diff from complete UTF-8 snapshots."""

import argparse
import difflib
import html
import json
import re
from pathlib import Path
from string import Template

ASSETS = Path(__file__).resolve().parents[1] / "assets"
# Keep Latin words and flags together, while highlighting individual CJK edits.
TOKEN = re.compile(r"[A-Za-z0-9_]+(?:[-/’'][A-Za-z0-9_]+)*|[ \t]+|\r?\n|.", re.DOTALL)


def highlight(left, right):
    words = [TOKEN.findall(s) for s in (left, right)]
    result = [[], []]
    matcher = difflib.SequenceMatcher(str.isspace, *words, autojunk=False)
    for kind, a, b, c, d in matcher.get_opcodes():
        for out, tokens, tag in zip(
            result, [words[0][a:b], words[1][c:d]], ["del", "ins"]
        ):
            part = html.escape("".join(tokens), quote=False)
            if part and kind != "equal":
                part = f"<{tag}>{part}</{tag}>"
            out.append(part)
    return ["".join(side) for side in result]


def lines(text):
    # Git counts LF, not all Unicode line separators. Keep CRLF and missing final LF.
    return re.findall(r"[^\n]*\n|[^\n]+$", text)


def patch(left, right, path):
    suffix = "\t" if " " in path else ""
    delta = difflib.unified_diff(left, right, f"a/{path}{suffix}", f"b/{path}{suffix}")
    return "".join(
        s if s.endswith("\n") else s + "\n\\ No newline at end of file\n" for s in delta
    )


def field(obj, key, default=None):
    value = obj.get(key, default) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少文本字段 {key}")
    return value


def span(value, size):
    if value is None:
        return None
    match = re.fullmatch(r"([1-9]\d*)(?:-([1-9]\d*))?", str(value))
    if match:
        first, last = match.groups()
        if int(first) <= int(last or first) <= size:
            return int(first) - 1, int(last or first)
    raise ValueError(f"行号 {value!r} 无效，文件共 {size} 行")


def check_gap(chunks, starts, labels):
    """Identical gaps prove annotations cover every change in every version."""
    for index, chunk in enumerate(chunks[1:], 1):
        if chunk != chunks[0]:
            offset = next(
                (i for i, (a, b) in enumerate(zip(chunks[0], chunk)) if a != b),
                min(len(chunks[0]), len(chunk)),
            )
            raise ValueError(
                f"存在未批注的差异或行号错位，检查 {labels[0]} L{starts[0] + offset} 和 "
                f"{labels[index]} L{starts[index] + offset} 附近（包括空行）"
            )


def annotate(items, docs, labels):
    if not isinstance(items, list):
        raise ValueError("items 必须是数组")
    cursor = [0] * len(docs)
    cards = []
    for number, item in enumerate(items, 1):
        try:
            title = field(item, "title")
            why = field(item, "why")
            refs = item.get("lines")
            if (
                not isinstance(refs, list)
                or len(refs) != len(docs)
                or all(r is None for r in refs)
            ):
                raise ValueError("lines 应与版本一一对应，至少一侧有内容")
            spans = [span(r, len(doc)) for r, doc in zip(refs, docs)]
            gap = next(s[0] - pos for s, pos in zip(spans, cursor) if s)
            if any(s and s[0] < pos for s, pos in zip(spans, cursor)):
                raise ValueError("批注范围重叠或顺序颠倒")
            bounds = [s or (pos + gap, pos + gap) for s, pos in zip(spans, cursor)]
            check_gap(
                [doc[pos:start] for doc, pos, (start, _) in zip(docs, cursor, bounds)],
                [p + 1 for p in cursor],
                labels,
            )
            parts = [
                dict(
                    line=start + 1 if start != end else None,
                    end=end,
                    text="".join(doc[start:end]),
                )
                for doc, (start, end) in zip(docs, bounds)
            ]
            cursor = [end for _, end in bounds]
            cards.append(
                {
                    "id": f"{number:02d}",
                    "title": title,
                    "why": why,
                    "group": field(item, "group", "条文对照"),
                    "note": field(item, "note") if "note" in item else "",
                    "parts": parts,
                    "diff": [
                        highlight(p["text"], parts[-1]["text"]) for p in parts[:-1]
                    ],
                }
            )
        except ValueError as exc:
            raise ValueError(f"第 {number} 条批注 · {exc}") from exc
    check_gap(
        [doc[pos:] for doc, pos in zip(docs, cursor)], [p + 1 for p in cursor], labels
    )
    return cards


def build(source, output=None):
    data = json.loads(source.read_bytes())
    path = field(data, "path")
    if path.startswith("/") or ".." in path.split("/") or re.search(r"[\r\n\t]", path):
        raise ValueError("path 应为仓库相对路径")
    mode = data.get("mode", "proposal")
    if mode not in ("proposal", "applied"):
        raise ValueError("mode 应为 proposal 或 applied")
    versions = data.get("versions")
    if not isinstance(versions, list) or len(versions) < 2:
        raise ValueError("至少需要两份完整快照")
    labels = [field(v, "label") for v in versions]
    if len(set(labels)) != len(labels):
        raise ValueError("版本名称重复")
    start = data.get("base", labels[0])
    if start not in labels[:-1]:
        raise ValueError("base 必须是左侧版本的名称")
    files = [(source.parent / field(v, "file")).resolve() for v in versions]
    if output and output.resolve() in [source.resolve(), *files]:
        raise ValueError("输出路径与输入文件相同")
    texts = [p.read_bytes().decode("utf-8") for p in files]
    docs = [lines(t) for t in texts]
    cards = annotate(data.get("items"), docs, labels)
    payload = {
        "path": path,
        "title": field(data, "title", "Skill 文本对照"),
        "base": labels.index(start),
        "proposal": mode == "proposal",
        "labels": labels,
        "text": texts,
        "cards": cards,
        "patch": [patch(doc, docs[-1], path) for doc in docs[:-1]],
    }
    summary = {
        "versions": dict(zip(labels, map(len, texts))),
        "annotations": len(cards),
        "changes": {
            label: sum(c["parts"][i]["text"] != c["parts"][-1]["text"] for c in cards)
            for i, label in enumerate(labels[:-1])
        },
    }
    if output:
        # No source text is interpreted as markup, including a literal closing script tag.
        page = Template(
            (ASSETS / "template.html").read_text(encoding="utf-8")
        ).substitute(
            title=html.escape(payload["title"]),
            css=(ASSETS / "style.css").read_text(encoding="utf-8"),
            js=(ASSETS / "viewer.js").read_text(encoding="utf-8"),
            payload=json.dumps(
                payload, ensure_ascii=False, separators=(",", ":")
            ).replace("<", r"\u003c"),
            fallback=html.escape(payload["patch"][payload["base"]]),
        )
        output.write_bytes(page.encode("utf-8"))
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, required=True)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path)
    action.add_argument("--check", action="store_true")
    args = cli.parse_args()
    try:
        print(json.dumps(build(args.data, args.out), ensure_ascii=False))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
