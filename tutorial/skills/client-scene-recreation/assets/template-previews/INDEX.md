# R6.4 商业 UI 美学参考母版与多流派积木库视觉清单 (`assets/template-previews/`)

> **生成型 UI 美学参考与平台归属铁律**：
> 1. **仿照 UI 美感，禁止死板硬抄或万能套壳**：动笔设计页面前，先调用多模态看图工具（`view_image`）打开本目录下对应的 **`1080×1920` 参考图**（以及 `20_lego_combinatorial_3seeds.jpg` 多流派对照图与 `assets/real-app-references/` 官方组件真机参考图），学习成熟商业软件的顶栏结构、字阶比例、留白节奏与配色美感。参考图是**美学与比例标尺，不是让你机械硬抄**，更严禁不管什么宿主形态（桌面大表、独立商家端、企微后台、AI 助手）都在右上角乱套微信小程序胶囊（`••• | ⊙`）。
> 2. **平台元素严格锚定文稿（防软广铁律）**：文稿明确点名美团、飞书、企业微信等平台时，大胆做出对应平台的真实视觉气质（同集内外部平台与自建小程序必须明显区分）；文稿未提时，严禁在界面或资料卡中无端混入美团、飞书等第三方品牌图标、名称或帮助中心出处。
> 2. **出片交付前必同屏比对**：Playwright / 无头浏览器录制完当期页面后，必须抽帧并与本目录对应的 `01`–`21` 标准答案图逐项比对——若出现彩色姓氏方块头像、微信 `31px` 小字塞 20+ 字、输入框黑灰边框、个人群假绿底机器人、空框绿色发送钮、下划线超链接、个人转账与商户支付混用、给口播日常称呼（`王姐/小刘/老李`）乱打马赛克、或文字裁切溢出，一律判定不合格重修！
> 3. **每期全新生图防撞脸铁律**：表中所列 `assets/photos/` 贴图仅作母版离线渲染与画质标尺参考，**严禁跨期直接照搬复用原图**；每期必须按 `compose_ui_recipe.py` 抽出的 8 大类 142 组提示词调用生图工具生成本期独享头像、门头与商品实拍图！

---

## 一、四张高分辨率全景与多流派积木总览看板（快速选型必看）

| 序号 | 看板文件名 | 覆盖范围 | 分辨率级别 | 核心核验重点 |
| :--- | :--- | :--- | :--- | :--- |
| `00-A` | `00_overview_wechat_and_pay.jpg` | `01`–`08` 真 iPhone `375pt×2.88` 微信原生会话 ＋ 个人转账三态 ＋ 小程序商户支付双态 | 高清 4×2 拼版 | 真 `375pt` 比例（`47px` 正文严格 `13–14` 字/行、`114px` 头像、`border:0` 无边框输入框、无假群机器人）；个人橙卡 `[完成]` 与 商户半屏收银台/横排绿勾 `[返回商家]` 100% 物理隔离 |
| `00-B` | `00_overview_miniprograms.jpg` | `09`–`16` 六大高频商业微信小程序母版 ＋ 商家自营订单详情 | 高清 4×2 拼版 | Retina 高清门头/商品/技师/农户实拍图；真实 `已约满` / `今日已售罄` 状态；手写送货单 5 行精准对齐 |
| `00-C` | `00_overview_desktop_workbenches.jpg` | `17`–`19` Notion 数据库 / 飞书多维表格 / 企业微信 SCRM 工作台 | 高清 3×1 拼版 | `1420×1920` 桌面画布固定左裁切 `x=1080` 自然出血 ＋ 纵向滚动条 ＋ 18 行高密度真实中文商品与客户台账 |
| `20` | `20_lego_combinatorial_3seeds.jpg` | `lego-kit/demo-seed-{a,b,c}.html` 4,400 万参数化积木引擎跨流派三变体实机对比 | 高清 3×1 拼版 | 同一套 `bigtech-lego.{css,js}` 零手写 CSS 驱动三种截然不同商业气质：`pastel-cream` 奶油萌宠护理 vs `brutalist-pop` 粗黑描边撞色汉堡潮店 vs `dark-lounge` `#121418` 夜间台球精酿馆 |

---

## 二、20 张 `1080×1920` 逐状态 1:1 视觉标准答案清单（`01`–`19` ＋ `21`）

### A. 真 iPhone `375pt × 2.88 = 1080px` 微信原生聊天与官方服务通知（`assets/templates/wechat-chat/`）

| 预览图文件 (`1080×1920`) | 对应 1:1 HTML 母版与参数 | 关联 `ui_archetypes.json` ID | 母版示范贴图（新期须全新生图替换） | 视觉防假死线（AI 看图核对项） |
| :--- | :--- | :--- | :--- | :--- |
| `01_wechat_group_morning_report.png` | `wechat-chat/group-morning-report.html` | `wechat_group_morning_report` | `avatar-cat.jpg`, `wechat-chat/avatar-doodle-pup.png`, `avatar-lotus.jpg`, `item-water.jpg` | 真 `375pt×2.88` 比例：`#EDEDED` 灰底，`126px` 顶栏死居中群名；`114×114px` 头像（含年轻店员线条小狗卡通头像与 `前台收银机` 账号，**严禁画假绿底群机器人**）；`47px` 正文严格 **13–14 字/行**；`720px` 白底小程序卡片完整露出底栏 `小程序`；`border:0 !important` 无边框输入框＋左实心扇形双弧语音标，空框绝无绿发送钮；口播称呼 `王姐/小刘` 零打码 |
| `02_wechat_service_notification.png` | `wechat-chat/service-notification.html` | `wechat_service_notification` | —（官方订阅通知矢量标） | 真 `375pt×2.88` `< 服务通知 🔍 •••` 会话；`14px` 圆角白底通知卡；左固定灰字 Key ＋ 右 `#111111` 黑字 Value；底栏 `进入小程序查看 ›` 完整不裁切 |
| `03_wechat_customer_chat_quote.png` | `wechat-chat/customer-chat-quote.html` | `wechat_chat_service` | `avatar-mountain.jpg`, `avatar-shopkeeper.jpg`, `item-bulb.jpg` | 真 `375pt×2.88` 1v1 客户私聊（无群昵称）；`114px` 等高单行 `6"` 语音条带 `#FA5151` 未读红点与左向双弧语音标；`600×600` 高清灯泡实拍消息图；右侧 `#95EC69` 带 `top:49px` 居中尖角绿气泡（13–14 字/行）与 `720px` 自提小程序卡；`border:0` 纯白底栏输入框 |

### B. 个人微信转账 vs 小程序商户微信支付（`assets/templates/wechat-pay/`）

| 预览图文件 (`1080×1920`) | 对应 1:1 HTML 母版与参数 | 关联 `ui_archetypes.json` ID | 母版示范贴图（新期须全新生图替换） | 视觉防假死线（AI 看图核对项） |
| :--- | :--- | :--- | :--- | :--- |
| `04_pay_personal_chat_bubble.png` | `wechat-pay/personal-transfer.html?step=chat` | `wechat_personal_transfer` | `avatar-mountain.jpg`, `avatar-tea.jpg` | 真 `375pt×2.88` 1v1 私聊（`114px` 头像、`47px` 正文 13–14 字/行、`border:0` 无边框输入框、口播称呼 `老李` 零打码）：`690px` `#FA9D3B` 微信橙色转账卡（双向箭头 `⇄` ＋ `¥2,360.50` ＋ `请收款` ＋ 半透明细分割线 `微信转账`；收款后传 `&accepted=1` 变 `#F9D4AC` `已被接收`） |
| `05_pay_personal_pending.png` | `wechat-pay/personal-transfer.html?step=pending` | `wechat_personal_transfer` | — | 真 `375pt` 付款方待确认页：上下堆叠 `#10AEFF` 蓝底时钟圆标 ＋ `待老李确认收款` ＋ 大号金额 ＋ `1天内朋友未确认，将退还给你。提醒对方收款`（付款方视角底部绝不出现绿底收款钮；收款方传 `&role=receiver`） |
| `06_pay_personal_done.png` | `wechat-pay/personal-transfer.html?step=done` | `wechat_personal_transfer` | — | 真 `375pt` 个人转账完成页：上下堆叠 `#07C160` 绿底对勾 ＋ `老李（*建国）已收款` ＋ 转账/收款时间 ＋ 底部浅灰底绿字 **`完成`**（严禁写 `返回商家`！） |
| `07_pay_mp_cashier_sheet.png` | `wechat-pay/miniprogram-pay.html?step=sheet` | `wechat_miniprogram_pay` | `item-water.jpg`, `item-bulb.jpg`, `item-latte.jpg` | 小程序订单结算页叠半屏白底微信支付收银台：左上 `✕`、绿气泡勾 `微信支付`、轻打码商户名、`¥48.50`、`付款方式：零钱 ›`、绿底 `确认支付` |
| `08_pay_mp_result_paid.png` | `wechat-pay/miniprogram-pay.html?step=paid` | `wechat_miniprogram_pay` | — | 1:1 微信原生商户支付结果页：安卓双卡状态栏，**无小程序胶囊**；`8.3%` 高度左右横排绿气泡勾＋`支付成功`；`25%` 高度 `¥48.50`；`86.2%` 高度 `#F2F2F2` 灰底 `#161616` 黑字 **`返回商家`** |
| `09_pay_mp_merchant_order.png` | `wechat-pay/miniprogram-pay.html?step=merchant` | `wechat_miniprogram_pay` | `item-water.jpg`, `item-bulb.jpg`, `item-latte.jpg` | 点击 `返回商家` 后跳回商户自营小程序 `已完成付款 · 待取货` 详情页：带右上小程序胶囊、取货码 `B026`、高清商品实拍缩略图与订单流水号 |

### C. 七大高频行业商业微信小程序母版（`miniprogram-a/` & `miniprogram-b/`）

> 💡 **防同质化提示**：除直接套用下述 7 套行业母版外，凡新建门店/预约/零售/点单/记账类小程序，优先运行 `python tools/compose_ui_recipe.py --episode <期号> --query "<行业动作关键词>"` 抽取 `BigTechLego` 4,400 万种参数化跨流派配方（参考 `20_lego_combinatorial_3seeds.jpg`）！

| 预览图文件 (`1080×1920`) | 对应 1:1 HTML 母版与参数 | 关联 `ui_archetypes.json` ID | 母版示范贴图（新期须全新生图替换） | 视觉防假死线（AI 看图核对项） |
| :--- | :--- | :--- | :--- | :--- |
| `10_mp_salon_booking.png` | `miniprogram-a/salon-booking.html` | `beauty_booking_slots`, `freelancer_portfolio_card` | `banner-salon.jpg`, `avatar-barber-he.jpg`, `avatar-barber-jie.jpg` | `1080×540` 暖木理发馆实景头图叠悬浮白卡；真人发型师圆头像；`3×4` 时段格同时具备黄金档置灰 `已约满` 与下午 `闲时-¥5` 橙色角标 |
| `11_mp_retail_shelf.png` | `miniprogram-a/retail-shelf.html` | `retail_shelf_catalog` | `item-bulb.jpg`, `item-water.jpg` | 美团闪购风左 `23%` 灰底分类栏 ＋ 右 `77%` 白底高清实拍商品流；`到店自提 / 30分钟闪送` 胶囊切换；底部深色悬浮备货购物车条；零下划线 |
| `12_mp_cafe_order.png` | `miniprogram-a/cafe-order-closeout.html?tab=order` | `food_tea_order` | `banner-cafe.jpg`, `item-latte.jpg` | 瑞幸 `#0022AB` 商业配色；`1080×540` 咖啡吧台头图 ＋ `600×600` 冰拿铁实拍图；含 `今日已售罄` 真实售空置灰单品与加购结算栏 |
| `13_mp_cafe_closeout.png` | `miniprogram-a/cafe-order-closeout.html?tab=closeout` | `food_tea_order`, `retail_pos_cashier` | `banner-cafe.jpg` | 店主闭店日结账本：实收营业额与出品杯数实时算毛利；预填 6 条带真实小数零头（如 `¥1,286.50 · 74杯 · 毛利 ¥975.70`）的往日流水 |
| `14_mp_agri_voice_ledger.png` | `miniprogram-b/agri-voice-ledger.html` | `agri_wholesale_ledger` | `avatar-farmer.jpg`, `avatar-lotus.jpg`, `avatar-mountain.jpg`, `avatar-tea.jpg`, `avatar-cat.jpg` | 深绿今日收购汇总看板；6 条带真实果农照片头像的过磅记录（`已结清` / `待打款`）；底部高对比翠绿 `按住 说话记一笔` 语音交互条 |
| `15_mp_photo_ocr_slip.png` | `miniprogram-b/photo-ocr-slip.html` | `ai_photo_ocr_scanner` | `slip-handwritten.jpg`, `item-water.jpg` | 上半屏 `44%` 展示 `1080×720` Retina 褶皱手写送货单照片，5 条绿色虚线框逐行对齐手写字且琥珀框精准框住连笔 `61.50` 不挡字；下半屏 `56%` 入库核对抽屉合计 `¥1,386.50` |
| `16_mp_repair_workorder.png` | `miniprogram-b/repair-workorder.html` | `tailor_repair_queue` | `avatar-advisor.jpg` | 顶部 `今日改衣工时负荷 85%（已排 11 单 / 上限 13 单）` 13 段进度条 ＋ 满负荷自动暂停接急单开关 ＋ 6 张挂衣牌工单卡（手机号中段柔和打码） |
| `21_mp_morning_checkoff.png` | `miniprogram-b/morning-check-mp.html` | `morning_shift_checkoff_mp` | `item-water.jpg`, `avatar-doodle-pup.png`（或当期新图） | 门店早班开门打钩核查清单小程序（无需微信群即可直观呈现早班巡检）：右上微信原生胶囊、SVG 环形进度环（`已完成 2/3`）、可交互打钩卡片（饮用水剩19瓶补货核对 / 90天滞销晴雨伞摆促清仓 / 老李月结货款到期核收）、4 条真实交接班记录与底部签字确认栏 |

### D. 桌面专业工作台 9:16 固定左裁切母版（`assets/templates/desktop-pro/`）

| 预览图文件 (`1080×1920`) | 对应 1:1 HTML 母版与参数 | 关联 `ui_archetypes.json` ID | 母版示范贴图（新期须全新生图替换） | 视觉防假死线（AI 看图核对项） |
| :--- | :--- | :--- | :--- | :--- |
| `17_desktop_notion_database.png` | `desktop-pro/notion-database-clone.html` | `notion_database_table` | — | 1:1 Notion Light Mode（`1420×1920` 固定截取左 `1080`）：`#FBFBFA` 窄侧栏、原生视图签、`#2383E2` `New ▾`、`#FAECEC`/`#FAF3DD`/`#EEF3ED` 状态胶囊、18 行超市箱规库存与底部 `COUNT 186` 计算行 |
| `18_desktop_feishu_bitable.png` | `desktop-pro/feishu-bitable-clone.html` | `feishu_airtable_sheet`, `warehouse_erp_desktop` | `avatar-lotus.jpg` | 1:1 飞书多维表格 Universe Design（`1420×1920` 左裁切 `x=1080`）：`#1456F0` 主蓝、彩色工具胶囊条、`ƒx` 公式栏、冻结序号列、18 行真实库存台账与右缘自然出血列 |
| `19_desktop_qiwei_scrm.png` | `desktop-pro/qiwei-scrm-sidebar.html` | `qiwei_crm_sidebar` | `avatar-lotus.jpg`, `avatar-advisor.jpg` | `1080×1920` 黄金双栏企业微信 PC：左 `460px` 外部客户 `@微信` 会话窗（真照片头像 ＋ `#CFE8FF` 天蓝气泡），右 `620px` `#3B73E0` SCRM 客户画像与 150 条可检索一键填入话术库 |
