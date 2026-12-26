---
name: skill-manifest-sync
description: 按 config/skill-symlinks.yaml 清单把本机 user-scope skill 软链收敛到仓库推荐状态；需要用户显式调用 $skill-manifest-sync。
disable-model-invocation: true
triggers:
  - user
---

# Skill Manifest Sync

这是流程类 Skill，默认仅在用户显式调用 `$skill-manifest-sync` 时运行。

按 `config/skill-symlinks.yaml` 创建或修复全局链接，移除指定来源已退役的链接。每份 checkout 启用一次 `git config core.hooksPath .githooks`，之后拉取更新时自动执行非交互 apply，普通多余链接只提示。新机首次安装见[跨机配置](../../docs/recommended-global-skills.md)。

与 `harness-config-sync` 的边界：那个 skill 管多宿主之间的 prompt/skills 收敛（事实源 ↔ 各宿主入口）；本 skill 只管「本仓库清单 → user-scope（`~/.agents/skills`）」这一层软链，两者互补不重叠。

## Skill Path（set once）

```bash
export AUTOREVIEW_SYNC="<skill-manifest-sync-skill>/scripts/sync_skill_symlinks.py"
```

由宿主加载 `$skill-manifest-sync` 后解析 `<skill-manifest-sync-skill>`；不要从 project/user scope 或源码 checkout 猜本 Skill 的安装位置。`$AGENTS_HOME` 环境变量仍可整体替换此脚本所管理的 user-scope 根目录（默认 `~/.agents`）。

## 用法

```bash
# 预览本机与清单的差异，不改任何东西；有漂移时退出码 1
python3 "$AUTOREVIEW_SYNC" --mode check

# 执行同步；删除候选逐个交互提示（d 删除 / k 保留并加白名单 / n 跳过）
python3 "$AUTOREVIEW_SYNC" --mode apply

# 非交互（CI、脚本）：删除候选直接删除
python3 "$AUTOREVIEW_SYNC" --mode apply --yes

# 新增本仓库 skill 后登记清单（在 common-skills/ 和 dev-skills/ 中按名称匹配唯一的 SKILL.md）
python3 "$AUTOREVIEW_SYNC" --mode register --skill my-skill --note "一句话用途"

# 登记外部项目 skill：项目须已在清单 sources 声明（缺省自动补一条）
python3 "$AUTOREVIEW_SYNC" --mode register --source mattpocock-skills --skill handoff --note "一句话用途"

# 删除/重命名 skill 后清理清单
python3 "$AUTOREVIEW_SYNC" --mode remove --skill my-skill
```

依赖 PyYAML（`pip install pyyaml`）；缺失时脚本以退出码 2 给出安装提示。

POSIX 上，默认清单的同步也检查或安装本仓库放在 PATH 上的命令（脚本里的 `CLI_COMMANDS`）：
`~/.local/bin/bb-dispatch` 与 `~/.local/bin/bb-quota-cooldown`。仅处理命令入口时，在
`--mode check` 或 `--mode apply` 后加 `--bb-dispatch-only`，跳过技能软链同步（只装 `bb-dispatch`）。

## 外部项目来源

Matt 技能优先软链到 `hxy91819/skills` fork 的本地 `mattpocock-skills` 目录。安装或更新时按[跨机配置](../../docs/recommended-global-skills.md#三同步与校验方式)核对 `origin`，从 fork 的 `main` 快进更新。仅检查或同步软链时不拉取仓库。`mattpocock/skills` 只用于明确要求的上游同步。

清单 `sources:` 声明项目名（如 `mattpocock-skills`），条目用 `source: <项目名>` 指向它，绝不写机器绝对路径。外部项目里的 skill 约定位于 `skills/<bucket>/<name>` 且含 `SKILL.md`，脚本自动定位；同名出现在多个 bucket 视为歧义，保守失败。项目根按序解析：

1. `$SKILL_SOURCE_<NAME>_DIR`（项目名大写、`-` 转 `_`，如 `SKILL_SOURCE_MATTPOCOCK_SKILLS_DIR`）
2. `$SKILL_SOURCES_DIR/<项目名>`
3. 本仓库 checkout 的同级目录 `<项目名>`

解析不到时相关条目按 `stale` 报告，不自动 clone。其他电脑只需把外部项目 clone 到本仓库同级目录（或设置上述环境变量）即可复现同一套配置。

## 报告类型

| 类型     | 含义                                                     | apply 行为                     |
| -------- | -------------------------------------------------------- | ------------------------------ |
| `ok`     | 软链与清单一致                                           | 无                             |
| `create` | 清单要求但本机缺失                                       | 创建软链                       |
| `fix`    | 软链指向来源内错误位置或明确退役的同名旧来源                     | 修复为清单目标                 |
| `retire` | 直接指向指定来源下已退役的同名入口 | 自动移除软链 |
| `extra`  | 指向受管来源但不在清单里的普通软链                             | 交互提示删除；`k` 写入白名单   |
| `conflict` | 目标位置被真实目录或指向其他仓库的同名链接占用         | 不动，报告后由用户手动裁决     |
| `stale`  | 清单条目指向不存在的 skill 目录，或来源项目解析不到       | 不动，报告后用 `--mode remove` 或补目录/clone 项目 |

退出码：`0` 已收敛；`1` 存在漂移或未解决的 conflict/stale；`2` 用法或环境错误。

## 白名单与保守边界

- 白名单默认在 `~/.agents/skill-sync-whitelist.yaml`，属于本机环境偏好，**不提交 Git**；条目含 name、reason、recorded_at。
- 脚本只管理「指向本仓库 checkout 或任一已声明来源项目 checkout」的软链：绝不删除真实目录，绝不覆盖指向其他仓库的同名链接（例如 user-scope 的 `article-polish` 指向另一个工作区时，本 skill 不碰它）。
- 删除候选被用户选择保留（k）后写入白名单，后续 check/apply 不再提示；要撤销时直接编辑白名单文件。

## 维护约定

`remove` 只取消推荐。要跨机器退役外部入口，将名称写入对应来源的 `retired` 列表。同步时只匹配直接指向该来源 `skills/<bucket>/<同名>` 的链接，优先于普通多余链接的本机白名单。

新增、删除或重命名 `common-skills/` 或 `dev-skills/` 下的全局 skill 时，按仓库 `AGENTS.md` 的「Skill 清单维护」规则同步更新 `config/skill-symlinks.yaml`（优先用本 skill 的 register/remove 模式），并在提交前跑一次 `--mode check`。
