---
name: review-plan
description: 手动调用 $review-plan，从执行者和设计者两个视角审查方案的清晰度、合理性与可维护性。
disable-model-invocation: true
triggers: [user]
# 用 bb thread show <线程ID> 回看审查，用 bb-dispatch --history-summary 查看派发统计。派发记录不含逐条意见的采纳情况。
---
**必要输入**：

1. plan 文档，或者会话内已经形成了一个 plan
2. 用户的原始需求（从当前上下文中获取，或者通过 BB 查询会话后获取）

使用 `$bb-model-routing`，按照路数执行，派发 `simple`

**第一路：执行者视角**。方案方向是否足够清晰，决策是否明确，你来执行的话，有没有方向性模糊的地方。

**第二路：设计者视角**。方案能否解决用户原始需求，方案有没有不合理的地方，可能存在更小复杂度且适合长期维护的方案


每次调用只审查一轮，汇报后结束。用户确认修改不代表授权再次审查。
