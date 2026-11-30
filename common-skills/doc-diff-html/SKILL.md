---
name: doc-diff-html
description: 将文档或文本修改方案渲染为仿 Word 审阅样式的单文件 HTML（中间完整原文与红绿修订、右侧固定批注栏、修订/成稿/原稿三态切换）。
disable-model-invocation: true
triggers:
  - user
---

# Doc Diff HTML

把文本或文档的修改方案渲染为仿 Word 审阅样式的单文件 HTML：中间纸张展示完整原文与修订标记，右侧固定侧边栏展示批注，支持「修订与批注 / 最终成稿（无标记）/ 仅看原稿」三态切换与一键复制新版 Markdown。

仅在用户显式调用 `$doc-diff-html` 时运行。脚本从本技能解析后的根目录运行，不依赖固定安装路径。

## 内容编写原则

1. **保留完整原文**：中间正文放入源文档的完整原文；未修改的章节原样保留，不截断省略。
2. **延续原文格式与篇幅**：改写后的结构、列表层级与文字密度与原文保持一致；原文是简洁列表时继续用列表，不擅自加复杂表格或多余小节。
3. **按改动粒度选标记方式**：
   - **句内/词级改动**：在原段落内使用 `<del class="rev-del">旧内容</del><ins class="rev-ins">新内容</ins>`。
   - **整节结构重写**：先用 `<div class="rev-del-block"><span class="rev-label">原稿</span>...</div>` 保留原节，再紧跟 `<div class="rev-ins-block"><span class="rev-label">改写后</span>...</div>`，避免跨段重组时红绿交错难以阅读。
4. **批注精炼且一一对应**：用 `<span class="c-anchor" data-comment="c1">高亮片段<span class="c-num">1</span></span>` 标记正文锚点，右侧每条批注用 1–3 句讲清改动原因或取舍。

## 生成与校验

将文档与批注整理为 JSON（字段见下表），调用本技能脚本校验并生成单文件 HTML：

```bash
python3 <本技能根目录>/scripts/build_diff_html.py --data <input.json> --check
python3 <本技能根目录>/scripts/build_diff_html.py --data <input.json> --out <output.html>
```

JSON 结构：

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `title` | 是 | 页面与顶部栏标题 |
| `body_html` | 是 | 完整正文 HTML 片段（含修订标记与 `data-comment` 锚点，禁止 `<script>`） |
| `comments` | 是 | 批注数组，每项含 `id`、`title`、`body`，可选 `tag` 与 `tag_type`（`note` / `new` / `fix` / `sync`） |
| `jump_target` | 否 | 快捷跳转目标元素 `id`（如首个修订章节） |
| `jump_label` | 否 | 跳转按钮文案，默认「跳到修订处」 |
| `copy_markdown` | 否 | 顶部一键复制按钮复制的纯净 Markdown 文本 |
| `copy_label` | 否 | 复制按钮文案，默认「复制改写后 Markdown」 |

输出 HTML 写到用户指定位置或当前会话 scratch/临时目录，不污染业务代码仓库。

## 完成条件

- `--check` 退出码为 0（确认批注与正文锚点双向匹配、跳转目标存在、无注入 `<script>`）。
- 成功产出离线可打开的单文件 HTML，向用户返回可点击的 `file://` 链接，并用简短要点总结核心改动。
