# mason-skills

A collection of [Cursor Agent Skills](https://docs.cursor.com/context/skills) shared for the tech community.

Skills are reusable instruction sets that teach AI agents how to perform specialized workflows — code review, documentation, automation, and more.

## What's inside

可移植的 BB 配额与 ACP 入口插件见 [tools/bb-account-limits](tools/bb-account-limits/README.md)，包含目标环境配置、安装与回退说明。

General skills live under `common-skills/`. The manual development workflow in [dev-skills/](dev-skills/) includes [to-plan](dev-skills/to-plan/SKILL.md), [review-plan](dev-skills/review-plan/SKILL.md), [implement](dev-skills/implement/SKILL.md) and [review-code](dev-skills/review-code/SKILL.md). Each skill is a directory with a required `SKILL.md` file. Retired skills stay under `archive/` and are not globally linked.

```
common-skills/
├── anti-ai-slop/
│   └── SKILL.md
├── ask-oracle/
│   └── SKILL.md
├── article-polish/
│   └── SKILL.md
├── article-workflow/
│   ├── README.md
│   ├── brief/
│   │   └── SKILL.md
│   ├── clean-sources/
│   │   └── SKILL.md
│   ├── section-review/
│   │   └── SKILL.md
│   ├── evidence-pool/
│   │   └── SKILL.md
│   ├── ai-edit-pass/
│   │   └── SKILL.md
│   ├── global-review/
│   │   └── SKILL.md
│   ├── main-draft/
│   │   └── SKILL.md
│   ├── visual-plan/
│   │   └── SKILL.md
│   ├── style-bible/
│   │   └── SKILL.md
│   ├── polish/
│   │   └── SKILL.md
│   ├── final-review/
│   │   └── SKILL.md
│   ├── publish/
│   │   └── SKILL.md
│   └── skill-maker/
│       └── SKILL.md
├── codebase-tidy/              # Post-burst architecture tidy ($codebase-tidy)
│   ├── SKILL.md
│   └── agents/
├── distill/
│   └── SKILL.md
├── doc-diff-html/              # Word-style single-file HTML document diff with sidebar comments ($doc-diff-html)
│   ├── SKILL.md
│   ├── agents/
│   ├── assets/
│   └── scripts/
├── large-task-planning/
│   ├── SKILL.md
│   ├── agents/
│   ├── references/
│   └── scripts/
├── large-task-orchestrator/
│   ├── SKILL.md
│   ├── agents/
│   └── scripts/
├── open-source-contribution/
│   └── SKILL.md
├── open-source-fork-maintenance/
│   ├── SKILL.md
│   ├── agents/
│   ├── assets/                # fork-aggregate script and project templates
│   └── tests/
├── safe-refactor/              # Evidence-gated behavior-preserving refactor ($safe-refactor)
│   ├── SKILL.md
│   ├── agents/
│   ├── references/            # Impact / baseline / verify phases, shared protocol
│   ├── assets/                # Work item, policy and verification templates
│   ├── scripts/               # refactor_guard.py evidence gate
│   ├── examples/              # Runnable SQLite N+1 demo
│   └── tests/
├── agent-rules-govern/        # Rule inventory, executable checks and context evaluation
├── agent-rules-review/        # Adversarial review of rule migrations
├── skill-diff/                # Annotated side-by-side Skill and prompt changes ($skill-diff)
├── test-audit/                # Test authoring gate and proof audit ($test-audit, adapted from OpenClaw)
│   ├── SKILL.md
│   ├── CAMPAIGN.md
│   ├── LICENSE
│   ├── agents/
│   └── references/
├── story-direction-review/
│   ├── SKILL.md
│   └── agents/
└── tech-doc-html/
    ├── SKILL.md
    ├── references/       # Design system, component templates, security rules
    ├── scripts/          # Validation helpers
    └── assets/           # Example output
```

```
archive/
└── mermaid-lint/              # archived; not globally linked
    ├── SKILL.md
    ├── validate-mermaid.py
    └── mermaid-worker.mjs
```

See [common-skills/README.md](common-skills/README.md) for authoring guidelines.

制作复盘与设计记录见 [docs/README.md](docs/README.md)，包括 [PPT 制作经验](docs/ppt-making-lessons.md)。

Repository tooling includes the [shared-worktree Git stash guard](tools/git-shared-worktree-guard/README.md),
which prevents state-changing stash operations and autostash.

`config/` holds the facts for reproducing a user-scope setup on a new machine:
[`skill-symlinks.yaml`](config/skill-symlinks.yaml) is the recommended global-skills manifest
(applied by `$skill-manifest-sync`), and [`user-agents.md`](config/user-agents.md) is the shared
user-scope `AGENTS.md`, linked to `~/.agents/AGENTS.md` by `$harness-config-sync`.
On Windows the manifest script falls back to NTFS junctions when symbolic-link privilege is
missing, and file-level prompt links are created with `mklink` (admin or Developer Mode).

## Usage

### Cursor IDE

1. Clone this repository or copy the skill directory you need.
2. Place skills in one of these locations:
   - **Personal** — `~/.cursor/skills/<skill-name>/` (available across all projects)
   - **Project** — `.cursor/skills/<skill-name>/` (shared with the repository)
3. Cursor discovers skills automatically from the `SKILL.md` frontmatter.

For the `article-workflow` group, copy the entire directory:
```
~/.cursor/skills/article-workflow/
```

### Other agents

Skills are plain markdown. You can adapt the instructions for other AI coding tools that support custom system prompts or skill files.

### Reuse the global setup on another machine

Install Python 3 and PyYAML. Use [Mason's fork of Matt's skills](https://github.com/hxy91819/skills)
for the project-stage prompts and tracker integrations. From the `mason-skills` root,
clone it once into a sibling directory. The manifest links the selected skills directly
from that checkout.

```bash
git clone https://github.com/hxy91819/skills.git ../mattpocock-skills
```

For an existing checkout, verify that `origin` points to `hxy91819/skills` and
update it with `git -C ../mattpocock-skills pull --ff-only --no-autostash origin main`
on `main`. For another location, set `SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR` in
the environment that runs Git. Then enable the hooks and verify the links.

```bash
git config core.hooksPath .githooks
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode apply
python3 common-skills/skill-manifest-sync/scripts/sync_skill_symlinks.py --mode check
```

Pull the fork separately to update Matt's skills. When a pull updates
`mason-skills` by merge or rebase, Git applies the
[manifest](config/skill-symlinks.yaml) to `~/.agents/skills`. The four manual
[development skills](dev-skills/) include the replacement for Matt's `implement`.
The hooks remove only explicitly retired links from their named source. They
report other extra links and leave them in place.
See the [setup and migration guide](docs/recommended-global-skills.md) for details.

On POSIX, the default manifest sync also links this repository's commands into
`~/.local/bin`: `bb-dispatch` and `bb-quota-cooldown`. Use
`--mode apply --bb-dispatch-only` to install just `bb-dispatch`. If the shell omits
that directory from `PATH`, invoke a command with
`PATH="$HOME/.local/bin:$PATH" <command> --help`.

## Available skills

### Project-scoped groups

| Group | Skill | Tags | Use |
|-------|-------|------|-----|
| Open-source | `open-source-fork-maintenance` | `fork-maintenance`, `non-maintainer`, `local-aggregate` | Set up or migrate a public fork to independent branches on the upstream stable tag, aggregated by a rebuilt merge. |

| Skill | Description |
|-------|-------------|
| [anti-ai-slop](common-skills/anti-ai-slop/) | Reviews the current diff or latest commit for AI slop in code and docs, then deletes it. |
| [ask-oracle](common-skills/ask-oracle/) | Investigates a focused high-impact question, dispatches the configured BB Oracle, and returns its independent technical judgment. |
| [article-polish](common-skills/article-polish/) | Article polishing with quick / normal / refined modes. Derivative work based on [baoyu-translate](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-translate). |
| [article-workflow](common-skills/article-workflow/) | A phased article optimization workflow with 13 skills — from brief generation through final publication. See [workflow README](common-skills/article-workflow/README.md) for phase order and usage. |
| [codebase-tidy](common-skills/codebase-tidy/) | Tidies a project after a burst of (often agent-driven) feature work: inventories drift against the architecture intent, locks regressions with boundary-level tests, refactors in small smoke-verified steps, and turns lessons into enforceable repository rules in a separate PR. Explicit invocation only. |
| [distill](common-skills/distill/) | Reviews one session or a bounded periodic cross-session window for evidence-backed harness and project-knowledge improvements, explicitly auditing repository Skills and AGENTS.md instructions for design and usability problems. |
| [doc-diff-html](common-skills/doc-diff-html/) | Renders document or text revision proposals as a Word-style single-file HTML sheet (full original text with inline/block red-green diff, fixed right comment sidebar, markup/final/original modes, and one-click Markdown copy). Explicit invocation only. |
| [frontend-performance](common-skills/frontend-performance/) | Use `$frontend-performance` to diagnose slow web interactions and verify fixes on the deployed build. Request a code review explicitly with `$frontend-performance 审查`. |
| [human-review](common-skills/human-review/) | Use `$human-review <PR or MR URL>` for a design-first review that challenges the need and complexity, then checks repository docs, domain ownership, compatibility, test evidence and rollout risk. Changes nothing without confirmation. Explicit invocation only. |
| [large-task-planning](common-skills/large-task-planning/) | Compiles a large engineering goal into reader-friendly SPEC/STATUS views and a JSON execution plan; also supplies its contract and CLI to active orchestration flows. |
| [large-task-orchestrator](common-skills/large-task-orchestrator/) | 用带 pid 锁的后台确定性 driver 经 BB（`bb-model-routing`）派发 Worker / Validator，并仅在异常时派 Judge 执行计划；按计划隔离状态，支持并行。仅显式调用。 |
| [readiness-report](common-skills/readiness-report/) | Read-only Agent-Readiness audit with a local JSON report; also supplies evaluation contracts to an active `readiness-fix` flow. |
| [readiness-fix](common-skills/readiness-fix/) | Fixes failing signals from the latest local readiness report; asks whether to generate a report first when none exists. Adapted from Factory Droid's built-in `/readiness-fix` with remote report access removed. Explicit invocation only. |
| [open-source-contribution](common-skills/open-source-contribution/) | Open-source contribution hygiene: identity verification, privacy scanning, Git history cleanup, installer hardening, and safe push/PR validation. |
| [open-source-fork-maintenance](common-skills/open-source-fork-maintenance/) | Shared fork maintenance: independent feature/fix branches on the stable tag, `.fork/branches`, and a rerere-backed merge aggregate. Explicit invocation only; projects keep their own copy of the rules and script. |
| [prototype-alignment-review](common-skills/prototype-alignment-review/) | 手动调用 `$prototype-alignment-review`，按十个固定维度（输入方式、候选来源、默认值、校验、条件显示、动作后导向、列表、空状态、可见范围、错误定位）逐页比对已确认原型与正式实现，按使用情境分级，产出带两边行号与并排截图的可派发差异清单；只产清单不改代码。 |
| [ppt-visual-review](common-skills/ppt-visual-review/) | Layout-focused slide review: arrows, whitespace, same-type consistency, global font/color, alignment and CJK typography checks. Dispatches a simple-difficulty reviewer thread via bb-model-routing, then loops review → fix → re-review until clean, then delivers a whole-deck before/after HTML report. Explicit invocation only; honors read-only requests. |
| [reader-led-design](common-skills/reader-led-design/) | 以读者任务设计页面与文件，保留构图、视觉系统、自检与品牌技能参考；项目指定 token 与主题来源。 |
| [review-html-report](common-skills/review-html-report/) | Renders existing review records as a self-contained HTML report as collapsible finding cards, each with one before/after comparison. Shared output for PPT and spec-leak reviews; does not start a review. |
| [secure-release](common-skills/secure-release/) | Integrates fail-closed release pipelines using a versioned CI kit; npm is the first implemented adapter. |
| [agent-rules-govern](common-skills/agent-rules-govern/) | 显式调用 `$agent-rules-govern`，把可判定的要求迁入代码并按任务评估指令价值，保留必要的决策依据。 |
| [agent-rules-review](common-skills/agent-rules-review/) | 显式调用 `$agent-rules-review`，独立核对规则删减和迁移，找出遗漏的业务约束与自动检查的误判。 |
| [skill-diff](common-skills/skill-diff/) | 手动调用 `$skill-diff`，按文件顺序对照 Skill 或提示词的多个版本。离线 HTML 标出逐词差异、行号和修改理由，支持切换基线、筛选待讨论项、导出补丁和目标全文。 |
| [test-audit](common-skills/test-audit/) | Gates new tests and audits existing ones: per-declaration retain/fix/consolidate/delete ledger with evidence, junk-pattern checklist, retention bar, and a whole-subsystem campaign mode. Adapted from [OpenClaw's test-audit](https://github.com/openclaw/openclaw/tree/main/.agents/skills/test-audit) (MIT, Copyright OpenClaw Foundation). Explicit invocation only. |
| [spec-leak-review](common-skills/spec-leak-review/) | Reviews and fixes leaked production instructions in websites, slides, and text, revalidates changes, and delivers HTML. Explicit invocation only; honors read-only and text-only requests. |
| [submitting-github-issues-with-images](common-skills/submitting-github-issues-with-images/) | Uploads local screenshots, videos, or diagnostic attachments as GitHub Release Assets, embeds them in issues, PR bodies, or comments, and verifies the published result by reading it back online. Explicit invocation only, with a stated exception for authorized caller workflows. |
| [story-direction-review](common-skills/story-direction-review/) | Reviews a completed Story for direction drift, invalidated assumptions, coverage gaps, and necessary plan changes. Explicit invocation only. |
| [tech-doc-html](common-skills/tech-doc-html/) | Interactive single-file HTML from technical design docs. Original skill design; visual style inspired by [html-effectiveness](https://github.com/ThariqS/html-effectiveness). |

### ask-oracle

A manually invoked skill that investigates a focused technical question, then uses
the `bb-model-routing` oracle route to obtain and return an independent expert judgment. Invoke it
with `$ask-oracle` or an explicit request for Oracle consultation; it does not trigger automatically.

### article-polish

Polishes and improves writing with three modes (quick / normal / refined). Supports style presets, audience tuning, long-document chunking, and persistent preferences via `EXTEND.md`.

### article-workflow

A phased article optimization workflow. Each skill handles one phase — from brief generation through final publication. Skills are designed to be used in sequence, but each can also be invoked independently. See the [workflow README](common-skills/article-workflow/README.md) for details.

**Recommended order:**

| Phase | Skill | Purpose |
|-------|-------|---------|
| 0 | `article-workflow-brief` | Generate an editorial brief |
| 0.5 | `article-workflow-clean-sources` | Clean oral draft transcription errors |
| 1 | `article-workflow-section-review` | Section-by-section narrative review |
| 2 | `article-workflow-evidence-pool` | Fact-checking and material pool |
| 3 | *(Author self-read and direct editing)* | Author directly edits `.article-workflow/00-cleaned-sources/` |
| 3.5 | `article-workflow-ai-edit-pass` | AI-assisted editing based on confirmed decisions |
| 4 | `article-workflow-global-review` | Whole-article coherence review |
| 4.5 | `article-workflow-main-draft` | Integrate sections into a continuous draft |
| 4.6 | `article-workflow-visual-plan` | Illustration and visual aid planning |
| 5.0 | `article-workflow-style-bible` | Extract a style bible |
| 5 | `article-workflow-polish` | Multi-round polishing |
| 6 | `article-workflow-final-review` | Final review and reader testing |
| 8 | `article-workflow-publish` | Sync to publishing channels |

The `article-workflow-skill-maker` is a meta skill for turning a manually executed phase into a reusable workflow skill.

### distill

Replays the current session as a harness and project-knowledge retrospective. It treats
explicit user corrections as high-authority belief changes, separates their intended scope
from recurrence and impact, and ignores ordinary errors unless investigation produced a
verified reusable conclusion. It reviews only the session it runs in: a pattern that spans
sessions surfaces when an existing rule or Skill failed to prevent it again.

Before adding guidance, it explicitly audits the applicable `AGENTS.md` chain and the
repository's Skill catalog as harness surfaces. It checks ownership and coverage,
invocation policy, reachability, usability, coherence, and observed effectiveness, while
also pruning stale, duplicate, conflicting, or misplaced rules and project documentation.
It creates no learning ledger or recurring report, and routes only the confirmed durable
result to its authoritative source. It presents up to eight changes or questions per
message as a category-based frontier, with no total cap on candidates or rounds, then
applies the confirmed set behind one approval gate.

### large-task-planning

Compiles engineering work that exceeds one context into two audience-specific layers.
`SPEC.md` and `STATUS.md` help people understand the intended outcome and judge progress;
`agent/plan.json` and `agent/stories/*.json` are the validated source of truth for intent,
state, dependencies, context, and handoff. The Markdown views are generated around human
questions instead of mirroring internal Story fields.

执行端 `large-task-orchestrator` 是确定性 driver：它先查询计划状态，未运行时以后台 `start` 启动，并按
`(仓库, 计划)` 隔离 pid、状态和日志；它经 `bb-model-routing` 派 fresh Worker 和廉价 Validator，在 Worker
异常、验证失败、越界或报告不可解析时才派一次性的 strong Judge。计划文件、Git checkpoint、driver jsonl 和
BB 线程记录让会话可替换、长时执行可恢复。两项 Skill 共享
[核心设计](common-skills/large-task-planning/references/large-task-system-design.md)，v2 令牌登录示例在
[`docs/largeplan-example/`](docs/largeplan-example/)。

### open-source-contribution

Standardizes open-source contribution cleanup and release checks for coding
agents: scan file content and Git metadata, verify commit author name and email
against the approved GitHub account, remove local paths and private identities,
harden installers, preserve streaming behavior in local proxies, run
gitleaks/pre-commit/tests, and verify
history rewrites before pushing. Ships `scripts/check_identity.py` (Python
stdlib only; needs `git`, `gh` optional) that verifies repository-local Git
identity and every commit author/committer against the approved GitHub account.

### secure-release

Routes release migrations from repository discovery into a cross-language
protocol and a CI-independent, versioned vendored kit. The shared core verifies
stable source identity, committed changelog notes, an exact artifact set, and
SHA-256 handoff. Kit v1 implements npm packaging, OIDC publication commands,
and clean-install registry smoke; PyPI, Cargo, Go/GitHub binaries, and
containers remain explicit adapter design targets rather than claimed support.

### readiness-report

A read-only Agent-Readiness audit ported from Factory Droid's built-in `/readiness-report`
slash command, with the remote (Factory cloud) reporting removed. It statically inspects
the repository against a catalog of 85 signals across 12 categories (style & validation,
build system, testing, documentation, dev environment, observability, security, delivery,
code health, task discovery, product & experimentation), scores the repo on a 1–5 level,
and stores the report locally under the XDG cache — never on any remote endpoint.

### readiness-fix

The remediation counterpart ported from Factory Droid's built-in `/readiness-fix`, with
remote report access removed. It reads the latest **local** readiness report (from
`readiness-report`), lists the failing signals, and fixes them one at a time: named
signals are matched by criterion ID, name, or meaning and fixed in sequence; otherwise
the user picks a category, then a single signal. With no local report it asks whether to
generate one first or fix directly. Ships `scripts/pick_failing.py` to extract the
failing signals from the local report (no network access anywhere).

### story-direction-review

Performs a read-only, big-picture review after a Story is complete. It distinguishes
direction drift and invalidated planning assumptions from ordinary code-review findings,
then returns one decision: continue, patch the handoff, insert a Story, or replan. It is
manually invoked and changes no files unless the user separately requests it.

### tech-doc-html

An **original Cursor skill** that converts technical specs into interactive HTML visualizations. The agent picks components per section (Mermaid diagrams, SVG sliders, comparison tables, risk matrices), runs Mermaid security checks and Playwright QA, and applies a visual style inspired by [html-effectiveness](https://github.com/ThariqS/html-effectiveness).

**Triggers:** generate technical design HTML, architecture diagram pages, interactive RFC visualizations.

**Includes:** design system reference, component pattern library, example output, security validation scripts.

## Contributing

This is a personal skills collection. Feel free to fork, adapt, and use the skills under the [MIT License](LICENSE).

If you find a bug or have a suggestion, open an issue or pull request.

## License

This repository is released under the [MIT License](LICENSE).

## Attributions

### [article-polish](common-skills/article-polish/)

Derivative work based on [baoyu-translate](https://github.com/JimLiu/baoyu-skills/tree/main/skills/baoyu-translate) from [baoyu-skills](https://github.com/JimLiu/baoyu-skills) (MIT, Copyright Jim Liu). Repurposes the workflow for writing improvement. Independent project.

### [article-workflow](common-skills/article-workflow/)

Original skill designs for a phased article optimization workflow. Each skill covers one phase — from brief generation through publication. The visual planning phase references a generic `article-illustrator` skill for prompt construction rules.

### [large-task-planning](common-skills/large-task-planning/)

Original long-running task system. The v2 design selectively adapts the decision-fog,
tracer-bullet, and observable-test-seam ideas from
[Matt Pocock's skills](https://github.com/mattpocock/skills) (MIT, Copyright Matt Pocock)
without vendoring or requiring that package at runtime. Story closeout is completion
validation by an independent validator thread, not two-axis code review. See the
[pinned upstream provenance](common-skills/large-task-planning/references/large-task-system-design.md#上游借鉴与版本回溯) for the exact
source commit and design mapping.

### [story-direction-review](common-skills/story-direction-review/)

Original skill design for independent, big-picture review of completed engineering Stories.

### [tech-doc-html](common-skills/tech-doc-html/)

Original Cursor skill design. Visual style inspired by [html-effectiveness](https://github.com/ThariqS/html-effectiveness) (Apache-2.0, Copyright Anthropic PBC). Style patterns used in `references/design_system.md` and `references/component_patterns.md`. [Full Apache-2.0 text](licenses/APACHE-2.0.txt).
