---
name: he-aotang-claude-handoff
description: Use when preparing, checking, or verifying R6.4 silent A-slot animations (GPU-accelerated multi-medium deep-carving with paired Maker + Aesthetics-Verifier agents) and frame-numbered visual events for the Codex score.
---

# 和奥堂 R6.4 视频与 Claude 精雕双 Agent 交接规范

保持“锁死工程坐标契约、解除独显算力封印、100% 放开大师级视觉表现创造、严锁制作与精雕验收双 Agent 物理独立闭环”的核心原则。用户当次要求优先。

## 一、双轨分工与 GPT（Codex）派单/审片三条死纪律

GPT（Codex）担任全片总导演：完成原片去口误与锁帧（`base.mp4`）、按 **2+1 双轨制**（`story_host` 一二档竖屏 `9:16` 双主播轨 ／ `mastermind_desk` 第三档主脑不出镜 `16:9`·`4:3` 横屏实机轨，全员 `≤4:30`）排布模块、执行 `D` 真实实证、`R` 高逼真软件仿真/真机桌面录屏、`G` 奇观视频，并在回收素材后完成小窗裁切嵌回、末句最后 `1.2s` 叠品牌微角标零断崖收刀、统一字幕与 `-16 LUFS` 响度标准化总装，以及按 **封面 2.0（`3:4 + 4:3` 双封）** 出封面并通过 `check_publish_pack.py` 机审。

Claude 作为 **2D / 2.5D / 3D 视觉动态设计大师**，全权负责 `A` 槽原创精雕无声动画及视觉事件帧号表：
1. **零具体物件锚定 ＋ 派单严禁缩水**：
   - GPT 填写任务表时只写完整口播原句、准确帧槽 `[start,end)`、核心商业/技术逻辑、数字口径、邻镜防撞意象说明与 `pip_window` 小窗坐标（`mastermind_desk` 轨无小窗），**绝不替 Claude 写任何具体道具或画法举例词**；
   - GPT 投递的每份任务单**必须原样附带 [Claude任务模板](../../03_任务与验收模板/Claude动画与BGM任务模板.md) 第 5 节完整硬契约**，严禁把任务称为“无声 2D 动画 / 二维动画”，投递前必跑通 `python tools/check_claude_brief.py <任务单.md>` 门禁！
2. **多路物理绝缘并行 ＋ 独显全开 ＋「1 精雕师 ＋ 1 精雕验收官」双 Agent 死磕**：
   - 允许按本机外星人独显算力（i9 + 32GB + RTX 3080 16GB）同时开 `2–4` 路并行推进，但**每一路、每一槽必须在全新独立空目录从零构建**，严禁向上扫描父目录旧工程或建立任何跨篇/跨槽共用简笔画组件库（如 `heaotang_anim` / `kit.js`）；
   - 强制开启独显 GPU 硬件加速（如 `--enable-gpu --use-angle=d3d11 --ignore-gpu-blocklist` / `--gl=angle`，禁退回 CPU 软渲染），先由总导演亮明本片各槽互不重样的表现手法，再按每一单元配齐 **「1 名专职精雕制作 Agent ＋ 1 名独立精雕美学验收 Agent」**，追求电影级光影层次、真实材质肌理、物理碰撞重量感与镜头景深呼吸感，美术不过关直接打回重雕，**严禁将精雕意见降级为 `nice_to_have` 放水**。
3. **GPT 严禁催工放水 ＋ 回收必过实片画质门禁**：
   - GPT **绝对禁止**向 Claude 发送“合格即交、结束优化、无需额外增开打磨轮”等催工降标指令；
   - 收到 Claude 回交的 MP4 后，GPT 必须逐槽抽帧调用 `view_image` 核查真实画质——凡出现扁平火柴人/简笔画小人、跨槽套模或廉价粗糙画面，严禁签 `accepted: true`，必须立即退回 Claude 重雕！

## 二、字幕带、小窗专门开口与零采样误差音频契约

1. **统一字幕带**：`9:16`（`1080×1920`）口播字幕由 GPT 最后统一压在中心 `x540 / y1536`（隐形避让安全区 `y1440–1640`；`16:9` 横屏压在底部安全区，严禁 Claude 渲染可见占位框或遮罩块）。
2. **知识点人物小窗开口（仅 `story_host` 轨）**：一二档核心知识点段落至少规划 `3` 处小窗开口（`rect/square/circle`，累计 `≥15%`，底边死锁 `bottom_y ≤ 1420`）。Claude 留出自然景深净空，GPT 总装时从 `base.mp4` 对应时间码裁切真人嵌入；第三档 `mastermind_desk` 全片无真人小窗。
3. **交接验收**：用 `ffprobe` 确认各 A 槽 MP4 只有视频流（`-an`），逐项比对事件表的本地帧和全局帧，并完成 `view_image` 精雕画质抽帧签收。Codex 将事件与口播词轴对齐，使用 `Lyria 3 Pro` 分幕曲及 `Get stems` 分轨制作母带，48 kHz 下每帧 1,600 采样，响度 `−16.0 ± 0.2 LUFS`、真峰值 `≤ −1.1 dBTP`。

填写 [Claude任务模板](../../03_任务与验收模板/Claude动画与BGM任务模板.md)，派单前必跑 `python tools/check_claude_brief.py <任务单.md>`，成片以 `python tools/check_r60_plans.py`、`python tools/check_publish_pack.py` 及 [回交验收清单](../../03_任务与验收模板/回交与成片验收清单.md) 核验。
