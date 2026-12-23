"""Run with python3 -m unittest discover -s tests. Browser coverage needs Playwright Chromium."""

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_diff.py"


class DiffTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.config = self.root / "review.json"
        self.out = self.root / "review.html"

    def render(self, texts, ranges, *, check=False, invalid=False, **options):
        versions = []
        for i, text in enumerate(texts):
            snapshot = self.root / f"{i}.md"
            snapshot.write_bytes(text.encode())
            versions.append({"label": f"rev{i}", "file": snapshot.name})
        items = [
            {"title": f"第 {i} 项", "why": "一次只讨论一项修改。", "lines": refs}
            for i, refs in enumerate(ranges)
        ]
        config = {
            "path": "my skill/SKILL.md",
            "versions": versions,
            "items": items,
            **options,
        }
        self.config.write_text(json.dumps(config), encoding="utf-8")
        command = [sys.executable, str(SCRIPT), "--data", str(self.config)]
        command += ["--check"] if check else ["--out", str(self.out)]
        run = subprocess.run(command, capture_output=True, text=True)
        if invalid:
            self.assertNotEqual(run.returncode, 0)
            self.assertNotIn("Traceback", run.stderr)
            return run.stderr
        self.assertEqual(run.returncode, 0, run.stderr)
        if check:
            return json.loads(run.stdout)
        page = self.out.read_text(encoding="utf-8")
        return json.loads(
            re.search(
                r'<script type="application/json" id="report">(.*?)</script>',
                page,
                re.S,
            )[1]
        )

    def apply(self, before, patch):
        file = self.root / "my skill" / "SKILL.md"
        file.parent.mkdir(exist_ok=True)
        file.write_bytes(before.encode())
        subprocess.run(
            ["git", "apply", "--no-index", "-"],
            input=patch.encode(),
            cwd=self.root,
            check=True,
        )
        return file.read_bytes()

    def test_switching_baselines_keeps_exact_draft(self):
        texts = [
            "标题\r\n同句\r\n同句\r\n",
            "标题\r\n同句\r\n插入\r\n同句\r\n",
            "标题\r\n同句\r\n插入\r\n替代\r\n末行",
        ]
        ranges = [[None, 3, 3], [3, 4, "4-5"]]
        stats = self.render(texts, ranges, check=True)
        self.assertFalse(self.out.exists())
        self.assertEqual(stats["changes"], {"rev0": 2, "rev1": 1})
        data = self.render(texts, ranges, base="rev1")
        self.assertEqual(data["text"], texts)
        for i, patch in enumerate(data["patch"]):
            self.assertEqual(self.apply(texts[i], patch), texts[-1].encode())

    def test_entire_file_and_eof(self):
        for a, b, ref in [
            ("", "新增", [None, 1]),
            ("删除\n", "", [1, None]),
            ("same", "same\n", [1, 1]),
            ("\nA\nB\n", "\nB\n", [2, None]),
        ]:
            with self.subTest(a=a, b=b):
                data = self.render([a, b], [ref], mode="applied")
                self.assertEqual(self.apply(a, data["patch"][0]), b.encode())

    def test_unchanged(self):
        stats = self.render(["相同", "相同"], [], check=True)
        self.assertEqual(stats["changes"], {"rev0": 0})

    def test_reject_incomplete_or_ambiguous_annotations_before_overwrite(self):
        self.out.write_text("previous")
        for ranges in [
            [],
            [[1, 1]],
            [[2, 2]],
            [[1, 1], [1, 2]],
            [[2, 2], [1, 1]],
            [[None, None]],
            [["1-3", 2]],
            [[1]],
            [["2-1", 1]],
        ]:
            with self.subTest(ranges=ranges):
                self.render(["a\nb\n", "b\na\n"], ranges, invalid=True)
        self.render(
            ["a", "b"], [], items=[{"title": "why?", "lines": [1, 1]}], invalid=True
        )
        self.render(["a", "b", "a"], [[1, None, 1]], invalid=True)
        self.assertEqual(self.out.read_text(), "previous")

    @unittest.skipUnless(
        importlib.util.find_spec("playwright"), "install Playwright to run browser test"
    )
    def test_viewer(self):
        from playwright.sync_api import sync_playwright

        literal = "</script><b>旧字</b>"
        texts = [
            literal + "\n",
            literal + "\n新增",
            literal.replace("旧", "新") + "\n新增",
        ]
        items = [
            dict(title=literal, why=literal, lines=[1, 1, 1]),
            dict(title="附录", why="扩充", lines=[None, 2, 2]),
        ]
        self.render(texts, [], items=items)
        with sync_playwright() as pw:
            if not Path(pw.chromium.executable_path).exists():
                self.skipTest("install Playwright Chromium to run browser test")
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto(self.out.as_uri())
            self.assertEqual(page.locator("article").count(), 2)
            self.assertEqual(
                page.locator("article").first.locator("h3").text_content(), literal
            )
            self.assertEqual(page.locator("ins").first.text_content(), "新")
            self.assertEqual(page.locator("del").first.text_content(), "旧")
            page.select_option("#mega", "todo")
            self.assertEqual(page.locator("article").count(), 1)
            page.click('[data-base="1"]')
            page.click('[data-view="patch"]')
            with page.expect_download() as result:
                page.click('.sheet [data-action="patch"]')
            self.assertEqual(
                self.apply(texts[1], result.value.path().read_bytes().decode()),
                texts[-1].encode(),
            )
            page.set_viewport_size({"width": 360, "height": 720})
            page.click('[data-view="draft"]')
            with page.expect_download() as result:
                page.click('.sheet [data-action="save"]')
            self.assertEqual(result.value.path().read_bytes(), texts[-1].encode())
            page.click('[data-view="review"]')
            self.assertTrue(
                page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            )
            self.assertEqual(errors, [])
            browser.close()
