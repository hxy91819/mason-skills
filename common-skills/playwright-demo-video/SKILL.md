---
name: playwright-demo-video
description: Playwright 演示视频录制流水线：虚拟光标与点击波纹、可视化上传、自动裁剪等待、TTS 旁白字幕与双端手机框合成。用户明确要求录制演示或验收视频（如「录个视频给我看效果」「录一段前后对比视频」）时使用。只要截图、GIF、e2e 失败录屏或 trace 排错时不触发。
---

# Playwright 验收与演示视频录制

用确定性 Playwright 脚本录制真实系统操作，配合虚拟光标、TTS 配音、样式化字幕与 ffmpeg 自动剪辑，产出适合发版前视觉验收或客户演示的 16:9 HD MP4。

核心分工：**大模型负责编写分镜与脚本，Playwright 负责确定性点击与录屏**（零推理等待、可重复出片）。

## 1. 建立或复用录制工程，准备工具链

默认将每支演示保存在目标项目的 `.local/playwright-demo-video/<演示名>/`（下文称 `<work>`），本地留存，不提交业务仓库。收到修改意见时，先按上次交付路径或演示名找到原工程，复用已有脚本和素材。

- **保留可编辑源文件**：保存实际运行的 `record.mjs`、分镜与配置、所需素材和自定义辅助代码。按稳定的镜头 ID 组织操作，把标题、旁白等可调内容集中在分镜配置中，方便单独修改。
- **保留合成输入**：将原始 `.webm` 和最终 `timeline.json` 留在工程内。用简短的 `README.md` 记录实际工作目录、依赖、录制与合成命令、环境变量名和测试数据准备方式。虚拟环境、中间切片和抽帧可清理。
- **按反馈选择重跑范围**：改旁白、标题卡、剪辑区间或播放速度时，更新分镜配置和对应的时间线字段，复用原片直接合成。改页面操作、光标轨迹或视口时，修改对应镜头的录制代码，重录受影响的轨道并更新该轨道的时间线与墙钟时长。新版本另存，验收后再替换旧版。

- **Playwright**：直接复用目标项目已安装的 `@playwright/test`（通过 `createRequire` 加载），无须重复下载浏览器。
- **TTS 与 ffmpeg**（免 root、跨机可复现）：
  ```bash
  uv venv <work>/venv
  uv pip install --python <work>/venv/bin/python edge-tts imageio-ffmpeg pillow
  ```
  `imageio-ffmpeg` 自带支持 `ass` / `overlay` / `tpad` / `xfade` 滤镜的静态 `ffmpeg`。

本 Skill 自带三个可直接复制或引用的脚本（路径相对于已加载 Skill 根目录）：
- `scripts/cursor-helper.mjs`：虚拟光标、点击波纹、聚焦高亮、`DemoActor` 与 `TimelineRecorder`。
- `scripts/compose-video.py`：TTS 配音、`.ass` 字幕、章节标题卡、手机外框合成与防定格自动剪辑。
- `scripts/generate-demo-photos.py`：用 Pillow 生成清晰带标注的示例 JPG（避免上传 1×1 空白图导致缩略图不可辨）。

## 2. 编写分镜与录制脚本

先确认待录制的端到端节点、账号角色、视口形态（纯桌面、纯手机或桌面+手机接力）及测试数据策略（若目标为共享/UAT 环境，记录生成的测试单号，避免硬编码唯一约束字段如回路码/单号，优先沿用系统建议值或时间戳后缀）。

**手机镜头**：使用 `track: "mobile"`，建议竖屏 390×844，显式将 `recordVideo.size` 设为与视口相同的尺寸，避免 Playwright 自带留边。合成器等比居中显示录屏，屏幕圆角处会有少量遮挡，自动添加 iPhone 风格外框、灵动岛、模拟状态栏和底部指示条。录制时关闭页面自带的设备样机。标题、说明和字幕显示在右侧。

### 录制硬约束（防踩坑）

1. **虚拟光标与操作节奏**
   - 对每个 `BrowserContext` 调用 `await ctx.addInitScript(CURSOR_INIT_SCRIPT)`，确保跨跳转与刷新持续显示。
   - 关键导航、提交、状态切换按钮用 `actor.humanClick(locator)`（贝塞尔平滑移动 + 高亮框 + 点击波纹）；表单输入用 `actor.fastFill` / `actor.fastSelect` 快速填完，保持流畅节奏。
   - 避免对已在视口内的下拉浮层（React Popover / Autocomplete）强行 `scrollIntoViewIfNeeded()` 引发失焦卸载；`DemoActor.centerOf` 已内置视口检查。

2. **可视化文件上传（避免“上传时画面没变化”）**
   - 切勿把整个上传过程包进 `tl.skipWait`。用 `actor.humanUpload(...)` 或遵循四步：**滚动到槽位 → 游标移至可见按钮并高亮 → 仅对网络上传与确认调用 `tl.skipWait` → 确认后 `dwell(400)` 让缩略图与“已确认”标签清晰出现**。
   - 批量必拍上传（如 10–20 张）可视化演示前 2–3 张，其余用 `tl.skipWait` 静默批传，再滚动展示结果。

3. **只保留有效动作区间**
   - 每个镜头用 `tl.beginScene(id, { track, title, badge, narration, titleCard })` 声明；操作放在 `tl.record(actor, ...)` 中，页面跳转、API 响应等待、重加载等用 `tl.skipWait(actor, ...)` 跳过。
   - 切换上下文重新加载页面时，把 `page.goto(...)` 与就绪等待放在 `tl.record` 之前，天然零等待镜头。

4. **Playwright 录屏保存与排错顺序**
   - `catch` 中先打印原始异常并对每个页面拍错误截图（`error-desktop.png` / `error-mobile.png`），再于 `finally` 清理，防止 `finally` 吞掉根因。
   - 必须严格按顺序收尾：`await ctx.close()` → `await video.saveAs(path)` → `await browser.close()`；在 `browser.close()` 之后调用 `saveAs` 会报 `Target page, context or browser has been closed`。
   - 将 `desktopWallSec` / `mobileWallSec` 写入 `timeline.json` 的 `meta`，供合成器自动校准 WebM 实际时长与墙钟偏差。

### 教学视频的操作框选

普通验收沿用默认点击节奏。给用户跟做的教学视频默认配旁白，分镜标明每句要看的控件或结果。讲到控件时让高亮框保持到点击，讲到结果时单独框选新状态。小控件在交付尺寸下看不清时，局部放大并保留相邻标签。

在 `tl.record` 内按讲解时长设置停留，等待请求的时间可剪掉，框选时间要保留。等滚动和布局稳定后再框选，固定位置的框不会跟随页面移动。

```js
await tl.record(actor, async () => {
  await actor.humanClick(saveButton, { pauseBeforeMs: 1800 });
  await tl.skipWait(actor, () => savedStatus.waitFor({ state: "visible" }));
  await actor.spotlight(savedStatus, 3000);
});
```

复用验收录像时，按成片时间补上缺失的框选。画面移动后重新定位，素材不足时只补录受影响的镜头。

## 3. 分镜稿先定稿，再录制

派发录制时，分镜稿（镜头、秒数、画面重点、旁白原文）由派发方（主 Agent）写定，执行方照稿录，不自行改旁白或增删镜头；画面做不到时才偏离，并在回复列出差异与每镜实际秒数。自己录时同样先写完分镜稿再动手。

分镜稿用表格：`# | 镜头 | 秒 | 画面重点（结尾停留并高亮）| 旁白`。时间预算按下表估，合计就是成片目标长度，不为压短总长删停留：

| 镜头类型 | 建议时长 |
|---|---|
| 总览卡（列出本片几件事） | 10–12 秒 |
| 小节说明卡（改了什么／为什么） | 6–8 秒 |
| 操作镜头（单一流程） | 18–25 秒 |
| 结尾卡 | 6–8 秒 |

- 旁白字数 ≈ 镜头秒数 × 3.5（繁中／简中字），先按时长写旁白，不够写就缩短镜头，而不是加快语速。
- 每镜容许 ±20%：动作比旁白短，延长结尾停留；动作比旁白长，剪掉等待，不删旁白。
- 结果画面（缺项提示、阶段变化、成功状态）结尾停留 2–2.5 秒；同一镜里切到另一端（桌面→手机）时，两端各停 2 秒。

## 4. 节奏与章节说明（观众要看得懂）

成片给人看效果，不是越短越好。用户反馈过「速度太快看不过来」「每个小节前要说明改了啥、目的是啥」，默认按下面做：

- **每个小节先放说明卡**：`titleCard` 的 `title` 写这一节改了什么（一句话），`subtitle` 写为什么改（客户遇到的问题或目的），`dur` 至少 4 秒；说明卡配一段对应旁白。前后对比类影片，说明卡放在该节「改前」镜头之前。
- **关键画面停留**：每个镜头结束前，在结果画面（缺项提示、阶段变化、成功状态）`dwell` 至少 1.5–2 秒，并用高亮框指出要看的位置，再切下一镜。
- **放慢操作**：表单可快速填，但导航、提交、切换状态用 `humanClick`，不要连续秒切；旁白按约 3.5 字/秒写（宁短勿挤）。
- 交付前按正常速度逐镜检查成片。教学视频中，旁白提到的目标要持续框到操作发生，结果框至少保留 2 秒并覆盖对应讲解。检查剪辑和变速后是否仍对齐、字幕是否遮挡。漏框、错位或来不及跟做时，修正后重新合成并复查。自动抽帧不能替代逐镜检查。

## 5. 旁白编写与音画防定格对齐

- **旁白长度匹配动作**：按约 3.5–4.5 字/秒（`DEMO_TTS_RATE="+5%"` 自然语速，避免念得太赶）控制每段旁白字数，使 `audio_dur` 接近该镜头剪裁后的 `raw` 动作时长。
- **合成命令**：
  ```bash
  <work>/venv/bin/python <skill_root>/scripts/compose-video.py <work>/timeline.json <output.mp4> --verify-dir <work>/verify
  ```
  常用环境变量：`DEMO_TTS_VOICE`（默认 `zh-TW-HsiaoChenNeural`，大陆普通话可用 `zh-CN-XiaoxiaoNeural` / `zh-CN-YunyangNeural`）、`DEMO_TTS_RATE`（默认 `+5%`）、`DEMO_FONT_NAME`（默认 `Noto Sans CJK TC`，简体环境可设为 `Noto Sans CJK SC`）。
- **防卡顿与防定格机制（`compose-video.py` 已内置）**：
  - 所有 `-loop 1` 底图/片头卡必须显式指定 `-framerate 30`，所有分段统一 `-r 30 -video_track_timescale 15360`，否则 `ffmpeg -f concat` 拼接 25fps 与 30fps 片段会导致时间基错乱、后段画面静帧卡死。
  - 当旁白长于操作时，自动微幅放慢页面操作速度（最高 `1.65x` 时长）以配合语速；若仍有镜头 `freeze_pad > 2.0s`，精简该段旁白或补充结果页展示动作后重跑合成。

## 6. 交付前视觉验收

使用 `--verify-dir` 时，脚本会自动做两项检查：
1. **最终成片逐秒静帧扫描**：检测是否存在 `>= 4s` 的画面静帧卡顿并告警；
2. 抽取 5 张代表帧并打印视音轨流信息（确认恒定 `30 fps`）。

用图片读取工具抽查片头卡、桌面端操作、手机端外框排版、上传后缩略图及终态画面，确认无黑屏、卡顿、字幕遮挡或乱码。核对录制入口及时间线引用的原片仍可访问，交付时附上成片路径、录制工程目录和测试数据清理说明。
