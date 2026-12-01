# 和奥堂视频制作流程包（R6.4 全链路终审对齐版 · 2+1 铁三角双轨 × 写稿卡 v7.3 × 封面 2.0 × 30TB 双擎母库）

## 新电脑从这里开始

[换机安装、单期制作与上传前操作](tutorial/06_新电脑工具与素材检查.md) · [双封重制与三端验收](tutorial/06_封面制作与上传前验收.md) · [视频和音乐连接器安装](tools/flow_connector/INSTALL.md)。当前制作基准随 2026-11-25 的 R6.4 工具包交付，旧 GitHub R6.2 和历史 ZIP 仅供查档。

声音沿用 EP03 已听审的标尺。纯配乐和卡点合并轨实测 −27.24 LUFS，全片 PCM/AAC 均为 −16.14 LUFS。新期直接使用默认混音，成片级音乐参考 −27.2 ±0.3 LUFS。字幕与 PIP 锁画面后，用 `tools/finish_episode.py` 映射审核母带，双封与三端文案在真实图片上运行 `tools/check_publish_pack.py --ready --pack <本期发布JSON>`。

## 本机 Google Flow 入口

在正式仓根目录运行。自检在本地进行，状态命令读取专用浏览器的登录与余额。素材生成使用会员积分。

```powershell
python tools/flow_studio.py --self-check
python tools/flow_studio.py status
python tools/flow_studio.py probe
python tools/flow_studio.py soundtrack --plan "jobs/EP20/plan.json" --narration "jobs/EP20/narration.wav" --timing "jobs/EP20/words.json"
```

将 `EP20` 替换为实际期号。正式成片由 Codex 读取排期、干净口播及词级时轴，用 Google Flow Music `Lyria 3 Pro` 的纯器乐 WAV 编排分幕配乐，从该曲公开的 `Get stems` 分轨截取低音落点、木质打击与转场。词时轴支持 `words[]` 或 `segments[].words[]`，每词带 `word`、`start`、`end`，时间为以成片开头为零点的秒数。排期可在 `soundtrack` 中明确幕界、事件帧和留白。独立包装段需注明帧区间和原装 WAV；成片复用已签收的视频流时单独执行 `soundtrack`。原始音乐及分轨按来源回执、SHA-256 与余额差核验，正式音乐母带记入 G 盘总账。

人声机检使用 FFmpeg、NumPy、LiteRT 和 Google YAMNet。当前工作站共用本机连接器 `audio-qa` 目录中的模型与运行库。其他工作站可安装 `ai-edge-litert`，将 `FLOW_YAMNET_MODEL` 指向 [Google 提供的 YAMNet v1 模型](https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/1/yamnet.tflite)，独立安装的运行库可用 `FLOW_LITERT_PYTHON` 指定。每次记录原曲 SHA-256、检测窗口、各人声类别最高分和超阈值时间。

单独运行可选择 `run-slot`、`run-plan`、`run-bgm`、`mix-master`。以 `--help` 查看参数。初次生成的音乐待实听，确认无人声且可循环后，使用 `review-bgm --asset-id <母带ID> --verdict approved --note "<实听结论>"` 纳入后续复用。恢复同一探针或期次时再次运行原命令，沿用原始请求 ID。扣分不明时先查看连接器台账和已有作品。

2026-11-23｜**写稿卡 v7.0「2+1 铁三角双轨制」＋ 前 16 秒改良版三拍锁客（16s 禁报户口）＋ 零断崖绝杀收刀 ＋ 封面 2.0（`3:4+4:3` 双封）＋ R6.4 轻脑云库双擎架构**：

1. **「2+1 铁三角双轨制」解耦编排（全员时长封顶 `≤ 4:30 / 8100帧`，`check_r60_plans.py` 自动分轨校验）**：
   - **一二档台前双主播故事轨（`track: "story_host"`，满屏竖屏 `9:16`）**：①《需求探针：看懂生意哪儿漏钱》（`2:30–3:30`）＋ ②《AI项目实录：普通人用AI改生意》（`3:30–4:30`），由一男一女两位真人主播书房实拍，动态调配五大视觉模块（`D / R / A / G / P+PIP`）；选材覆盖 **50% 实体生意门店 ＋ 50% 都市轻商业/一人公司/跨境电商/工作室**；**严禁插提示词抄作业口令卡，正片零引流话术**。
   - **第三档幕后主脑不出镜轨（`track: "mastermind_desk"`，优先原生 `16:9 / 4:3` 横屏）**：③《AI祛魅与造物指南》（`1:45–4:30`），由第 3 人幕后主脑不出镜原声操刀（`P = 0%`），兼容底层科普、模型风向与造物实务三合一，采用 **真实电脑桌面/20+百人并发真项目实机录屏（`R`）＋ 高反差白板/Excalidraw 架构逻辑图（`A`）**。
2. **前 16 秒改良版三拍锁客 ＋ 第 16 秒禁报户口 ＋ `1:45` 双环交错 ＋ 零断崖收刀**：
   - 一二档锁死：`[0–6s G01 反差奇观挂B环]` ➔ `[6–12s P01 堵死顺手直觉＋路人顾客切口（禁窄行苦水挡95%路人）]` ➔ **`[12–16s R01/D01 真家伙闪现挂A环（硬卡纯字 ≤ 22字，≤ 5.5字/秒）]`** ➔ **`[0:16 严禁“店不大/带兼职/十八样货”报户口，直切异常动作或痛感]`** ➔ `[0:30 二次悬念桩]` ➔ `[~1:45 闭合A环同一秒反问重开B环]`。
   - **零断崖绝杀收刀（Zero-Cliff Ending）**：默认停用前段独立 `4s` 栏目片头与片尾独立 `4.5s` Logo 拖尾；品牌微角标轻叠于末句最后 **`1.2s`** 角落，话音落 **`≤ 1.0s`** 内干脆切停。
3. **`R` 系统级高逼真仿真录屏**：15 套 1:1 真品 HTML 母版 ＋ `4,400万+` 种参数化多流派积木引擎 ＋ 真 iPhone `375pt×2.88` 微信像素锁死 ＋ 中国大陆 7 大本土化铁律 ＋ `G:` 云盘真实自采真机图库优先 `view_image` 对照。
4. **无声 `A` 槽独显精雕与双 Agent 闭环**：严禁把 A 槽定性为普通 2D 动画或跨篇/跨槽建共用简笔画库（如 `kit.js`）；支持按外星人 **RTX 3080 16GB** 算力开 `2–4` 路物理独立并行（显式开启 `--use-angle=d3d11` / `--gl=angle` 独显硬加速），每一单元严格配齐「1 精雕制作 Agent ＋ 1 独立精雕验收 Agent」追求 2D/2.5D/3D 电影级光影、材质肌理与物理碰撞质感（禁归入 `nice_to_have` 或下发“合格即交”放水令）；GPT 派单必过 `python tools/check_claude_brief.py <任务单.md>`，收片必做 `view_image` 画质验收。Claude 只回交无声 `A` 槽 MP4（`-an`）和视觉事件帧号表；Codex 负责整片音乐、乐器卡点和混音，PCM 和 AAC 母版分别验收 `−16.0 ± 0.2 LUFS`、`TP ≤ −1.1 dBTP` 及锁定采样数。
5. **`G` 槽超现实奇观（巫师与动作双手册直连 × `Images 2.6` ＋ `Google-Flow`）**：必读 `tutorial/05_创作参考/` 下的《巫师财经总纲》《15支视频物体空间方法》《视觉语言百科 v2.2》与《动作提示词工程》《连续动作设计与视频提示词》，从当期口播自由构思世界（不设固定道具或机械套路举例）；GPT `Images 2.6` 生成 `0.0s` 蓄势首帧（对标云盘 `EP03` 自然电影光影），默认单首帧 `Start` ＋ `Google-Flow`（`Omni 1.2 Flash 8s` 原速裁优）完成连续单向变化，`first_frame_prompt` 与 `video_prompt` 物理分离且均 `≥200` 纯中文字零工程词污染。
6. **封面 2.0（`3:4 + 4:3` 双封防裁字）与三端文案 `check_publish_pack.py` 机审**：
   - 抖音独立双封面锁死 **`3:4` 竖封（`1080×1440`）＋ `4:3` 横封（`1440×1080`，`OR=6.80`）**，小红书 **`3:4`（`1080×1440`）**（严禁传 `9:16` 当抖音竖封导致主页九宫格上下裁字！）；
   - 一二档用云盘 `06_封面2.0主播透明母片库`（多动作 × 多穿搭 RGBA 母片）配 A/B/C 三模式；**第三档主力采用极简高反差大字封或白板逻辑框图卡**（真机屏幕特写可选，不硬卡实拍屏幕比例）。

[最高执行规范](R6.1_视觉风暴与零穿帮规范.md) · [五大视觉模块与多模型压榨指南](多模型性能压榨指南_GPT_MiniMax_Claude.md) · [双擎工作流指南](tutorial/05_GitHub轻脑与GoogleDrive30TB双擎工作流指南.md) · [Google Flow 与 Flow Music 额度指南](tutorial/04_Google_Flow与FlowMusic会员接入与额度核算指南.md) · [一键启动词](START.txt) · [完整制作流程](tutorial/02_收到视频后的完整流程.md) · [原片粗剪流水线](pipeline/README.md)

---

## R6.4 双擎架构与双形态发包分工

| 引擎形态 | 体量定位 | 存放内容 | 适用场景 |
|---|---|---|---|
| **GitHub 轻脑双擎版（Lite）** | **`< 5 MB`** | 全部 Python CLI 工具（含双轨 `check_r60_plans.py` 与封面文案 `check_publish_pack.py`）、规范文档、15 套 HTML 母版、积木引擎、双轨方案与发布模板、轻量云盘指针 `drive_vault_pointer.json` 与 `pipeline` 必需底图 | 日常 GitHub 同步、上传**网页版 ChatGPT** 与本机配合 `G:` 盘双擎运行 |
| **全量离线兼双擎版（Full）** | **`< 25 MB`** | 完整仓库（含全量预览 PNG/JPG、官方参考图、高清照片标尺 ＋ R6.4 全部脚本与模板） | 离线读取规范、模板和参考图；会员生成及正式入账需连接已核验母库 |
| **Google Drive 30TB 母库** | **30 TB 云盘** | 唯一根 `G:\我的云端硬盘\AI项目归档\02_素材库\和奥堂\R6.3_视频母库\`（含 `01` 真机UI与8大行业自采区、`02` 高清标尺、`03` 包装、`04` Flow视频池、`05` Flow Music BGM库、`06_封面2.0主播透明母片库`） | 本机 Codex / Antigravity 直读无损真图做 `view_image` 门禁、取用主播 RGBA 抠像母片与商用 BGM 母带 |

---

## R6.4 全套自检与单期门禁命令

```powershell
# 1. 云盘母库健康、哨兵与指针校验
python tools/drive_vault.py --health --self-check
python tools/sync_drive_manifest.py --sync
python tools/sync_drive_manifest.py --check

# 2. 按本期店铺/都市轻商业/主脑后台检索 R 原型（自动返回云盘真机图 view_image_targets）
python tools/query_r_ui_archetype.py "跨境电商 选品表 独立站"
python tools/query_r_ui_archetype.py --self-check

# 3. 4400万种多流派小程序 UI 积木配方抽取 & 源码零假框扫描
python tools/compose_ui_recipe.py --episode E18 --query "烘焙店 备料 报损"
python tools/compose_ui_recipe.py --self-check
python tools/check_r_sim_clean.py --self-check

# 4. R6.4 双轨视频排期门禁（story_host / mastermind_desk + 12-16s≤22字 + 16s禁报户口 + 零断崖收刀）
python tools/check_r60_plans.py
python tools/check_r60_plans.py --plan "jobs/本期名称/plan.json"
python tools/check_r60_plans.py --plan "jobs/本期名称/plan.json" --require-aligned-sfx

# 5. R6.4 封面 2.0（3:4+4:3双封防九宫格裁字 + 第三档大字/白板免锁死）与三端文案合规机审
python tools/check_publish_pack.py --self-check
python tools/check_publish_pack.py --pack "jobs/本期名称/publish_pack.json"

# 6. Claude 精雕派单门禁、Flow / Flow Music 台账、SFX 词级对齐与流水线自检
python tools/check_claude_brief.py --self-check
python tools/check_claude_brief.py "C:/claude/gpt_tasks/inbox/<本期Claude任务单>.md"
python tools/media_ledger.py --self-check
python tools/align_sfx_words.py --self-check
python pipeline/test_pipeline.py
python agent-workflow/scripts/test_workflow.py
```
