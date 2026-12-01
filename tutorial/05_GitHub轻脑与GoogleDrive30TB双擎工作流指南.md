# 和奥堂 R6.3｜GitHub 轻脑与 Google Drive 30TB 双擎工作流指南

本文记录 R6.3 母库的来源与目录。当前制作与换机按 [R6.4 换机指南](06_新电脑工具与素材检查.md) 执行，正式声音、片尾和发布版本以 R6.4 为准。

版本：2026-11-21 R6.3。本指南说明如何用 **`< 5 MB` GitHub 轻脑包** 与 **Google Drive 30TB 素材母库（唯一根 `AI项目归档`，账号 `24***@qq.com`）** 协同工作，在保留 R6.2 五大视觉模块全部硬红线的前提下，解决大包上传困难、C 盘流式缓存告警与手机真机参考长期沉淀问题。

---

## 一、双擎精准分工（GitHub 轻脑 vs Google Drive 30TB 母库）

### 1. GitHub 轻脑双擎包（Lite `< 5 MB`）与 Full 全量版（`< 25 MB`）
R6.3 发布包提供两种形态（顶层目录统一为 `heaotang-video-kit-R6.3/`）：

| 形态 | 体量红线 | 剥离/保留策略 | 适用场景 |
|---|---|---|---|
| **Lite 轻脑双擎版** | 严格 **`< 5 MB`** | 剥离已同步到 `G:` 云盘的 3 类纯大图（`assets/template-previews/*.{png,jpg}`、`assets/real-app-references/*.png`、`assets/photos/*.jpg`），**完整保留**全部 Python CLI、15 套 1:1 HTML 母版、`bigtech-lego.{css,js}`、`ui_archetypes.json`、文本目录索引（`INDEX.md`/`manifest.json`）、`pipeline/assets/studio-medium.png` 及轻量云盘指针 `tutorial/skills/client-scene-recreation/assets/catalog/drive_vault_pointer.json`（`< 120 KB`） | GitHub 轻量化维护、直接上传**网页版 ChatGPT**（不爆文件大小限制）、本机挂载 `G:` 盘高速双擎运行 |
| **Full 全量兼双擎版** | 严格 **`< 25 MB`** | 保留全量母版预览图、官方参考图与标尺贴图，同时内置 R6.3 全部双擎脚本与轻指针 | 完全无法挂载 Google Drive 的纯离线隔离机器兜底使用 |

### 2. Google Drive 30TB 母库结构（严格沿用现有根 `AI项目归档`）
- **云端唯一根**：沿用已核验账号 **`24***@qq.com`**（30 TB）下的 **`AI项目归档`**（云端文件夹 ID：`1t9N8Zhs0g_DMG6aV_tfy4UNGw73PSCOR`），本机流式挂载路径：`G:\我的云端硬盘\AI项目归档`。
- **绝对禁止**：
  - **严禁新建 `AI-Workspace`** 等重复根目录；
  - **严禁触碰或修改** `01_项目归档\和奥堂企服`、`01_项目归档\商城积木模板`、`00_管理\项目总索引.csv`；
  - **严禁强杀 `GoogleDriveFS.exe` 进程**或直接删除 `%LOCALAPPDATA%\Google\DriveFS` 下的 SQLite/缓存文件。
- **R6.3 专属云盘目录**：
  1. **视频素材母库**：`G:\我的云端硬盘\AI项目归档\02_素材库\和奥堂\R6.3_视频母库\`
     - `VAULT_SENTINEL.json`：哨兵校验证件（`schema: "heaotang-r6.3-vault-v1"`, `account_mask: "24***@qq.com"`, `root_folder_name: "AI项目归档"`, `cloud_root_id: "1t9N8Zhs0g_DMG6aV_tfy4UNGw73PSCOR"`, `vault_rel_path: "02_素材库/和奥堂/R6.3_视频母库"`）
     - `vault_manifest.json` & `SHA256SUMS.txt`：全量文件字节、SHA-256 及 PNG/JPG 宽高清单
     - `01_真机UI实截母库/`：
       - `手机真微信实截/`（含种子实截 `real_wechat_pc_group_01.png`、`real_wechat_mobile_group_casual_01.jpg`、`real_wechat_mobile_group_work_02.jpg` 及 `README_手机随手投图指南.md`）
       - `官方组件库真机参考/`（22 张 WeUI / Vant / TDesign / NutUI / AntD / ElementPlus PNG + `INDEX.md`）
       - `母版标准答案预览/`（20 张 `1080×1920` PNG + 4 张全景看板 JPG + `INDEX.md`）
       - `各行业真机自采投递区/`（6 大行业分类：`01_零售便利与五金`、`02_餐饮茶饮咖啡`、`03_美业理发与到店预约`、`04_生鲜农产与档口批发`、`05_家政维修改衣与工单`、`06_企业微信与飞书Notion桌面表`）
     - `02_高清头像与门店实景标尺/`（16 张 JPG［含官方微信默认灰剪影 `avatar-wx-default.jpg`］+ `manifest.json`）
     - `03_栏目包装与片头母带/`（含 `README_大文件迁入前提.md`；**待 C 盘缓存迁至 D 盘且既有同步停稳后**，再移入 `00~03` 无损片头原片与 `.wav` 音效并设“仅在线”）
     - `04_Flow奇观视频素材池/`（`LEDGER_flow_video.csv` + `README.md`）
     - `05_FlowMusic_BGM母带库/`（`01_悬念痛点`、`02_干货拆解轻律动`、`03_数据科技感`、`04_温暖收尾` 4 大目录 + `LEDGER_flow_music.csv` + `README.md`）
  2. **成品轻脑归档区**：`G:\我的云端硬盘\AI项目归档\04_成品发布\和奥堂\R6.3_视频工作流发布包\`（仅存放 `< 5 MB` 轻脑版 ZIP + `SHA256SUMS.txt` + `README_RELEASE.md`，避免 20MB+ 大包浪费本地缓存）。

---

## 二、本机 Codex / Antigravity vs 网页版 ChatGPT 真实能力边界

| 能力项 | 本机 Codex / Antigravity（Windows 本地会话） | 网页版 ChatGPT（云端沙盒会话） |
|---|---|---|
| **访问 `G:\我的云端硬盘\...` 无损真图** | **原生直接读取**：通过 `drive_vault.py` + `query_r_ui_archetype.py` 自动定位 `G:` 盘绝对路径，输出 `view_image_targets` 并直接调用 `view_image` 做前后双门禁 | **不可直接访问本机 `G:` 盘**：云端沙盒无本地盘符，需直接上传 `< 5 MB` **Lite 轻脑双擎版 ZIP** 读全套规则、Prompt 与 `INDEX.md` / `drive_vault_pointer.json` |
| **网页版连接 Google Drive 看图** | 不需要连接器，本地直读 | 若需在网页版 ChatGPT 连云盘看图，**务必检查并改绑为 `24***@qq.com` 账号下的 `AI项目归档`**，勿用错其他账号 |
| **文稿排期 / 五大模块 JSON / 提示词 / 生图** | 完整支持（并可跑 `check_r60_plans.py`、`compose_ui_recipe.py`） | 完整支持（输出 MD/JSON、G 首尾帧与 R 当期独享图，提示词严守 ≥200 纯中文字零污染） |
| **无 `G:` 挂载时工具自检兼容** | 本机正常挂载同时核验 `G:` 哈希与真机文件 | 可通过环境变量 `HEAOTANG_DRIVE_VAULT=Z:\NONEXISTENT` 自动切换为 **Lite 离线指针模式**，`query_r_ui_archetype.py --self-check` 与 `sync_drive_manifest.py --check` 仍可 `PASS` |
| **录屏 / 绿幕粗剪 / `-16 LUFS` 总装** | 完整执行（Playwright 录屏、`check_r_sim_clean.py`、`pipeline/`、FFmpeg `-16 LUFS` 混音总装） | 仅产出方案、Prompt、网页代码与图像；实际录屏、真机图复检与总装交由本机 Codex/Antigravity 完成 |

---

## 三、C 盘缓存紧急排雷操作卡（搬迁 DriveFS 至 `D:\GoogleDriveCache`）

> **实测风险快照**：本机盘点基线读数 `C:` 盘可用空间仅剩 **`~2.65–2.96 GiB`**（执行中波动低至 `~2.49–2.52 GiB`），而 `%LOCALAPPDATA%\Google\DriveFS` 流式缓存占 **`~6.01–6.12 GiB`**；`D:` 盘为 **NTFS** 分区且余量充足（盘点基线 `~33.45 GiB`，清理企服临时验证件后实测 `~37.22 GiB`）；`E:` 盘为 **FAT32** 分区余量 `~11.46 GiB`（单文件严格 `< 4 GiB`，不可放超大归档或缓存）。

### 严禁红线
- **切忌直接强杀 `GoogleDriveFS.exe` 进程**，也**不要手动直接删除 `%LOCALAPPDATA%\Google\DriveFS` 目录或里面的 `.db` SQLite 文件**！

### 5 步安全迁移流程（图形界面标准路径）
1. **确认同步停稳**：先确认另一窗口的 **`和奥堂企服`**（及 `商城积木模板`）上传同步彻底停稳——点击右下角 Google Drive 图标，确认没有“正在上传/同步中”队列。
2. **打开偏好设置**：在 Windows 系统托盘点击 **Google Drive 桌面版** → 点击右上角 **齿轮 设置** → 选择 **偏好设置（Preferences）**。
3. **进入高级齿轮设置**：在“偏好设置”窗口右上角再次点击 **齿轮图标**。
4. **更改缓存路径**：找到 **本地缓存文件目录（Local cached files directory）**，将路径更改为 **`D:\GoogleDriveCache`**。
5. **按官方提示重启并验盘**：保存后按界面提示**重启 Google Drive**，耐心等待内部迁出并释放 `C:` 盘约 6 GB 空间；完成后回本机终端执行：
   ```powershell
   python tools/drive_vault.py --health
   ```
   确认不再触发 `C_DRIVE_CACHE_WARNING` 且 `C:` 可用空间恢复安全水位。

### 迁移完成后的大文件收尾
- 缓存安全迁至 `D:` 盘后，把重型片头 **`00~03` 无损原片**、匹配 **`.wav` 音效**、`studio-medium.png` 等大素材及重型归档逐步移入 `G:\我的云端硬盘\AI项目归档\02_素材库\和奥堂\R6.3_视频母库\03_栏目包装与片头母带\`（写盘前先跑 `python tools/drive_vault.py --guard-write --bytes <字节数>` 确认安全水位 `>= 2.0 GiB`）。
- 上传同步完成并按 `整理与归档规范` 校验后，在 `G:` 盘对应大文件/目录右键 → 离线访问 → **勾选“仅在线（Online only）”**，既保留云端无损母本，又不长期占用 `D:` 盘缓存！
- 完成后运行 `python tools/sync_drive_manifest.py --sync` 更新母库清单与轻指针。

---

## 四、手机随手攒真机图库闭环（让 `R` 类软件越用越像）

你日常逛店、点单、用微信或看飞书/美团/瑞幸页面时，随时用手机拍照或原生截图，按这 4 步即可直接变成 Codex 的优先参考素材：

1. **手机拍/截真图**：保存清晰原图（微信群早报、私聊报价、美团商家、瑞幸点单、飞书/Notion/POS 界面，支持 `.png / .jpg / .jpeg / .webp`）。
2. **手机直接投进云盘**：打开手机 **Google Drive App**（确认账号为 **`24***@qq.com`**），上传原图到 `AI项目归档 / 02_素材库 / 和奥堂 / R6.3_视频母库 / 01_真机UI实截母库 / 各行业真机自采投递区 /` 对应分类目录（通用微信聊天图可投进 `手机真微信实截/`）：
   - `01_零售便利与五金`
   - `02_餐饮茶饮咖啡`
   - `03_美业理发与到店预约`
   - `04_生鲜农产与档口批发`
   - `05_家政维修改衣与工单`
   - `06_企业微信与飞书Notion桌面表`
3. **本机一条命令刷新指针**：回到电脑等 Drive 桌面端索引同步后，执行：
   ```powershell
   python tools/sync_drive_manifest.py --sync
   python tools/sync_drive_manifest.py --check
   ```
4. **下次同行业 Codex 自动优先参考**：执行 `python tools/query_r_ui_archetype.py "<行业关键词>"` 时，输出 JSON 的 `drive_real_ui_refs` 与 `view_image_targets` 会自动带上你在对应行业目录投递的真机图路径，Codex 优先调用 `view_image` 对标还原，确保每期 UI 真机感持续进化且绝不撞脸！

---

## 五、R6.3 核心命令速查卡（一字不差直接复制）

```powershell
# 1. 云盘母库健康与 C 盘水位巡检（含写入前 2.0 GiB 安全水位拦截）
python tools/drive_vault.py --health
python tools/drive_vault.py --health --self-check
python tools/drive_vault.py --guard-write --bytes 1048576

# 2. 云盘清单 <-> 仓库轻指针双向同步与一致性校验
python tools/sync_drive_manifest.py --sync
python tools/sync_drive_manifest.py --check

# 3. 检索行业 UI 原型（自动挂接云盘真实微信/行业自采截图 view_image_targets）
python tools/query_r_ui_archetype.py "<行业关键词>"
python tools/query_r_ui_archetype.py "便利店 店务群 早报"
python tools/query_r_ui_archetype.py --self-check

# 4. 4400万种参数化多流派 UI 积木配方抽取（小程序必跑）
python tools/compose_ui_recipe.py --episode E04 --query "<行业动作关键词>"

# 5. Google Flow（25,000/月）与 Flow Music（30,000/月）预算报表 & BGM 母带复用检索
python tools/media_ledger.py budget-report
python tools/media_ledger.py search-bgm
python tools/media_ledger.py --self-check

# 6. 传统五大视觉模块门禁与源码/流水线自检
python tools/check_r_sim_clean.py --self-check
python tools/check_r60_plans.py
python tools/align_sfx_words.py --self-check
python pipeline/test_pipeline.py
python agent-workflow/scripts/test_workflow.py
```

---

## 六、不退让的 R6.2/R6.3 五大视觉模块红线速览

升级双擎架构**不放宽任何一条内容与视觉铁律**：
- **① `D` 真实新闻/人物**：点名真事即强制 `≥3` 真实公开来源候选截取并标出处角标，禁 AI 生图假冒。
- **② `R` 逼真软件仿真**：必跑 `compose_ui_recipe.py`（4,400 万种组合，6 大设计流派）＋ `query_r_ui_archetype.py` ＋ `view_image` 前后双门禁 ＋ **真 iPhone `375pt×2.88` 微信像素铁律**（`46–48px` 字严格一行 `13–14` 字、`114×114px` 头像、`border:0` 无框输入、无假绿底群机器人、口播称呼不打码、双支付隔离）＋ **中国大陆 7 大本土化铁律**（正脸 `≤4%` 仅工牌、默认灰头像 `12%–15%`、多元流派 `82%+`、微信备注名、口语禁英文逗号与 `kg`/`.99`/`+ Tax`/`AM·PM`/`LTE`、松弛标点）＋ `check_r_sim_clean.py` 全过。
- **③ `A` Claude 零预设动画**：物理隔离、零风格举例词、1 主控 + N 并行子智能体 + 1 独立盲审、词级 0 帧误差 SFX。
- **④ `G` 超现实 3D 奇观**：`0.0s` 首帧即奇观，9:16 同尺寸首尾编辑，触发接触＋物理结果双闭环，单向不可逆物理状态差，每条提示词 `≥200` 纯中文字符零工程词污染，`G01` 完整 `6s`、其余 `≥4.0s`。
- **⑤ `P + PIP` ＋ `B` ＋ `-16 LUFS`**：全屏 `P` 锁死 `15%–35%`（单次 `≤12s`），核心槽 `≥3` 处 `pip_window` 小窗（累计 `≥15%`，`y≤1420`），`P+PIP ≥ 35%` 且连续无真人 `≤60s`；官方 4 支片头禁入 `[0,450)`，片尾末 5s 真人后默认必接 `4.5s` `00_账号片头`；统一 `x540/y1536` 字幕避让 `y1440–1640`；整条成片主音轨标准化至 **`-16 LUFS`（真峰值 `≤ -1.0 dBTP`）**。
