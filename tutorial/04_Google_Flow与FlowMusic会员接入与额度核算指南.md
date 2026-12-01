# Google Flow 与 Flow Music 会员接入、计费红线与额度核算指南（R6.4）

版本：2026-11-25 R6.4 · EP03 已通过分幕配乐与卡点听审。  
配套脚本：[tools/media_ledger.py](../tools/media_ledger.py) · 探针模板：[flow_probe_checklist_template.json](03_任务与验收模板/flow_probe_checklist_template.json) · 磁盘守卫：[tools/drive_vault.py](../tools/drive_vault.py)

---

## 一、三栏状态总览（严格区分事实、计划与待实测项）

为彻底杜绝把“计划方案”写成“已实测打通”，本指南对所有能力严格划分三栏状态：

| 能力域 | 已验证能力（本机/仓库实证） | R6.4 生产标准 | 尚待测试接入方式（须在真人登录后现场核对） |
|---|---|---|---|
| **会员权益与计费池** | 仓库规范与云盘母库已锁定 **Google AI Ultra 会员**名义权益口径：Google Flow `25,000` 视频积分/月 ＋ Google Flow Music `30,000` 音乐积分/月（`paid_api_switch_allowed: false`） | 100% 优先消耗会员月度积分池；仅在会员耗尽且获得用户当次明确书面授权后，才可讨论外部付费 API | 真人浏览器会话中 **Google One Member 权益勾选状态**、账号地区可用性、当月真实剩余积分余额显示位置 |
| **可用模型与单条耗分** | `media_ledger.py` 支持记录任意模型名、分辨率、画幅、时长与真实实扣积分（不预设静态单条耗分） | 每次批量出片前，现场读取平台当前模型清单（如 `Veo 3.1 Lite`、`Veo 3.1 Fast`、`Omni Flash 1.2` 等）填入探针表并按实测扣分入账 | 当前登录账号在 Flow / Flow Music 网页端实际开放的模型列表、可调分辨率/竖屏 `9:16` 选项、实际时长档位与**实时单条耗分** |
| **自动化与登录边界** | 本地纯标准库台账写入、SHA-256 核验、2.0 GiB 写盘安全守卫、`--self-check` 全链路验证已通过 | 用户本人登录并确认权益。本机连接器使用各自独立的 Chrome Profile，按单队列提交、等待下载并核对余额 | 新工作站分别核验视频 9333、音乐 9334 的账号、项目和权限 |
| **台账与云盘母库** | `G:\我的云端硬盘\AI项目归档\02_素材库\和奥堂\R6.3_视频母库` 已建好 `04_Flow奇观视频素材池/LEDGER_flow_video.csv` 与 `05_FlowMusic_BGM母带库/LEDGER_flow_music.csv`（17 列 UTF-8 BOM） | 全量记录 `usable` 与 `discarded`（含重试次数 `retry_count`），优先调用 `search-bgm` 复用既有可循环无歌词母带 | 首期实产后的月度废片率基准、多期复用后实际节省积分数 |
| **分幕配乐和乐器卡点** | EP03 用 Lyria 3 Pro 母带和同曲 Get stems 分轨完成四幕、20 个卡点，获审核通过 | 运行第五节的 `soundtrack`。干净口播侧链、48 kHz 立体声、PCM 和 AAC 均须达到 −16.0 ±0.2 LUFS，真峰值 ≤−1.1 dBTP | 每期实测母带与纯音乐总线，试听人声和乐器的相对音量 |

---

## 二、不可逾越的计费与合规红线（写死铁律）

1. **会员权益绝对优先**：
   - 本工作流默认且优先使用 **Google AI Ultra 会员**包含的 **Google Flow `25,000` 视频积分/月** 与 **Google Flow Music `30,000` 音乐积分/月**。
2. **禁止私自切换美元付费 API**：
   - **任何 Vertex AI / Gemini API（按次/按秒美元计费接口）都不会消耗 Google AI Ultra 会员月度积分，而会单独产生美元账单！**
   - **未经用户当次明确书面授权，任何 Agent 或脚本严禁切换、调用或配置 Vertex AI / Gemini API 计费通道**（即便月度积分告急或网页排队变慢也不得私自切换）。
3. **严禁绕过登录、会员权益授权或人机验证**：
   - **严禁**尝试绕过 Google 账号登录、**Google One Member 权益勾选/会员身份检查**、地区限制或任何形式的人机验证（CAPTCHA / Cloudflare Turnstile / 反爬滑块）。
   - 凡遇到未登录、会员权益未激活、弹窗授权确认或人机校验，**必须立即停止自动化操作**，明确提示用户由其本人在浏览器界面亲自完成登录、勾选与验证后再继续。
4. **严禁写死过时模型单条耗分**：
   - 平台模型（如 `Veo 3.1 Lite`、`Veo 3.1 Fast`、`Veo 3.1 Quality`、`Omni Flash 1.2` 等）与积分倍率会动态调整。**严禁**在提示词、文档或估算公式里硬编码“某模型固定 XX 积分/条”。
   - 每次开机或开新期批量生成前，**必须现场查看网页端当前实际可用模型、支持的分辨率/画幅/时长及实时扣分数字**，第一时间填入 [flow_probe_checklist_template.json](03_任务与验收模板/flow_probe_checklist_template.json) 的 `live_model_snapshot`。

---

## 三、渐进式“1+1 最小探针”验收流程（先试 1+1，再放量）

在用 Flow / Flow Music 批量生成整期素材前，**必须先完成“1 条 Flow 短镜头探针 + 1 首 Flow Music 无歌词口播 BGM 探针”**，确认账户扣分走会员池且画质/音质达标后才允许放量：

1. **准备当期探针清单**：
   - 复制 [flow_probe_checklist_template.json](03_任务与验收模板/flow_probe_checklist_template.json) 到当期本地工作目录（如 `jobs/<本期>/flow_probe_checklist.json`，**切勿将含私密路径或账号记录的 job 提交公开仓库**）。
2. **现场核对环境与可用模型（只读检查）**：
   - 确认当前网页会话已由用户本人登录 Google AI Ultra 账号，且 **Google One Member 权益处于启用状态**。
   - 现场读取 Flow 与 Flow Music 页面当前可见模型（如 `Veo 3.1 Lite`、`Omni Flash 1.2` 等）、支持的时长、画幅（是否原生支持 `9:16`）和当前预计扣分，填入 `live_model_snapshot`。
   - 生成前记录**当前剩余视频积分 / 音乐积分**（`pre_balance_credits`）。
3. **执行探针 1：1 条 Flow 短镜头（`PROBE_FLOW_V01`）**：
   - 选当期 1 个典型 `G` 镜头（建议 `4–6` 秒、`9:16` 竖屏、遵守“0.0 秒首帧即奇观 + 单向物理变化 + ≥200 纯中文字符无工程词”）。
   - 生成后核对**积分余额差值**（`actual_credits_deducted = pre - post`），确认扣减来自 `25,000`/月会员积分池而非美元账单。
   - 用 `ffprobe` 检查分辨率、画幅比、帧率与时长，人工全速+慢放看图确认无形变崩坏、无水印文字乱码。
   - 若通过标 `usable`，若废片也必须如实标 `discarded` 并入库登记：
     ```powershell
     python tools/media_ledger.py ingest-video `
       --file "jobs/<本期>/probe_v01.mp4" `
       --project "和奥堂" `
       --episode "<EP>" `
       --slot "PROBE_V01" `
       --model "<现场实查模型名>" `
       --resolution "<现场实查分辨率如720p>" `
       --aspect "9:16" `
       --duration <实测秒数> `
       --credits <实际扣减积分> `
       --retries 0 `
       --prompt "<实际提示词>" `
       --status usable `
       --copy-to-vault
     ```
     > 注意：`--copy-to-vault` 写入云盘前会自动触发 `drive_vault` 的 `2.0 GiB` 磁盘安全水位守卫，并用 `shutil.copyfile` 复制后回读核验 SHA-256。若提示 `C:` 盘接近 `2.0 GiB` 水位线，先参考 [05_GitHub轻脑与GoogleDrive30TB双擎工作流指南.md](05_GitHub轻脑与GoogleDrive30TB双擎工作流指南.md) 将 DriveFS 缓存迁至 `D:\GoogleDriveCache`。
4. **先查母带库，再执行探针 2：1 首 Flow Music 无歌词口播 BGM（`PROBE_FLOW_M01`）**：
   - **省分第一原则**：每次新生成 BGM 前，先检索云盘 `05_FlowMusic_BGM母带库` 是否已有可复用音轨：
     ```powershell
     python tools/media_ledger.py search-bgm --mood "02_干货拆解轻律动" --min-sec 60 --vocal-free
     ```
   - 若无合适曲目，再在 Flow Music 生成 1 首测试曲：提示词明确要求 **纯器乐、无人声吟唱（`instrumental, no vocals, no singing, speech-friendly midrange, seamless loop`）**，按当期段落选定 4 大情绪分类之一：
     - `01_悬念痛点`
     - `02_干货拆解轻律动`
     - `03_数据科技感`
     - `04_温暖收尾`
   - 实听全曲确认 **0 人声/0 哼唱**（`vocal_free=true`）、中频不抢口播、首尾适合无缝循环（`loopable=true`），并用 FFmpeg 测算原始响度后入库：
     ```powershell
     python tools/media_ledger.py ingest-music `
       --file "jobs/<本期>/probe_m01.wav" `
       --project "和奥堂" `
       --mood "02_干货拆解轻律动" `
       --bpm <实测或设定BPM> `
       --vocal-free true `
       --loopable true `
       --model "<现场实查音乐模型名>" `
       --duration <实测秒数> `
       --lufs <实测LUFS如-14.5> `
       --credits <实际扣减积分> `
       --prompt "<实际提示词>" `
       --status usable `
       --copy-to-vault
     ```
5. **探针总账对账放行**：
   ```powershell
   python tools/media_ledger.py budget-report --month 2026-11
   ```
   确认两条探针积分扣减、SHA-256、本地与云盘台账全部一致且无异常预警后，方可放量制作整期素材。

---

## 四、月度额度测算与废片预警口径（`budget-report`）

运行 `python tools/media_ledger.py budget-report [--month YYYY-MM] [--video-budget 25000] [--music-budget 30000] [--json]` 时，台账引擎严格区分以下两类指标（绝不拿废片总生成时长冒充有效产出）：

1. **Google Flow 视频池（对照 `25,000` 积分/月 ｜ `30` 分钟/月净可用视频目标）**：
   - **原始生成口径**：`raw_generated_sec` / `raw_generated_min`（`usable + discarded` 全部出片总时长）与 `total_credits_used`。
   - **废片与重试损耗口径**：`discarded_sec`、`discarded_credits`（废片直耗积分）及 `total_retries`（累计重试次数）。
   - **最终可用口径与净可用率**：`usable_sec` / `usable_min`、`net_usable_rate_by_duration = usable_sec / raw_generated_sec`、`net_usable_rate_by_credits = usable_credits / total_credits_used`。
   - **产能预测与预警**：按当前实际净单秒耗分（`total_credits_used / usable_sec`）推算当月剩余积分预计总可用时长 `projected_total_usable_min`；当废片耗分占比 `>= 40%`（净可用率 `< 60%`）或预计总产出低于 `30.0` 分钟/月时，自动触发废片与产能预警。
2. **Google Flow Music 母带库（对照 `30,000` 积分/月 ｜ `1,200` 分钟/月实际可用覆盖目标）**：
   - **母带原始 vs 净可用**：区分全部音轨与 `status=usable` 音轨，并单独拦截误混入 `vocal_free=false` 的带人声可用轨。
   - **循环剪辑延伸覆盖时长（`loop_extended_coverage_min`）**：对标记 `loopable=true` 的 `usable` 母带按默认单轮循环扩展系数 `loop_factor = 4.0`（可通过 `--loop-factor` 调整）叠加非循环 `usable` 母带时长，换算结合 FFmpeg 循环剪辑后的实际可用覆盖分钟数，与 `1,200 分钟/月` 目标和当月已产出视频时长对比给出覆盖比与余量。

---

## 五、R6.4 正式声音流程与 EP03 听审标尺

### 新电脑先验证本地音频环境

在正式 R6.4 仓根运行。已验证组合为 Windows x64、CPython 3.12、NumPy 2.5.3 和 Google LiteRT 2.4.0，`ffmpeg` 与 `ffprobe` 需可通过 PATH 调用。下列安装从 PyPI 取得两个固定版本及其依赖，从 Google 的 MediaPipe 模型仓取得固定的 YAMNet float32 v1。已有该工作站的虚拟环境时复用其 Python。

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install --index-url https://pypi.org/simple --only-binary=:all: numpy==2.5.3 ai-edge-litert==2.4.0
if ($LASTEXITCODE -ne 0) { throw "音频依赖安装失败" }
$qa = New-Item -ItemType Directory -Force .local/google-flow/audio-qa
$env:FLOW_YAMNET_MODEL = Join-Path $qa.FullName yamnet.tflite
$expected = '4d8b4a53282dc83ef04e3e7dbc4fbc98082e34e44ed798e16c3a0cdd4c584faf'
if (!(Test-Path -LiteralPath $env:FLOW_YAMNET_MODEL)) {
    Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite' -OutFile $env:FLOW_YAMNET_MODEL
}
if ((Get-FileHash -LiteralPath $env:FLOW_YAMNET_MODEL -Algorithm SHA256).Hash -ne $expected) { throw "YAMNet 模型 SHA-256 不匹配" }
& $py tools/flow_soundtrack_qa.py --self-check
if ($LASTEXITCODE -ne 0) { throw "人声检测模型未通过本地推理" }
& $py tools/flow_soundtrack.py --self-check
if ($LASTEXITCODE -ne 0) { throw "混音自检失败" }
```

`flow_soundtrack_qa.py --self-check` 校验模型散列并用本机 LiteRT 执行一次真实推理；混音自检使用短离线夹具。仓内默认连接器会从自己的 `audio-qa/yamnet.tflite` 读取模型。连接器安装在自选目录时，新开 PowerShell 后设置 `$env:FLOW_YAMNET_MODEL` 为已校验模型的绝对路径。使用上述虚拟环境时，LiteRT 随 Python 载入；单独安装到专用目录的工作站可设置 `FLOW_LITERT_PYTHON` 为含 `ai_edge_litert` 的目录。整机依赖、母库挂载与浏览器首次登录见 [新电脑工具与素材检查](06_新电脑工具与素材检查.md)。

### 每期运行与交付

以 `jobs/EP20` 举例，将期号替换为真实目录。准备完整排期 `plan.json`、干净口播 `narration.wav` 与成片时间零点起算的词级 `timing.json`。每词含 `word`、`start`、`end`，单位为秒。排期可指定 `soundtrack.acts`、`hits`、`drops` 和原装包装的起止帧与音频文件；缺省幕界和卡点由排期、词轴和视觉事件计算。

```powershell
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py tools/flow_studio.py soundtrack --plan jobs/EP20/plan.json --narration jobs/EP20/narration.wav --timing jobs/EP20/timing.json
```

首次制作有账号授权时，这条命令会提交会员音乐任务。每幕使用 Lyria 3 Pro 纯器乐，按余额差入账，逐曲通过 YAMNet 后才进入混音。乐器卡点从同曲官方 Get stems 分轨的实际瞬态截取。干净口播兼作侧链信号，Claude 仅交付无声 A 槽和视觉事件表。

同一工作记录的离线重混使用下列命令。追加 `--sources` 后只复用既有曲目、回执和分轨，读取本地 SQLite 与已挂载的正式母库作来源核验。搬迁历史任务时需恢复这些记录和回执引用的原绝对路径，以及排期指定的干声与包装 WAV；跨机开始**新一期**时，新路径由新机直接写入。

```powershell
& $py tools/flow_studio.py soundtrack --plan jobs/EP20/plan.json --narration jobs/EP20/narration.wav --timing jobs/EP20/timing.json --sources jobs/EP20/soundtrack_v2/sources.json
```

输出在 `jobs/EP20/soundtrack_v2/`。直接试听 `master_audio.wav`（完整主音轨）和 `score_music_and_hits.wav`（同一正文增益的纯音乐与卡点）。`master_audio.m4a` 是给成片封装的 AAC 320 kb/s。`score_bed.wav` 与 `score_hits.wav` 保留母带正文增益应用前的独立总线。`mix_audit.json` 记录 SHA-256、混音增益、各卡点目标帧以及 PCM、AAC 和纯音乐总线的实测响度。

### 听审通过的默认值

| 项目 | R6.4 标尺 |
|---|---|
| 各幕铺底 | 按各曲与口播实测 LUFS 定标，铺底相对口播基准 −10.2 dB。EQ 为 380 Hz +2.0 dB（Q 1.0）、1800 Hz −1.8 dB（Q 1.2）。 |
| 口播闪避 | 干净口播触发侧链，阈值 0.03、压缩比 1.8、启动 18 ms、释放 255 ms、补偿 1。≥0.40 秒句间停顿可抬 +2 dB，导演指定的金句留白优先。 |
| 乐器卡点 | 相邻口播参考峰值以下，木质轻叩 −12 dB、低音落锤 −8 dB、渐强转场 −13 dB。 |
| 纯音乐总线听审 | EP03 新版合并轨为 −27.24 LUFS、−5.48 dBTP，上版为 −32.24 LUFS。以后同类口播以 −27.2 ±0.3 LUFS 作对照，按当期干声、曲目和卡点密度复测试听。直接采用程序默认值即可；额外给导出 WAV 再加 5 dB 会重复提响。 |
| 交付门槛 | 最终 PCM 与 AAC 均为 −16.0 ±0.2 LUFS，真峰值 ≤−1.1 dBTP。每帧对应 48 kHz 的 1,600 个采样。配乐与卡点在独立包装段逐采样归零，嵌入原装已定标包装声。 |

EP03 实测整片 PCM 为 −16.14 LUFS / −1.80 dBTP，AAC 为 −16.14 LUFS / −1.77 dBTP，20 个乐器卡点均在指定帧。其他期记录实测值和试听结论。复查导出的三个文件可用：

```powershell
$work = 'jobs/EP20/soundtrack_v2'
foreach ($name in 'master_audio.wav','master_audio.m4a','score_music_and_hits.wav') {
    ffmpeg -hide_banner -nostats -i (Join-Path $work $name) -af 'ebur128=peak=true' -f null -
}
```
