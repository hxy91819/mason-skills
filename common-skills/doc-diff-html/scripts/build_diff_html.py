#!/usr/bin/env python3
"""Build and validate a Word-style single-file HTML document diff with sidebar comments."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

ALLOWED_TAG_TYPES = {"note", "new", "fix", "sync"}
ANCHOR_RE = re.compile(r'data-comment=["\']([^"\']+)["\']')
ID_RE = re.compile(r'\bid=["\']([^"\']+)["\']')
SCRIPT_TAG_RE = re.compile(r"<\s*/?\s*script\b", re.IGNORECASE)


def template_path() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "template.html"


def validate_data(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["root JSON must be an object"]

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append("title must be a non-empty string")

    body_html = data.get("body_html")
    if not isinstance(body_html, str) or not body_html.strip():
        errors.append("body_html must be a non-empty string")
        body_html = ""
    elif SCRIPT_TAG_RE.search(body_html):
        errors.append("body_html must not contain <script> tags")

    comments = data.get("comments")
    if not isinstance(comments, list):
        errors.append("comments must be a list")
        comments = []

    seen_ids: set[str] = set()
    for idx, item in enumerate(comments):
        if not isinstance(item, dict):
            errors.append(f"comments[{idx}] must be an object")
            continue
        cid = item.get("id")
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"comments[{idx}].id must be a non-empty string")
        elif cid in seen_ids:
            errors.append(f"duplicate comment id: {cid}")
        else:
            seen_ids.add(cid)

        for req in ("title", "body"):
            val = item.get(req)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"comments[{idx}].{req} must be a non-empty string")

        tag_type = item.get("tag_type", "note")
        if tag_type not in ALLOWED_TAG_TYPES:
            errors.append(
                f"comments[{idx}].tag_type must be one of {sorted(ALLOWED_TAG_TYPES)}"
            )

    anchor_ids = set(ANCHOR_RE.findall(body_html))
    missing_anchors = sorted(seen_ids - anchor_ids)
    orphan_anchors = sorted(anchor_ids - seen_ids)
    if missing_anchors:
        errors.append(
            f"comments missing matching data-comment anchor in body_html: {', '.join(missing_anchors)}"
        )
    if orphan_anchors:
        errors.append(
            f"body_html anchors missing matching comment entry: {', '.join(orphan_anchors)}"
        )

    jump_target = data.get("jump_target")
    if jump_target is not None:
        if not isinstance(jump_target, str) or not jump_target.strip():
            errors.append("jump_target must be a non-empty string when provided")
        elif jump_target not in set(ID_RE.findall(body_html)):
            errors.append(
                f'jump_target "{jump_target}" has no matching id="{jump_target}" in body_html'
            )

    copy_md = data.get("copy_markdown")
    if copy_md is not None and not isinstance(copy_md, str):
        errors.append("copy_markdown must be a string when provided")

    return errors


def render_comment_card(item: dict[str, Any]) -> str:
    cid = html.escape(item["id"], quote=True)
    title = html.escape(item["title"])
    body = html.escape(item["body"]).replace("\n", "<br />")
    tag = item.get("tag")
    tag_type = item.get("tag_type", "note")
    tag_html = ""
    if isinstance(tag, str) and tag.strip():
        cls = "comment-tag" if tag_type == "note" else f"comment-tag {tag_type}"
        tag_html = f'<span class="{cls}">{html.escape(tag)}</span>'

    return (
        f'      <div class="comment-card" data-comment="{cid}">\n'
        f'        <div class="comment-head">\n'
        f'          <span class="comment-author">{title}</span>\n'
        f"          {tag_html}\n"
        f"        </div>\n"
        f'        <p class="comment-body">{body}</p>\n'
        f"      </div>"
    )


def render_html(data: dict[str, Any]) -> str:
    tpl = template_path().read_text(encoding="utf-8")

    title = html.escape(data["title"])
    comments: list[dict[str, Any]] = data["comments"]
    comments_html = "\n".join(render_comment_card(c) for c in comments)

    jump_target = data.get("jump_target")
    jump_label = data.get("jump_label") or "跳到修订处"
    jump_btn = (
        f'<a class="action-btn" href="#{html.escape(jump_target, quote=True)}">'
        f"{html.escape(jump_label)}</a>"
        if jump_target
        else ""
    )

    copy_md = data.get("copy_markdown") or ""
    copy_label = data.get("copy_label") or "复制改写后 Markdown"
    copy_btn = (
        f'<button class="action-btn primary" id="copyMdBtn" type="button">'
        f"{html.escape(copy_label)}</button>"
        if copy_md
        else ""
    )
    copy_json = json.dumps(copy_md, ensure_ascii=False).replace("</", "<\\/")

    body_extra_class = " no-comments" if not comments else ""

    out = tpl
    replacements = {
        "__DOC_TITLE__": title,
        "__BODY_EXTRA_CLASS__": body_extra_class,
        "__JUMP_BUTTON__": jump_btn,
        "__COPY_BUTTON__": copy_btn,
        "__BODY_HTML__": data["body_html"],
        "__COMMENT_COUNT__": str(len(comments)),
        "__COMMENTS_HTML__": comments_html,
        "__COPY_MARKDOWN_JSON__": copy_json,
    }
    for token, value in replacements.items():
        out = out.replace(token, value)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate and render a Word-style single-file HTML document diff."
    )
    parser.add_argument("--data", required=True, help="Path to input JSON file")
    parser.add_argument("--out", help="Path to write rendered HTML file")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate input JSON and anchors without requiring --out",
    )
    args = parser.parse_args(argv)

    if not args.check and not args.out:
        parser.error("specify --check, --out, or both")

    data_path = Path(args.data)
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: failed to read JSON {data_path}: {exc}", file=sys.stderr)
        return 1

    errors = validate_data(data)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    if args.check:
        print(
            f"OK: title={data['title']!r}, comments={len(data['comments'])}, "
            f"jump_target={data.get('jump_target')!r}"
        )

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_html(data), encoding="utf-8")
        print(f"WROTE: {out_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
