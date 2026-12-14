# Agent 宿主客制化配置清单

记录各 Agent 宿主（Claude Code、BB、Codex、Pi）里值得客制化的配置项、取值取舍，以及让配置随模型升级自动跟进的做法。本文是参考清单，不是技能入口，也不替代各宿主的官方文档。

只写配置项名与取值原则：不写内网地址、密钥、账号和机器路径；具体模型 ID 只作示例，以各宿主当前的模型目录为准。

状态说明：**已验证**＝在实际环境中确认过；**文档**＝来自宿主自带文档；**待验证**＝只见到配置名或推断，使用前先按“验证方法”实测。

## 一、让配置随模型升级自动跟进的四条原则

1. **用别名，不写死版本。** 凡宿主接受别名（如 `opus`、`sonnet`）的位置优先用别名，新版本发布后无需改配置。写死版本只用于需要可复现的评测或回归。
2. **按“系列”而不是“代次”做策略。** 例如“subagent 一律用 Opus 系列”“简单任务用 Sonnet 系列”，不要把 `…-5-5`、`…-6.2` 这类代次写进策略文字；代次只出现在可被覆盖的取值里。
3. **按模型 ID 建的表会过期。** 如 Pi 的 `modelThinkingLevels`、BB 路由里的模型名：只为确实偏离默认的模型建条目，其余走默认；每次升级后用 `--list-models` 或目录查询核对一遍。
4. **把核对做成命令，不靠记忆。** 文末“升级后核对清单”列出可直接运行的检查，随宿主升级或换模型时跑一次。

## 二、Claude Code

| 配置项 | 作用 | 本机取值 | 建议改进方式 | 状态 |
|---|---|---|---|---|
| `env.CLAUDE_CODE_SUBAGENT_MODEL`（`settings.json`） | 强制所有 subagent 用指定模型，无视调用时传的 `model`；用来禁止 subagent 用高成本模型 | 写死某个 Opus 版本 ID | 已改成别名 `opus`，新版 Opus 发布后自动使用（经自建网关实测，主会话为 Sonnet 时 subagent 解析为当前 Opus）。`fork` 类型 subagent 始终继承主会话模型，不受此变量约束 | 已验证 |
| `model` | 主会话默认模型 | 别名 `opus[1m]`（带长上下文后缀） | 已用别名，换代自动跟进；需要可复现时才写死 ID。默认模型选 Opus 系列 | 已验证 |
| `promptCacheTtl` | Anthropic prompt cache 的 TTL；`1h` 对长会话和多轮工具调用更省 | `1h` | 保持 `1h`。会话间隔长、重复前缀多时收益最大；短会话为主时用默认 5 分钟即可。该项由客户端决定是否随请求发送 `cache_control.ttl`，经第三方网关时网关必须透传，否则不生效 | 配置项存在：已验证；网关透传：**待验证** |
| `subagentPromptCacheTtl`、`ENABLE_PROMPT_CACHING_1H`、`FORCE_PROMPT_CACHING_5M` | 二进制中可见的相关名称，疑似分别控制 subagent 的缓存 TTL、强制开启 1h、强制 5 分钟 | 未设置 | 先不用。要用时在最小会话中设置后抓请求，确认 `cache_control.ttl` 是否变化再收录 | **待验证**（仅见名称） |
| `apiKeyHelper` + `ANTHROPIC_BASE_URL` | 经自建网关取密钥与转发请求 | 指向本地网关 | 密钥只放在 helper 脚本里，不进 `settings.json`；换网关时只改这两项 | 已验证 |
| `autoCompactWindow` | 触发自动压缩的窗口大小 | 约 500k | 随模型上下文变化调整；长上下文模型可放大，换成小窗口模型时记得调小 | 已验证 |
| `permissions.defaultMode`、`skipDangerousModePermissionPrompt`、`sandbox.enabled` | 权限与沙箱模式 | 全权限、关沙箱 | 按所处环境选择；共享机器或生产凭据所在环境不要照抄 | 已验证 |

## 三、BB

| 配置项 | 作用 | 本机取值 | 建议改进方式 | 状态 |
|---|---|---|---|---|
| `provider-claude-code` 的 `subagentsDisabled` | 隐藏 Claude Code 原生 Task 工具，迫使委派走 bb 线程 | `false` | 想让所有委派都走 bb-dispatch（可控模型、可观测）就开启；开启后上面的 `CLAUDE_CODE_SUBAGENT_MODEL` 对该宿主不再起作用 | 已验证 |
| `provider-codex` 的 `subagentsDisabled` | 同上，针对 Codex 原生 multi-agent | `false` | 同上，两个宿主保持一致 | 已验证 |
| `provider-claude-code` 的 `disable1MContext` | 关闭 1M 上下文 | `false` | 1M 窗口计费和缓存行为不同；成本敏感时才关 | 已验证 |
| `provider-codex` 的 `homeBindings` | 绑定独立的 Codex home（例如走另一个网关）；绑定后的 provider 绕过 Account Pooler | 一个自建网关绑定 | 文档里写明“绑定即绕过池”，避免误以为仍享有池的配额路由 | 已验证 |
| `provider-retry` 的 `maximumWait` | 订阅限额触发后最长愿意等待重试的时间 | 6 小时 | 无人值守的长任务可放宽到 24 小时；交互为主保持默认 | 已验证 |
| bb-dispatch 路由配置（`~/.config/bb-dispatch/config.yaml`） | 按难度（simple/medium/complex）把任务分流到不同宿主与模型 | 加权负载均衡 | 只在文档里写**策略**（哪档用哪类模型、权重原则），模型名放本地配置，换代时只改本地文件；每次改动保留带日期的备份 | 已验证 |

## 四、Codex

| 配置项 | 作用 | 本机取值 | 建议改进方式 | 状态 |
|---|---|---|---|---|
| `model`、`model_reasoning_effort` | 直接命令行使用时的默认模型与推理强度 | 某一代旗舰，`xhigh` | 与 bb-dispatch 路由里的模型是两套配置，换代时两处都要核对；推理强度按任务档位设，不要全局拉满 | 已验证 |
| `model_providers.<name>` | 自建网关作为 provider；`auth.command` 取密钥 | responses 协议，密钥由命令提供 | 密钥走命令或环境变量，不写进 `config.toml` | 已验证 |
| `[projects."<path>"]` 的 `trust_level` | 信任的项目目录 | 累积了大量临时目录条目 | 定期清理 `/tmp` 一类临时路径条目 | 已验证 |

## 五、Pi

| 配置项 | 作用 | 本机取值 | 建议改进方式 | 状态 |
|---|---|---|---|---|
| `PI_CACHE_RETENTION=long`（环境变量）；BB 内用 provider-pi 的 `promptCacheRetention` 设置 | 对支持的 provider 启用较长的 prompt cache 保留 | 终端：已在 `~/.bashrc` 导出 `long`。BB：插件设置项已实现（`default`/`long`，默认 `default`），在 fork 分支 `feature/provider-pi-cache-retention`，待聚合构建部署后可用 | 终端里保持环境变量；BB 里部署后把设置选为 `long`，下一个 Pi 会话生效，无需重启。BB 启动 Pi 时只放行白名单环境变量，该插件已把 `PI_CACHE_RETENTION` 加入白名单，选 `default` 时不会覆盖宿主已设的值。实测（抓取请求体）：Anthropic Messages 路由，未设置时 `cache_control` 无 `ttl`（默认 5 分钟），设置后带 `ttl: "1h"`；OpenAI 兼容路由，设置后发 `prompt_cache_key` 与 `prompt_cache_retention: "24h"`，不发 Anthropic 风格 `ttl` | 终端：已验证（请求体）；BB 内：插件测试通过，部署后实测**待验证** |
| models.json `compat.supportsLongCacheRetention` | 声明该 provider 是否支持长缓存；默认按 provider 与 URL 自动检测 | 未显式设置 | Anthropic Messages 路由实测已发出 `ttl: "1h"`，无需显式设置。OpenAI 兼容协议转发 Claude 的路由发的是 OpenAI 风格字段，网关是否转换成 Anthropic 缓存标记需看上游 `cache_read_input_tokens` | 文档；OpenAI 兼容路由转换：**待验证** |
| models.json `compat.sendSessionAffinityHeaders` | 发送会话亲和头，让同一会话落到同一副本以提高缓存命中 | 自建网关路由已开启 | 网关背后有多副本时开启；单副本无意义 | 文档 |
| models.json `compat.forceAdaptiveThinking` | 对要求自适应思考格式的 Claude 路由强制该格式 | 相关路由已开启 | 新一代 Claude 通过自建网关接入时，先看是否需要；官方目录内的模型已内置该元数据，通常不用手设 | 文档 |
| `settings.json` 的 `cacheWarming` | 在运行期间与空闲 30 分钟内保持缓存预热 | 默认 `idle` | 保持默认；仅当预热开销大于收益时改为 `streaming` 或 `off` | 文档 |
| `settings.json` 的 `notices.cacheMisses` | 响应重新计费大量缓存（换模型、空闲过久）时提示 | 默认关 | 建议开启，用来发现缓存失效 | 文档 |
| `defaultProvider`、`defaultModel`、`defaultThinkingLevel` | 默认模型与思考级别 | 一个便宜的快速模型，级别 `max` | 默认模型放便宜快速的一档；换代时先用 `pi --list-models` 核对 ID 仍存在 | 已验证 |
| `modelThinkingLevels` | 按模型 ID 覆盖思考级别 | 少数模型有条目 | 只为偏离默认的模型建条目；模型下线后立即清理条目 | 已验证 |
| `pi update` | 更新 Pi 本体、扩展和**模型目录** | — | 升级核对清单中必跑；模型目录随它刷新，是 Pi 侧“自动跟进新模型”的主要入口 | 文档 |

### Pi 推荐扩展

本机目前没有安装任何 Pi 扩展（`pi list` 为空）。Pi 自带的示例扩展位于其安装目录的 `examples/extensions/`，用 `pi -e <路径>` 加载或放入扩展目录。

| 扩展 | 作用 | 建议 |
|---|---|---|
| `subagent` | 在 Pi 里把任务委派给隔离上下文的 subagent | 推荐。这是 Pi 侧对应 Claude Code 原生 subagent 的能力；委派用的模型仍应遵守“系列不写代次”原则 |
| `permission-gate`、`protected-paths` | 危险命令确认、保护路径 | 仅在共享环境或需要护栏时启用，不作为默认必备 |

第三方 Pi 包不在本文推荐范围内：没有逐个审过的包不写进清单。

## 六、上下文窗口

宿主和网关暴露的窗口上限，常常大于实际值得用的窗口：窗口越满，单轮成本和延迟越高，长上下文后半段的召回也更差。通行做法是**手动把窗口限制在远小于上限的值**，再让自动压缩兜底。

| 模型族 | 窗口取值原则 | 本机现状 | 建议改进方式 |
|---|---|---|---|
| 标称 1M 的模型（Claude、DeepSeek、GLM 等） | 手动限制到约 400k，不论哪家模型 | 已收敛：Claude 的 `autoCompactWindow` 为 400k；Pi 里经 cliproxy 与 magpie 的此类条目均为 400k | 新增此类模型时按 400k 建条目；未写 `contextWindow` 的条目会落到 Pi 的默认小窗口，必须显式写 |
| GPT Sol / Terra 系列 | 500k（Codex 官方目录，6.1 及以后） | Pi 与 Codex 目录均为 500k | 保持。更早的 Sol（6、5.6）官方目录是 272k，别套用。目录另有 `max_context_window`（872k）与有效比例 95%，不要把最大值当默认值 |
| GPT Astra 系列 | 272k（Codex 官方目录，各代一致） | Codex 目录为 272k；Pi 里 `gpt-6.2-astra` 曾误为 500k，已改为 272k | 以 Codex 官方目录为准同步 Pi |
| Grok | 提供 256k 与 500k 两档别名 | 两档均有 | 优先用带 `@500k` 的别名；256k 档只在 500k 档不可用时使用 |
| 其他 1M 模型的自动压缩阈值 | 约 270k | Codex 目录里这类模型的 `auto_compact_token_limit` 多为 270k | 窗口是上限，自动压缩阈值是触发点；触发点更小才能在到达上限前压缩 |

Sol/Terra 500k 与 Astra 272k 已对照 Codex 自带的官方模型目录（`~/.codex/models_cache.json`）核实；其余为本机目录实测。窗口取值随厂商调整，换代时以官方文档为准，先改 Codex 目录，再同步 Pi 的 `models.json`，避免两份目录取值不一致。

## 七、升级后核对清单

模型或宿主升级后依次运行，只读，不改配置：

```bash
# Claude Code：确认 subagent 模型变量与默认模型仍可用
grep -E 'SUBAGENT_MODEL|"model"|promptCacheTtl' ~/.claude/settings.json

# BB：查看各 provider 当前设置与可用模型
bb plugin config provider-claude-code
bb plugin config provider-codex
bb guide providers

# Pi：刷新模型目录并确认默认模型与思考级别条目仍存在
pi update
pi --list-models | head
grep -E 'defaultModel|modelThinkingLevels' ~/.pi/agent/settings.json
pi list
```

核对要点：同一模型在 Pi 与 Codex 目录里的窗口取值是否一致；写死的模型 ID 是否仍在目录里；按模型 ID 建的表里有没有已下线的条目；缓存相关项是否还被网关透传。

## 八、验证方法与已得结果

- **subagent 别名：** 设 `CLAUDE_CODE_SUBAGENT_MODEL=opus`，主会话用 Sonnet，让它派一个 subagent，再看 `claude -p --output-format json` 结果里的 `modelUsage`。已验证：出现 Sonnet 与当前 Opus 两个条目。
- **Pi 缓存字段：** 用 Pi 自带的 `provider-payload` 示例扩展（`pi -p -e <路径>`）把请求体写入 `.pi/provider-payload.log`，比较设置前后 `cache_control.ttl`、`prompt_cache_*` 字段。已验证，见第五节。
- **仍待验证：** 1 小时缓存在上游是否真正命中（空闲超过 5 分钟后再请求，看 `cache_read_input_tokens` 是否仍大于 0）；部署插件后，BB 内的 Pi 请求是否带 `ttl: "1h"`；OpenAI 兼容路由的缓存字段是否被网关转换。
