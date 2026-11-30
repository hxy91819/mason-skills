#!/usr/bin/env python3
"""Unit tests for build_diff_html.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "build_diff_html.py"
sys.path.insert(0, str(SCRIPT.parent))
import build_diff_html  # noqa: E402


def sample_payload() -> dict:
    return {
        "title": "方案修订（批注版）",
        "jump_target": "sec-2",
        "jump_label": "跳到第二节",
        "copy_label": "复制新版",
        "copy_markdown": "## 第二节\n\n- 改写内容 </script>",
        "body_html": (
            '<h1>标题</h1>'
            '<p>未改动段落，<del class="rev-del">旧词</del><ins class="rev-ins">新词</ins>。</p>'
            '<h2 id="sec-2">第二节</h2>'
            '<div class="rev-del-block"><span class="rev-label">原稿</span><p>旧版说明</p></div>'
            '<div class="rev-ins-block"><span class="rev-label">改写后</span>'
            '<p><span class="c-anchor" data-comment="c1">新版说明<span class="c-num">1</span></span></p>'
            "</div>"
        ),
        "comments": [
            {
                "id": "c1",
                "title": "批注 #1 · 精简表达",
                "tag": "核心重构",
                "tag_type": "new",
                "body": "合并冗余表述，保留核心结论。",
            }
        ],
    }


class TestBuildDiffHtml(unittest.TestCase):
    def test_valid_payload_renders_clean_single_file_html(self) -> None:
        payload = sample_payload()
        self.assertEqual(build_diff_html.validate_data(payload), [])
        rendered = build_diff_html.render_html(payload)
        self.assertIn("方案修订（批注版）", rendered)
        self.assertIn('href="#sec-2"', rendered)
        self.assertIn('data-comment="c1"', rendered)
        self.assertIn("批注 #1 · 精简表达", rendered)
        # Ensure closing script tags in copy_markdown are safely escaped
        self.assertNotIn("改写内容 </script>", rendered)
        self.assertIn("改写内容 <\\/script>", rendered)

    def test_detects_anchor_mismatch_and_missing_jump_target(self) -> None:
        payload = sample_payload()
        payload["jump_target"] = "nonexistent"
        payload["comments"].append(
            {"id": "c2", "title": "批注 #2", "body": "孤立批注"}
        )
        errors = build_diff_html.validate_data(payload)
        self.assertTrue(any("c2" in e for e in errors))
        self.assertTrue(any("nonexistent" in e for e in errors))

    def test_rejects_script_tag_in_body_html(self) -> None:
        payload = sample_payload()
        payload["body_html"] += "<script>alert(1)</script>"
        errors = build_diff_html.validate_data(payload)
        self.assertTrue(any("<script>" in e for e in errors))

    def test_cli_check_and_out(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_file = Path(tmp) / "in.json"
            out_file = Path(tmp) / "out.html"
            data_file.write_text(
                json.dumps(sample_payload(), ensure_ascii=False), encoding="utf-8"
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--data",
                    str(data_file),
                    "--check",
                    "--out",
                    str(out_file),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(out_file.exists())
            html_text = out_file.read_text(encoding="utf-8")
            self.assertIn("修订与批注", html_text)
            self.assertIn("最终成稿（无标记）", html_text)
            self.assertIn("仅看原稿", html_text)


if __name__ == "__main__":
    unittest.main()
