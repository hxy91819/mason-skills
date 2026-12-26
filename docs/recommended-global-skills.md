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
| 2 | `distill` | 复盘当前或指定会话，提炼领域知识与架构取舍，识别待确认决策和流程改进 | 显式调用 (`$distill`) |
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

---

## 三、同步与校验方式

### 在另一台机器上启用

需要 Git、Python 3 和 PyYAML。Matt 技能优先使用 [Mason 的 fork](https://github.com/hxy91819/skills) 和清单软链，以保留项目阶段引导和工单系统定制。新机器从同一父目录克隆两个仓库。

```bash
git clone https://github.com/hxy91819/mason-skills.git
git clone https://github.com/hxy91819/skills.git mattpocock-skills
cd mason-skills
```

如果同级目录已用于 Matt 原仓库，保留该仓库，另行克隆 fork。把 `SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR` 设为 fork 的根目录，确保运行 Git 的环境也能读到它。已有软链若指向其他来源，先核对 `check` 报告的冲突，保留其他项目和真实目录。脚本不会自动克隆、修改远端或覆盖其他来源的链接。

在每份 `mason-skills` checkout 中执行一次以下命令。已有旧配置的机器先拉取最新版本。

```bash
git config core.hooksPath .githooks
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode apply
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode check
```

之后 `git pull` 通过合并或变基更新 `mason-skills` 时，钩子会自动同步到 `~/.agents/skills`。宿主共用这个目录时会读到相同的技能，其他宿主的接入方式见 [harness-config-sync](../common-skills/harness-config-sync/SKILL.md)。

### 更新 Matt 技能

在 `mason-skills` 根目录按清单的路径优先级定位 fork。先检查 `origin` 属于 `hxy91819/skills`、当前分支是 `main` 且工作区干净。

```bash
matt="${SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR:-${SKILL_SOURCES_DIR:-..}/mattpocock-skills}"
git -C "$matt" remote get-url origin
git -C "$matt" status --short --branch
```

确认后更新 fork。既有软链直接读取最新内容。路径或技能目录发生变化时重新运行 `apply`，再用 `check` 核对。

```bash
git -C "$matt" pull --ff-only --no-autostash origin main
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode check
```

拉取 `mason-skills` 只会同步链接。Matt 原仓库 `mattpocock/skills` 作为 `upstream`，只在明确要同步上游改动时使用。日常从 fork 的 `origin/main` 更新。

### 开发工作流

- 手动调用 `dev-skills/` 下的 `to-plan`、`review-plan`、`implement` 和 `review-code`。软链直接指向各技能目录，正文随仓库更新。
- 保留 Matt 的 `grill-me`、`grill-with-docs`、`grilling` 和 `domain-modeling`。
- 已安装的 Matt 版 `implement` 切换到本仓库版本。Matt 的 `to-spec`、`to-tickets`、`implement-spec` 和 `code-review` 从全局移除。只处理直接指向已配置 Matt 仓库下 `skills/<分类>/<同名技能>` 的链接，保留源码、真实目录和其他来源的同名链接。

### 维护清单

- 在 `common-skills/` 或 `dev-skills/` 中新增全局技能时，运行 `python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode register --skill <name> --note "..."`。
- `--mode remove --skill <name>` 只取消推荐。要让其他机器同步卸下某个外部来源的旧入口，把名称写入清单对应的 `sources[].retired`。如果有同名替代，在 `skills` 中登记新来源。明确退役的入口即使曾在本机白名单中也会迁移。
- 普通多余链接在拉取时只提示。手动 `apply` 时可选 `k` 保留并加入本机白名单，选 `n` 仅跳过本次。遇到 `conflict` 时核对同名占用，遇到 `stale` 时核对来源仓库及技能路径。
