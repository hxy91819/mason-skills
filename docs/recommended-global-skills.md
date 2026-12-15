# 推荐全局技能规范与清单

本文档规范 `mason-skills` 仓库中允许推荐软链至用户级全局范围（User-Scope：`~/.agents/skills/`）的技能范围及准则。

单一事实源文件为 [`config/skill-symlinks.yaml`](../config/skill-symlinks.yaml)。其他工作区或新环境克隆本仓库后，均依据该清单和规范进行全局收敛，严禁随意将仓库内所有技能全量软链至全局。

user 级 prompt 正文不在此清单范围内：由 [`config/user-agents.md`](../config/user-agents.md) 托管，经 `$harness-config-sync` 软链接入 `~/.agents/AGENTS.md`。

---

## 一、推荐原则与准入标准

只有满足以下标准的技能才被纳入推荐全局清单：

1. **通用跨项目工程能力**：适用于各类代码库和开发任务（如架构规划、审查、测试、Git/Worktree 管理、发布与复盘）。
2. **高频复用与低副作用**：流程清晰，边界明确，不会隐式污染特定语言或业务项目的上下文。
3. **宿主无关性**：能在 Codex、Claude Code、Pi、Kimi Code、Kiro、agy 等各宿主之间稳定工作。

### 不推荐纳入全局的类别及原因

| 类别 | 代表技能 | 不推荐全局原因 | 建议使用方式 |
|---|---|---|---|
| **长链路专项工作流** | `article-workflow/*` 系列 (13 个技能) | 专用于长文写作与出版的分阶段链路，技能众多且高度耦合专项流程，全量软链会造成全局技能列表膨胀和上下文污染。 | 在具体写作项目或特定目录下按需引用。 |
| **特定领域/写作技能** | `article-polish` | 偏向文章精炼与翻译润色，属于特定内容创作场景。 | 按需在写作工作区引用。 |
| **仓库元工具与同步技能** | `skill-authoring-gate`、`skill-manifest-sync` | 属于管理本仓库技能规范与清单同步的元工具，直接使用本地脚本运行即可，无需占用全局 Agent 提示词空间。 | 通过脚本直接调用。 |
| **特定输出格式/外设依赖技能** | `tech-doc-html` | 依赖特定交互设计模版，更适合按需显式加载或项目内配置。 | 项目级按需配置。 |

---

## 二、推荐全局技能清单

完整清单以 [`config/skill-symlinks.yaml`](../config/skill-symlinks.yaml) 为准；下表只对其中核心工程与治理技能作说明，增减一律以清单文件为准，本文不复述清单规模。

| 序号 | 技能名称 | 用途说明 | 默认触发机制 |
|:---:|---|---|---|
| 1 | `anti-ai-slop` | 检查刚改的 diff 或 commit 里的 AI slop 并改到干净 | 显式调用 (`$anti-ai-slop`) |
| 2 | `distill` | 复盘当前会话，蒸馏可沉淀的规则与经验 | 显式调用 (`$distill`) |
| 3 | `harness-config-sync` | 跨 Agent 宿主（Codex/Claude/Pi 等）收敛 prompts 与 skills 布局 | 显式调用 (`$harness-config-sync`) |
| 4 | `large-task-orchestrator` | 用确定性 driver 与按需 Judge 持续推进大型工程计划 | 显式调用 (`$large-task-orchestrator`) |
| 5 | `large-task-planning` | 大型工程任务的双层规划，并为已启动的执行/方向审查流程提供计划契约 | 允许隐式触发（窄下游），也可显式调用 (`$large-task-planning`) |
| 6 | `local-test` | 实际搭建、复用或管理本地联调/项目预览环境 | 允许隐式触发（窄条件） |
| 7 | `open-source-contribution` | 开源贡献与发布前的合规与代码卫生审计 | 允许隐式触发 |
| 8 | `ppt-visual-review` | PPT 布局验收：箭头、留白、同类一致性、字体颜色、对齐与中文排版，循环复审至 clean | 显式调用 (`$ppt-visual-review`) |
| 9 | `preflight` | 开工前凭据、权限、工具与外部依赖轻量探针核查 | 显式调用 (`$preflight`) |
| 10 | `readiness-fix` | 根据本地 readiness 报告修复失败的信号项 | 显式调用 (`$readiness-fix`) |
| 11 | `readiness-report` | 对当前代码库做只读静态 Agent-Readiness 审计，并为已启动的修复流程提供评估契约 | 允许隐式触发（窄下游），也可显式调用 (`$readiness-report`) |
| 12 | `skill-test` | 隔离测试与验证 Skill 自身行为规范 | 显式调用 (`$skill-test`) |
| 13 | `spec-leak-review` | 界面/对外文本中的 Spec / Prompt 泄漏审查 | 显式调用 (`$spec-leak-review`) |
| 14 | `story-direction-review` | Story 完成后的方向偏差与未决假设独立复核 | 显式调用 (`$story-direction-review`) |
| 15 | `submit-pr-mr` | 提交 PR / MR 的标准前置检查与推送流程 | 显式调用 (`$submit-pr-mr`) |
| 16 | `use-worktree` | 在隔离的 Git worktree 中安全开展并发任务 | 显式调用 (`$use-worktree`) |
| 17 | `dev-html-preview` | 将生成的静态 HTML 发布为带认证和有效期的浏览器链接 | 允许隐式触发（窄条件） |
| 18 | `ask-oracle` | 经 BB Oracle 路由取得独立专家技术判断 | 仅手动触发 (`$ask-oracle` 或明确要求 Oracle 咨询) |
| 19 | `prompt-audit` | 审计 prompt、skill、tool 描述与 agent 配置中为旧模型留下的过时指令，输出 file:line 报告与建议 diff（需按 sources 约定提供 `anthropics-skills`） | 显式调用 (`$prompt-audit`) |
| 20 | `ask-gpt-pro` | 直接调查后仍有高影响技术疑点时，经已登录的 ChatGPT 浏览器咨询 GPT Pro | 允许隐式触发（窄条件），也可显式调用 (`$ask-gpt-pro`) |
| 21 | `frontend-performance` | 网页交互性能诊断与验收，提供 Reviewer 检查项 | 卡顿、掉帧、内存增长或相关前端变更审查时自动发现，也可用 `$frontend-performance` |
| 22 | `autoreview` | 交付前独立审查 | 按既有交付条件自动触发，也可用 `$autoreview` |

---

## 三、同步与校验方式

### 1. 检查当前环境是否与推荐清单一致
```bash
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode check
```
- 若完全收敛，退出码为 `0` 并报告实际匹配的 `summary: ok=...` 计数。
- 若存在漂移或多余/缺失软链，会明确列出漂移项并返回非零退出码。

### 2. 执行收敛同步
```bash
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode apply --yes
```
该命令会自动创建缺失的推荐软链，并删除未列入本机白名单的多余软链。先跑 `--mode check` 核对待删项；要保留某条本机软链，用不带 `--yes` 的交互式 apply 选 `k` 写入白名单。

### 3. 清单变更维护规范
若后续确实需要新增或移除推荐全局的技能，必须严格遵循仓库 `AGENTS.md`：
- 新增推荐全局技能：`python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode register --skill <name> --note "..."`
- 移除推荐全局技能：`python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode remove --skill <name>`
- 同步更新本文档：仅在准入标准或代表技能说明变化时；清单本身以 `config/skill-symlinks.yaml` 为准，不在本文复述。
