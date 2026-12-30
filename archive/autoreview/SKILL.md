---
name: autoreview
description: "Archived autoreview workflow for historical reference."
disable-model-invocation: true
triggers: [user]
metadata:
  status: archived
---

> 已退役，仅供查阅历史实现。

# Auto Review

必须先按名称加载 `$bb-model-routing`；其路由配置是 reviewer 的 provider、模型、推理级别与 fallback 的唯一来源。依赖不可用时报告缺失，不改用本机 CLI 或宿主 subagent。

## 派发审查

由写作线程发起审查，核实发现并在最终回复中附上结论。

派发前核对受影响的定向测试、类型检查和 validator 结果，说明失败项与未覆盖范围。交付时仍按项目要求验证对应版本的测试与 CI。

确定准确的审查目标：未提交改动、分支相对指定 base 的差异，或指定 commit；同时整理原始需求、验收条件，以及针对该精确 SHA 已跑过的测试日志路径与退出码（供 reviewer 默认复用，避免重复跑长耗时全量套件）。读取[审查提示词](references/review-prompt.md)，把其中完整的审查标准、输出格式与本次具体范围一起写入 `--task`。

用稳定的交付标识（仓库#MR号或分支名）串联首审、修复后的增量复审和失败重派。`bb-dispatch` 按 `--review-of` 为各路审查编号，不限制轮次。

```bash
bb-dispatch --purpose review --review-of '<交付标识>' --task '<仓库、Git 审查范围、原始需求、验收条件，以及 references/review-prompt.md 的完整审查标准和输出格式>'
```

将占位文本换成实际路径、ref、需求和提示词内容；不要只把提示词文件路径交给 reviewer，因为派发环境可能无法读取该文件。模型或推理级别不写入 `--task`；目标环境和失败续派按 `$bb-model-routing` 的规则处理。向用户报告线程 ID、实际选择和状态；通过 BB 完成通知接收结果。创建线程不等于审查完成。

仅当用户同时指定 `$frontend-performance 审查` 时，才将其 Reviewer 一节作为专项标准附到 `--task`。缺少该技能时说明缺口，继续通用审查。

## 核实与收尾

写作线程逐条核实发现，阅读相关代码与必要的依赖契约。默认报告结论和依据。用户要求修复时，只处理核实过的范围内缺陷并验证。用户要求复审时，沿用同一标识审查新增差异。

最终报告列出审查范围、线程 ID、验证结果，以及发现的处理结果。每个审查线程处理完后归档：

```bash
bb thread archive <线程ID>
```

归档后仍可用 `bb thread show <线程ID>` 回看单次审查记录，用 `bb-dispatch --history-summary` 查看跨线程统计。
