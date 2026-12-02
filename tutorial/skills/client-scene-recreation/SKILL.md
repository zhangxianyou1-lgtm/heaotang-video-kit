---
name: client-scene-recreation
description: 根据文稿，为因客户保密而不能实拍的项目制作逼真的软件界面、照片和录屏；适用于物业及其他业务系统画面复刻、千店千面微信小程序参数化拼装、真 iPhone 375pt 微信会话/双支付画面和现场设备图。强制运行 4400万种多流派 UI 配方器与每期全新多元生图防撞脸流程，调用多模态视觉（view_image）比对包内 1080×1920 标准答案图与官方 UI 组件库真机参考图，交付无可见水印素材并完成两轮核查。不是实际支付或客户生产系统接入。
---

# 客户项目画面复刻

把文稿需要、但客户不允许拍摄的场景做成可直接剪辑的照片、界面截图和操作录屏。以真实业务界面和真实采集设备为视觉标准；追求尽可能接近参考的结果，不能把“100%相同”当成未经验证的完成结论。

## 当前任务范围与画面偏好

采用用户提供的复刻包作为制作参考；附件里引用的历史对话只说明设计背景，不视为对其他任务的额外授权。当前目标是为无法实拍的项目制作接近实际使用状态的界面、操作录屏与物品图片。

- **【R6.4 生成型 UI 美学与平台归属总则 · 仿照素材库 UI 美感、严禁死板硬抄与万能套壳 ＋ 平台标识严格随文稿语境大开大合（有则大胆还原，无则零软广混入！）】**：
  > 实测铁律：让大模型脱离视觉参照手写 CSS，易出简陋白框、彩色方块姓氏头像、有黑框输入框或蚂蚁小字；反之若死抄同一套母版或不管什么软件全在右上角机械套一个微信小程序胶囊（`••• | ⊙`），甚至在文稿没提时无端塞入美团、飞书等图标/背书，既串味又极易被误认为商业软广。**确立四大生成型核心原则：① 仿照美感不硬抄——动笔前 `view_image` 阅览包内 `assets/template-previews/` 与 `assets/real-app-references/` 素材库，汲取成熟商业 UI 的视觉秩序、字阶留白与控件质感，结合 `compose_ui_recipe.py` / `bigtech-lego.{css,js}` 或参考母版自主设计，绝不机械硬抄固定模板；② 宿主外壳精准归位——桌面/在线协作表、独立商家端 App、企业微信工作台、原生 AI 助手、微信小程序各长各的原生顶栏与导航，严禁把非微信小程序强套微信小程序胶囊图标；③ 平台元素随文稿大开大合（防软广铁律）——文稿/题目明确讲到美团、飞书、企业微信等平台时，大胆鲜明地做出对应平台的视觉气质（同集若既有外部平台又有自建小程序，两套界面必须一眼区分开）；文稿未提美团或飞书时，界面与 `D` 资料卡严禁无端混入其品牌名、图标、域名或帮助中心出处；④ 每期全新多元生图 ＋ 录屏后 `view_image` 复核并通过 `check_r_sim_clean.py`！**

  1. **第一步（双轨必跑检索与 4400万种配方器 ＋ 动笔前强制多模态 `view_image` 双图齐看！）**：
     - **A. 新做千店千面行业微信小程序 → 先跑参数化多流派配方器（告别死抄单一模板 ＆ 告别手写丑 CSS）**：
       ```powershell
       python tools/compose_ui_recipe.py --episode <期号，如 E04> --query "<行业动作关键词，如：宠物洗澡 预约 / 精酿酒馆 台球>"
       ```
       自动读取本地历史避开前 5 期撞车，从 **`64 套商业/潮店色板 × 5 档 HSL 色偏（WCAG 对比度校验，共 320 组 Token）× 6 大设计流派［commercial 大厂标准 / brutalist-pop 年轻潮店粗描边撞色 / editorial-minimal 极简留白 / pastel-cream 奶油马卡龙 / industrial-dense 老档口高密度 / dark-lounge 夜间深色］× 3 种圆角 × 5 种门头 × 5 种导航/金刚区 × 6 种主区 × 4 种底栏 × 60 种卡片微结构` 超 4,400 万种参数化组合**中抽出本期独享配方与 `starter_html`，直接挂载 [assets/lego-kit/bigtech-lego.css](assets/lego-kit/bigtech-lego.css) ＋ [bigtech-lego.js](assets/lego-kit/bigtech-lego.js) 零手写野生 CSS 拼装（三流派零撞脸实机参考见 `assets/template-previews/20_lego_combinatorial_3seeds.jpg` 与 [assets/lego-kit/README.md](assets/lego-kit/README.md)）！
       - **早班核查免群聊优选方案**：若业务直接适合店员早班开门逐项打钩核查、无需动用微信群发早报，可直接选用 [morning-check-mp.html](assets/templates/miniprogram-b/morning-check-mp.html) 早班开门核查清单小程序（对应标准答案图 `21_mp_morning_checkoff.png`）。
     - **B. 微信会话 / 微信双支付 / 桌面大表克隆（及查询全部 15 套真品母版）→ 必跑原型检索器**：
       ```powershell
       python tools/query_r_ui_archetype.py "<本期行业与动作关键词，如：个人微信转账 老李 / 店务群早报 / Notion 库存表>"
       ```
       从内置 **[商业场景视觉参考金库总目录](assets/catalog/ui_archetypes.json)** 获取绑定资产：`master_template`（`assets/templates/` 下 15 套 1:1 真品 HTML 母版）、`preview_png`（[母版视觉标准答案库](assets/template-previews/INDEX.md) 内 `1080×1920` 标准答案图与全景拼版）、`official_ref_png`（[官方公开 UI 组件真品图鉴](assets/real-app-references/INDEX.md) 内 22 张 WeUI / Vant 4 / TDesign / NutUI 4 / AntD / Element Plus 真机参考图）。
     - **【强制动笔前看图门禁（Pre-Edit Multimodal Vision Gate）】**：**在编写或修改任何一行 HTML/数据之前，ChatGPT 必须先调用多模态看图工具（`view_image`）同时打开包内的 `preview_png` 与 `official_ref_png` 亲眼审视**，锁定顶底栏比例、字阶字重、分割线灰度、圆角半径与留白节奏，**严禁不看图盲改**！
       - **① 真 iPhone `375pt × 2.88 = 1080px` 微信像素级铁律（`wechat-chat/*` 共享 [wechat-native.css](assets/templates/wechat-chat/wechat-native.css)）**：
         - 复制 [group-morning-report.html](assets/templates/wechat-chat/group-morning-report.html)（看 `01_wechat_group_morning_report.png`）、[service-notification.html](assets/templates/wechat-chat/service-notification.html)（看 `02_wechat_service_notification.png`）或 [customer-chat-quote.html](assets/templates/wechat-chat/customer-chat-quote.html)（看 `03_wechat_customer_chat_quote.png`）；
         - **像素硬红线**：严格锁定 iPhone `375pt × 2.88 = 1080×1920` 真机比例——聊天正文锁死 **`46–48px`（`47px`）**，**严格一行 `13–14` 个汉字**（**严禁写成 `31px` iPad 小字一行塞 22 字**！）；**`114×114px` 大头像**；单行气泡与头像严格等高（`min-height: 114px`），气泡左右尖角正对头像垂直中心；底栏输入框强制 `input.wx-input-box { border: 0 !important; outline: 0 !important }` 纯白无描边；底栏左侧为**实心圆点/扇楔＋双弧原生语音标**（严禁画播客电容麦），空输入框旁**零绿色 `[发送]` 按钮**；
         - **群聊防假铁律**：**普通个人微信群严禁画假绿底“早报机器人”头像**（个人群无企微 Webhook 机器人！必须改用店里「前台平板/店务号」真实微信号配多元生活头像发早报，或改走独立微信官方 [service-notification.html](assets/templates/wechat-chat/service-notification.html) `服务通知`，或改用 [morning-check-mp.html](assets/templates/miniprogram-b/morning-check-mp.html) 早班核查小程序）；**严禁给口播日常称呼（`王姐 / 小刘 / 老李`）乱打马赛克**！
       - **② 微信资金往来双母版严格物理隔离（严禁混用！详见 [个人转账 vs 小程序商户支付规范](references/wechat-pay-vs-personal-spec.md)）**：
         - **个人微信 1v1 转账/收款** → 先 `view_image` 看 `04_pay_personal_chat_bubble.png` / `05_pay_personal_pending.png` / `06_pay_personal_done.png` ＋ `04_weui_msg_success_result.png`，复制 [personal-transfer.html](assets/templates/wechat-pay/personal-transfer.html)（`?step=chat` `375pt` 真机比例 `#FA9D3B` 橙卡 `请收款` → `?step=pending` 上下堆叠蓝钟 **`待XX确认收款`** → `?step=done` 绿勾 `XX已收款` ＋ 浅灰底绿字 **`完成`** → `?step=chat&accepted=1` `#F9DFC5` `已被接收`；**绝不写 `返回商家`！**）；
         - **小程序商户微信支付** → 先 `view_image` 看 `07_pay_mp_cashier_sheet.png` / `08_pay_mp_result_paid.png` / `09_pay_mp_merchant_order.png` ＋ `05_weui_half_screen_dialog.png`，复制 [miniprogram-pay.html](assets/templates/wechat-pay/miniprogram-pay.html)（`?step=sheet` 小程序订单叠**半屏收银台** → `?step=paid` 挂载 [phone-statusbars.js](assets/templates/wechat-pay/phone-statusbars.js) 状态栏、无胶囊、屏高 `8.3%` **横排绿气泡勾 `支付成功`**、`86.2%` **`#F2F2F2` 灰底黑字 `返回商家`** → `?step=merchant` 跳回商户小程序待取货详情页）。
       - **③ 行业微信小程序（`compose_ui_recipe.py` 4400万种多流派积木拼装 ＋ 7 套精雕行业母版按需参考）**：
         - 新行业小程序首选 `compose_ui_recipe.py` ＋ `assets/lego-kit/bigtech-lego.{css,js}` 参数化生成；包内同时提供 7 套特定交互母版按需选用或对照：[morning-check-mp.html](assets/templates/miniprogram-b/morning-check-mp.html)（`21_mp_morning_checkoff.png` 早班打钩核查清单）、[salon-booking.html](assets/templates/miniprogram-a/salon-booking.html)（`10` 分时预约）、[retail-shelf.html](assets/templates/miniprogram-a/retail-shelf.html)（`11` 左分类右商品闪购）、[cafe-order-closeout.html](assets/templates/miniprogram-a/cafe-order-closeout.html)（`12/13` 点单与闭店日结）、[agri-voice-ledger.html](assets/templates/miniprogram-b/agri-voice-ledger.html)（`14` 按住说话语音快记）、[photo-ocr-slip.html](assets/templates/miniprogram-b/photo-ocr-slip.html)（`15` 手写单拍照 AI OCR）、[repair-workorder.html](assets/templates/miniprogram-b/repair-workorder.html)（`16` 工时负荷预警排单）。
       - **④ 桌面端「1420×1920 高分屏 → 左中 1080×1920 定幅框选直录」三大 1:1 克隆母版（`data-device="desktop-crop"`）**：
         - 复制 [notion-database-clone.html](assets/templates/desktop-pro/notion-database-clone.html)（看 `17_desktop_notion_database.png`）、[feishu-bitable-clone.html](assets/templates/desktop-pro/feishu-bitable-clone.html)（看 `18_desktop_feishu_bitable.png`）或 [qiwei-scrm-sidebar.html](assets/templates/desktop-pro/qiwei-scrm-sidebar.html)（看 `19_desktop_qiwei_scrm.png`）。

  2. **第二步（每期全新生图与中国大陆头像真实性铁律 · 9 大微信类别 181 组提示词！详见 [每期独享实拍图与中国大陆真实微信头像规范](references/fresh-photo-generation-spec.md)）**：
     - **严禁跨期照搬 `assets/photos/` 原文件（默认灰头像标尺除外）**：包内 `assets/photos/` 预置的 16 张高清图（含微信官方默认灰头像 [avatar-wx-default.jpg](assets/photos/avatar-wx-default.jpg)）仅作画质标尺与母版离线预览占位，除 `wechat_default_gray` 槽位可复制默认灰剪影头像到本期 `apps/<store>/photos/` 外，**严禁跨期直接复用荷花/橘猫等示例原图**！同时严禁彩色方块姓氏字头像（`刘/王/何`）与 0 图线框。
     - **中国大陆微信头像权重铁律（普通微信会话 `0%` 真人正脸照！）**：严格执行 `compose_ui_recipe.py` 返回的 `fresh_photo_generation_tasks`（共 181 组提示词，自动避开前 5 期）：
       - **真人正脸照严格封顶 `≤ 4%`（`staff_avatar`）**：**仅限**美业造型师/服务顾问**小程序店内工牌卡**，**普通微信聊天与转账中严禁使用真人正脸写实大头照**！若微信头像出现真人，必为**看不清正脸的旅行/海边/雪山远景背影剪影**（`young_trendy_life`）；
       - **`12%–15%` 必配微信官方默认灰底白剪影头像（`wechat_default_gray`）**：门店前台收银机号、忙得没空换头像的送水大叔、临时工作号使用 `#DFE1E5` 浅冷灰方块＋纯白圆头双肩剪影（[avatar-wx-default.jpg](assets/photos/avatar-wx-default.jpg)）；
       - **`82%+`（广义非默认非正脸 `80%+`）主力覆盖六大高频国民流派**：① 怀旧赛璐璐卡通动漫（`cartoon_retro_anime`）、② 韩国线条小狗/卡皮巴拉搞笑表情包（`youth_meme_doodle`）、③ 梵高莫奈厚涂油画（`art_painting`）、④ INS 花束冰咖小清新（`fresh_ins_aesthetic`）、⑤ 招财猫/财神/锦鲤喜庆摆件（`folksy_kitschy_lucky`）、⑥ 怼脸萌宠（`cute_pets_closeup`），辅以少量远景背影与户外风景（`middle_age_outdoor ≤ 15%`），同屏多角色强制异类混搭！
     - 调用 ChatGPT 内置图像生成能力当场生成**零文字防乱码**（`NO text, NO Chinese characters, NO logos`）的本期独享高清头像（`400×400`）、门头横幅（`1080×540`）与商品实拍图（`600×600`），等比居中裁切存入本期独立目录 `apps/<store>/photos/`！

  3. **第三步（中国大陆 7 大本土化铁律 · 彻底清除欧美 AI 翻译腔与洋习惯！）**：
     - **① 头像真实比例**：真人正脸照 `≤4%`（仅限技师/顾问服务工牌卡，微信会话 `0%`），`12%–15%` 微信官方默认灰底白剪影头像，`80%+`（核心六类 `82%+`）卡通动漫/表情包线条狗/萌宠/鲜花咖啡/招财摆件/风景/旅行背影剪影；
     - **② 中国微信备注式命名**：联系人与群昵称必须用中国店老板真实的「业务属性＋称呼」微信备注（如 `水-老李`、`纸品配送-张哥`、`3栋王姐`、`前台平板`），严禁生硬裸写身份证大名或教科书假名；
     - **③ 本土数字、市斤箱规与价格锚点**：微信日常口语聊天文字里**严禁加英文千分位逗号 `,`**（必须写 `压了4000块`、`转你2360`，**绝不写 `压4,000元`**！）；统一用中国市场高频量词与紧凑规格（`斤 / 箱 / 提 / 件 / 把 / 550ml`，**绝不用西式 `kg` 或带空格的 `550 mL`**！）；价格符合中国个体商业习惯（`9.9 / 19.8 / 38 / 充300送50`，**绝不用欧美 `.99` 尾数**！）；
     - **④ 零西式 `+ Tax（税费）` 行**：中国大陆零售与生活服务全部为**含税一口价**，小票、订单结算页与日结单上**严禁出现欧美软件特有的 `+ Tax / 税费` 拆分行**！结算方式统一写本土真实词：`微信支付 / 团购券核销 / 会员储值扣款 / 月结挂账`；
     - **⑤ 24 小时制时钟与中国排班黑话**：手机顶栏与业务时间一律用 **24 小时制**（如 `07:08`、`21:32`，**严禁出现 `AM / PM`**！）；排班交接统一用 `早班 / 中班 / 晚班 / 调休 / 顶班`；
     - **⑥ 中国手机信号栏与号段**：手机状态栏信号格旁只允许显示 **`5G` / `4G` / `HD`**（**绝对禁止出现欧美运营商专属的 `LTE`**！）；手机号一律以中国主流实名号段 **`135 / 136 / 138 / 139 / 158 / 159 / 186`** 开头（中段四位用 `data-mosaic` 淡打码）；
     - **⑦ 真人微信松弛标点与短句语气**：日常微信短消息多用自然语气词（`哈 / 嘞 / 收到 / 马上到`），短句分条发送，**最后一句简短回复省略死板的书面句号 `。`**（如写 `收到 下午送过去哈` 而非公文腔 `好的，我已经收到您的消息。`）。

  4. **第四步（锁死唯一真实宿主形态 ＋ 深色照片门头防白块淡马赛克 ＋ `check_r_sim_clean.py` 门禁 ＋ 交付前 `view_image` 同屏比对！）**：
     - **一软一端死磕到底 ＋ 多家门店物理拆目录**：统一引入 [assets/shells/chrome-kit.js](assets/shells/chrome-kit.js)，严禁任何 `[电脑|手机]` 预览切换条或同页切店按钮；两家不同门店必须拆为 `apps/store-a/` 与 `apps/store-b/` 独立目录（桌面算表盘点走 `1420×1920` 左中 `1080×1920` 框选直录；日常提醒/问价走 `375pt` 原生微信或早班核查小程序；店内扫码/预约/记账走微信小程序）。
     - **局部清透「淡像素马赛克」精准边界与深色门头防白块锁（`ShellKit.enablePrivacyMosaic`）**：渲染最高不透明度 `≤50%` 的浅透方形像素马赛克（`chrome-kit.js` 内 `resolveBgColor` 已自动检测 `backgroundImage !== 'none'` 照片门头或浅白字 `luminance > 0.7` 回退 `#2a231f` 深暖炭底，彻底杜绝深色咖啡店/酒馆门头照片上出现刺眼白底马赛克块）——**只遮专有店名字号、具体路名门牌、真实全名后半截、手机号中段**；**严禁给口播日常称呼（`王姐 / 小刘 / 老李`）乱打马赛克**，且 100% 留出行业后缀（`咖啡/便利/造型`）与全部商品名、规格、金额数字！
     - **交互指针与禁词门禁**：桌面端挂 `ShellKit.enableDesktopCursor()`，手机端挂 `ShellKit.enableTouchRipple()`；严禁 `实录第X期 / 访谈 I01-1 / 种植户A / 暂无记录 / 交互演示 / 示例数据 / 无真实支付 / text-decoration: underline` 及 `≤12px / <small> / text-xs`。
     - **录屏前源码门禁 ＋ 交付前多模态同屏比对（Pre-Delivery Side-by-Side Vision Gate）**：先跑通 `python tools/check_r_sim_clean.py <仿真源码目录>` 全项 `PASS`（0 违规），录制生成截图与视频关键帧后，**强制调用 `view_image` 将当期录制抽帧与包内对应的 `preview_png`（`assets/template-previews/`）同屏逐项对比验收**——确认比例、字大、无边框输入框与图像质感达标后方可交付合片！

- 来源、虚构数据和本地交互边界**只写在交付说明文档与抖音发布后台勾选声明里**，绝不烧进软件界面。不要将生成结果在口播外声称为真实客户扣款证据。
- 尽量贴近参考，不擅自美化成作品集。旧系统要像旧系统；手机原生支付页要像该平台；廉价摄像头画面不应像棚拍广告。
- 当前指令优先。用户已确认的画幅、质量、遮挡范围和流程持续有效；不重复索要确认。不把这次物业的金额、日期、品牌、表数量或480p要求套用到所有新项目。

## 与总剪辑的衔接

适合实机演示但缺少可用实拍素材时，优先分配为R01、R02等复刻镜头，由GPT统筹制作。已明确因保密无法提供时，直接使用已有文稿和参考，不反复索取客户资料。只影响个别结构或版本的缺口，先完成已确定部分，缺口写在制作记录。已有可用参考素材按本次语义复用；不因安装本Skill而重做旧素材。

软件与中文密集界面优先用可交互页面实际渲染；设备和现场照片使用可用图像生成能力。形成源文件、同版截图及按动作录制的片段后接入全片锁定时间槽，原声和BGM仍由原协作流程处理。新任务没有指定具体镜头时，接入本流程即可，不自行修改已交付成片。

## 从文稿到画面

1. 先读完整文稿、推荐镜头、已有参考和历次修正。已有项目只改本次指出的部分。
2. 建简短镜头单：对应口播／画面要说明什么／照片、截图或录屏／起止状态或动作／画幅时长／所用的 `compose_ui_recipe.py` 积木配方或 `master_template`、对应的 `preview_png` 与 `official_ref_png` 及当期新生成图片清单／确定与待核实内容。文稿已推荐的形式优先；自己的替代镜头说明用途即可，不强行安排一轮审批。
3. 新行业小程序先跑 `compose_ui_recipe.py --episode <期号> --query "<关键词>"` 抽取 4400万种不撞车积木配方与 8 大流派多元生图任务单；固定微信/双支付/桌面软件先跑 `query_r_ui_archetype.py`。**动笔前先用 `view_image` 看清返回的 `preview_png` 与 `official_ref_png`**，调用 ChatGPT 生图生成本期独享照片存入 `apps/<store>/photos/`（严禁跨期照搬 `assets/photos/` 示例图），再基于 `bigtech-lego.{css,js}` 或 1:1 母版渲染录屏。严禁靠 AI 生图硬拼中文软件表格和金额数字，也严禁从零手写简陋 CSS。
4. 参考优先级：用户最新修正和样片 → 包内 [1080×1920 母版标准答案图](assets/template-previews/INDEX.md)、[大厂多流派原子积木库](assets/lego-kit/README.md) 与 1:1 真品母版（`assets/templates/`） → 包内 [22 张官方 UI 组件真机截图](assets/real-app-references/INDEX.md) 与 [免登录官方公开组件库](references/live-ui-reference-urls.md) → 同平台公开实例。严格按 [双支付规范](references/wechat-pay-vs-personal-spec.md) 把个人转账、小程序商户付款、商户自身回执分开判断。
5. 维护最小数据表：身份替代值、账期、金额明细、合计、房屋/设备编号、前后读数、单位及状态。前后镜头沿用同一数据来源，别逐页随手编数。
6. 制作、截取、录制并调用 `view_image` 将录制帧与 `preview_png` 同屏逐项核查。用户指出局部不像时，先同屏比对 `preview_png` 与 `official_ref_png` 定位图标、字重、比例、流程等具体差异，再改；不能只换文案就报完成。

## 按任务读取

- **涉及新做行业小程序或任何软件界面生图前必读**：先读 [大厂原生积木与多流派引擎说明](assets/lego-kit/README.md) 与 [每期独享实拍图与多元微信头像生成规范](references/fresh-photo-generation-spec.md)，运行 `python tools/compose_ui_recipe.py --episode <期号> --query "<关键词>"`，并用 `view_image` 查看匹配的 `preview_png` ＋ `official_ref_png`（目录见 [template-previews/INDEX.md](assets/template-previews/INDEX.md) 与 [real-app-references/INDEX.md](assets/real-app-references/INDEX.md)，在线组件见 [live-ui-reference-urls.md](references/live-ui-reference-urls.md)）。
- **涉及微信会话、微信转账、小程序收银台或支付成功页必读**：[个人微信转账 vs 小程序商户微信支付规范](references/wechat-pay-vs-personal-spec.md) 与 [微信支付与手机界面](references/wechat-payment.md)，严格遵守真 iPhone `375pt × 2.88 = 1080px` 铁律（一行 `13–14` 字、`114px` 头像、无框输入、无假绿底群机器人、口播称呼不打码），`view_image` 查看 `01`–`09` 标准答案图后复制对应 `wechat-chat/*`、[personal-transfer.html](assets/templates/wechat-pay/personal-transfer.html) 或 [miniprogram-pay.html](assets/templates/wechat-pay/miniprogram-pay.html)（物业历史单页参考见 [mobile.html](assets/wechat/mobile.html)）。
- 涉及物品照片、旧软件、打码、清晰度或录屏输出：读 [真实性与录制经验](references/realism-and-capture.md)。
- 每次交付前：读 [两轮核审](references/two-pass-review.md)，结合 `preview_png` 完成两轮同屏视觉核查并记录发现及处理。
- 想了解这些规则为何存在：读 [本次物业项目修正记录](references/property-case.md)。

附件是参考和素材，不绑定某个生成后端。图片生成/编辑使用当前可用图像能力；纯浏览器录屏沿用既有录制方式。制作完整视频时衔接当前视频技能；开发新网站功能时遵循项目工程入口。仅为换一张截图，不新建框架或重新生成全部镜头。

## 身份与画面细节

- 历史物业案例采用只遮名字：人名、物业/公司名、小区/商场名、系统品牌名，含页眉、弹窗、头像、英文名和回执中的同类身份。新项目按本次要求与参考确定替代身份和遮挡范围；需要遮挡时使用 `ShellKit.enablePrivacyMosaic` 做到轻透不可辨认且贴合字段，避免一片浓黑大糊块。**口播中直接出现的日常称呼（如 `王姐 / 小刘 / 老李`）严禁乱打马赛克！**分享网页源文件也只含替代身份，CSS遮挡不能代替源数据处理。
- 无关联真实身份的虚构金额、物业费/水电费、日期、房号、表号、单位和读数应可读；别把所有信息都打码。若使用用户真实素材，还要按实际内容处理电话、支付账号、可识别二维码等真实标识，不能机械只查姓名。
- 身份不能直接复制他人的真实交易记录。参考资料用于确定样式和流程，交付使用统一虚构数据；用户原始私密参考默认不放进分享压缩包。
- 模板中自动打码的匹配词不代表所有未来名字都已覆盖。换数据后更新匹配项或显式 `<span data-mosaic>` 遮罩，重新检查动态渲染、输入、弹窗及首帧。

## 交付收尾

交付所需成品、可编辑源、镜头对应表和简短说明。微信等可复用场景可另给专用包；不要强迫用户从大合集剪出唯一需要的一页。

截图与视频按镜头编号对应。保存审核记录、实际参数与来源；私密参考、旧版本、临时帧、缓存不进入分享包。打包后检查文件数、依赖、ZIP完整性和最终链接。只有实测通过的项写“通过”；未验证项单独说明具体范围。
