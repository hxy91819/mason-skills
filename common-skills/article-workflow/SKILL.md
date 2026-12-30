---
name: article-workflow
description: 手动调用 `$article-workflow`，按阶段整理长文，从口述稿清洗、事实核查、编辑到终审和渠道草稿同步，也可将已验证的操作整理为新阶段。
disable-model-invocation: true
triggers: [user]
---

# 长文编辑工作流

按阶段号、名称或目标产物选择下表中的说明，只读取所选阶段。各阶段共用文章项目中的 `.article-workflow/`。例如 `$article-workflow 4.5` 整合主稿，`$article-workflow final-review` 执行终审。未指定阶段时根据现有产物建议下一步。

按请求执行指定阶段，完成后交付产物、检查结果和待作者决定的事项。连续执行时逐阶段核对输入，沿用已确认的判断。影响文章方向、事实归属和风格的未决问题交给作者决定。

| 阶段 | 说明 | 任务 |
|---|---|---|
| 0 | [brief](references/brief.md) | 根据口述稿和大纲整理编辑简报 |
| 0.5 | [clean-sources](references/clean-sources.md) | 清洗口述材料 |
| 1 | [section-review](references/section-review.md) | 逐节检查叙事 |
| 2 | [evidence-pool](references/evidence-pool.md) | 核实事实、整理证据池 |
| 3 | 作者自读 | 作者直接编辑 `.article-workflow/00-cleaned-sources/` |
| 3.5 | [ai-edit-pass](references/ai-edit-pass.md) | 根据作者已确认的意见代改 |
| 4 | [global-review](references/global-review.md) | 检查全篇连贯性 |
| 4.5 | [main-draft](references/main-draft.md) | 整合主稿 |
| 4.6 | [visual-plan](references/visual-plan.md) | 规划插图和提示词 |
| 5.0 | [style-bible](references/style-bible.md) | 提炼风格手册 |
| 5 | [polish](references/polish.md) | 按风格手册逐轮润色 |
| 6 | [final-review](references/final-review.md) | 终审与读者测试 |
| 8 | [publish](references/publish.md) | 同步渠道草稿、检查图片映射和文案 |
| 扩展 | [skill-maker](references/skill-maker.md) | 把已验证的操作整理成可复用阶段 |

阶段 5.0 是风格手册，阶段 5 是润色。润色缺少手册时先按 5.0 完成风格确认。阶段 8 生成渠道草稿，实际对外发布按用户授权执行。
