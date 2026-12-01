# 官方公开 UI 组件库真品视觉参考图鉴（Official Real-App UI Reference Vault）

> **多模态视觉铁律（给 ChatGPT / Codex 的强制看图指令）**
> 本目录内嵌 **22 张零登录公开采集自微信官方 WeUI、有赞 Vant 4、腾讯 TDesign、京东 NutUI 4、蚂蚁 Ant Design / ProComponents 与 Element Plus 中文官网的高清 Retina 实测渲染截图**（总计 `6.86 MB` / `6.55 MiB`，移动端 `1290×2796` 3x 视网膜分辨率，桌面端 `2160×1440`–`2880×1920` 高分屏分辨率）。
>
> **严禁仅凭 HTML 代码脑补样式！** 在复制并微调 `assets/templates/` 下的任何 1:1 母版前，**必须调用多模态看图工具（`view_image`）同时查看**：
> 1. `assets/template-previews/` 下对应的母版成品标准答案图（`preview_png`）；
> 2. 本目录 `assets/real-app-references/` 下对应的官方组件规范实拍图（`official_ref_png`），像素级对齐原生字阶、分割线透明度、圆角半径、按钮主次色阶与留白节奏！

---

## 一、22 张官方 UI 组件参考截图全量目录与必抄细节清单

### A. 微信官方设计团队 · WeUI 原生规范（`https://weui.io/`）

| 序号 | 文件名 | 分辨率 | 对应官方路由 | ChatGPT 看图必抄的原生视觉细节 |
| :--- | :--- | :--- | :--- | :--- |
| 01 | `01_weui_home_overview.png` | `1290×2796` | `https://weui.io/` | 微信原生 `#EDEDED` 页面灰底与纯白 `#FFFFFF` 圆角分组卡对比度、正文字色 `#111111` 与副标题灰 `#7F7F7F`、右侧极简细线线性图标与底部 `WEDESIGN` 留白尺度。 |
| 02 | `02_weui_form_cells_input.png` | `1290×2796` | `https://weui.io/#form_page` | 微信原生表单页居中大标题＋说明副文案、左固定宽标签（`微信号 / 昵称 / 联系电话`）＋右无边框输入区、`0.5px` 极淡内缩分割线、底部 `#F2F2F2` 置灰禁用态圆角主按钮。 |
| 03 | `03_weui_list_cells_swipe.png` | `1290×2796` | `https://weui.io/#list` | 微信标准列表行（`weui-cells`）高度与左右内边距、左侧小图标＋主标题＋右侧灰字说明＋`›` 浅灰右箭头、左滑露出的原生高饱和红底 `#FA5151`「删除」块。 |
| 04 | `04_weui_msg_success_result.png` | `1290×2796` | `https://weui.io/#msg_custom_area_preview` | **微信原生结果页核心母本**：顶部居中 `#07C160` 实心绿圆白勾图标、粗黑「操作成功」主标题、分割线下左灰 Key（`姓名 / 微信号`）右黑 Value 对齐方式、底部固定宽 `#07C160` 绿底白字圆角按钮（个人转账完成页把底部换成 `#F2F2F2` 灰底绿字「完成」，绝不写返回商家！）。 |
| 05 | `05_weui_half_screen_dialog.png` | `1290×2796` | `https://weui.io/#half-screen-dialog` | **微信小程序半屏收银台/确认抽屉母本**：上半屏半透明黑遮罩压暗背景、下半屏 `12px–16px` 顶部大圆角白底抽屉、顶栏左关闭/下收箭头 `⌄` ＋ 居中标题 ＋ 右 `•••`、底部左右双按钮（左 `#F2F2F2` 灰底黑字次要操作 ＋ 右 `#07C160` 绿底白字主操作）。 |
| 06 | `06_weui_actionsheet_menu.png` | `1290×2796` | `https://weui.io/#actionsheet` | **微信底部弹出式菜单母本**：半透明遮罩＋底部纯白圆角菜单组、居中两行灰字小标题、`1px` 全宽浅灰分割线、警示操作使用正红字「负向菜单」、与最下方「取消」行之间隔开 `8px` `#F7F7F7` 浅灰断层条。 |
| 07 | `07_weui_preview_bill_receipt.png` | `1290×2796` | `https://weui.io/#preview` | **微信服务通知订阅卡片＆账单回执核心母本**：顶栏左灰「付款金额」＋右大号粗体金额 `¥2400.00`、中部多行左灰固定列宽标签（`商品 / 标题标题`）＋右对齐黑字明细、底部分割线单按钮或双栏竖线分割按钮（`辅助操作 | 操作`）。 |

---

### B. 有赞官方新零售小程序体系 · Vant 4（`https://vant-ui.github.io/vant/mobile.html`）

| 序号 | 文件名 | 分辨率 | 对应官方路由 | ChatGPT 看图必抄的原生视觉细节 |
| :--- | :--- | :--- | :--- | :--- |
| 08 | `08_vant_product_card.png` | `1290×2796` | `#/zh-CN/card` | **即时零售/点单商品卡黄金标准**：左 `88px` 圆角商品缩略图（左上角可贴圆角促销角标「标签」；**实战必须换 `assets/photos/item-*.jpg` 真商品实拍图！**）、右上粗黑商品名＋灰字规格描述＋描边小标签、左下整数放大字阶价格 `¥2.00`＋浅灰删除线原价 `¥10.00`、右下 `x2` 数量与圆角胶囊微按钮。 |
| 09 | `09_vant_submit_bar_checkout.png` | `1290×2796` | `#/zh-CN/submit-bar` | **小程序底部结算栏黄金标准**：顶部浅暖黄 `#FFFBE8` 橙字物流/打烊提示条（`你的收货地址不支持配送`）、左圆形勾选「全选」、右「合计:」配红字大小号错落金额 `¥30.50`、最右侧全圆角红橙渐变胶囊主按钮「提交订单」（含半透明禁用态与 Spinner 加载态）。 |
| 10 | `10_vant_goods_action_bar.png` | `1290×2796` | `#/zh-CN/action-bar` | **商品详情/门店底栏组件**：左侧紧凑排列线性图标＋小字（`客服 / 购物车 / 店铺 / 已收藏`）及右上角高对比红底白字数字角标（`5`、`12`），右侧拼接式全圆角双色胶囊（左橙黄「加入购物车」＋右红橙「立即购买」）。 |
| 11 | `11_vant_tree_select_sidebar.png` | `1290×2796` | `#/zh-CN/tree-select` | **五金便利店/茶饮「左分类右列表」双栏骨架**：左栏约 `23%–28%` 宽 `#F7F8FA` 浅灰底竖向分类轨，选中项切纯白底且左缘贴高对比竖条指示器；右栏约 `72%–77%` 纯白内容流，禁用项自然淡灰。 |
| 12 | `12_vant_coupon_sheet_drawer.png` | `1290×2796` | `#/zh-CN/coupon-list` | **小程序优惠券/闲时立减半屏抽屉**：顶栏圆角灰底兑换码输入框＋「兑换」、双 Tab（`可用 (2)` 带下划线指示条 / `不可用 (2)`）、白底微投影券卡（左大号金额/折扣 `1.5元 / 8.8折`＋门槛说明，中券名与有效期，右单选圆圈，底折叠描述栏）、底栏全宽圆角主按钮。 |
| 13 | `13_vant_address_edit_form.png` | `1290×2796` | `#/zh-CN/address-edit` | **门店工单/顾客建档/自提信息表单**：`#F7F8FA` 灰底上包裹圆角白底表单卡（`姓名 / 电话 / 地区 › / 详细地址`）、独立白底圆角卡片承载 iOS 风圆滑 Switch 开关（`设为默认收货地址`）、下方全圆角主色实心「保存」与白底描边「删除」双按钮。 |

---

### C. 腾讯官方小程序设计体系 · TDesign ＆ 京东官方新零售组件库 · NutUI 4

| 序号 | 文件名 | 分辨率 | 对应官方来源 | ChatGPT 看图必抄的原生视觉细节 |
| :--- | :--- | :--- | :--- | :--- |
| 14 | `14_tdesign_miniprogram_overview.png` | `2880×1920` | `https://tdesign.tencent.com/miniprogram/overview` | **腾讯官方微信小程序组件总览规范**：直观呈现腾讯 `#0052D9` 标准蓝字色与控件比例，尤其注意右下 `Navbar 导航条` 缩略图展示的**微信小程序右上角原生胶囊按钮（`••• | ⊙`）**与左侧标题/返回布局关系。 |
| 15 | `15_tdesign_sidebar_category_grid.png` | `1290×2796` | `https://tdesign.tencent.com/mobile-vue/mobile.html#/side-bar` | **腾讯官方小程序侧边分类＋三列宫格骨架**：左栏灰底圆角内凹选中态＋左侧 `#0052D9` 蓝色短竖条＋右上红点/数字徽标 `6`，右栏分组标题配 `3×3` 圆角缩略图宫格。 |
| 16 | `16_tdesign_calendar_booking_sheet.png` | `1290×2796` | `https://tdesign.tencent.com/mobile-vue/mobile.html#/calendar` | **美业/场馆/主理人档期预约日历面板**：半屏圆角白底面板，顶栏居中粗体「请选择日期」＋右上 `✕`、`日 一 二 三 四 五 六` 浅灰表头、选中日期 `8px` 圆角实心蓝块高亮 `18`、底部通栏高对比「确认」主按钮。 |
| 17 | `17_tdesign_upload_ocr_progress.png` | `1290×2796` | `https://tdesign.tencent.com/mobile-vue/mobile.html#/upload` | **手写送货单拍照上传＆AI OCR 识别状态参考**：浅灰圆角正方形 `+` 拍照框、已拍缩略图右上角半透明深灰圆底白 `✕` 删除钮、深色压暗遮罩叠白色环形进度条（`上传中...` / `68%` 实时百分比）。 |
| 18 | `18_nutui_jd_sidenavbar_spec.png` | `2160×1440` | `https://nutui.jd.com/h5/vue/4x/#/zh-CN/component/sidenavbar` | **京东官方 NutUI 多级商品目录折叠导航**：右侧手机真机模拟器内展示多级分类树缩进层级、灰白底色分层与右侧上下折叠箭头 `⌄ / ⌃`。 |
| 19 | `19_nutui_jd_form_simulator.png` | `2880×1920` | `https://nutui.jd.com/h5/vue/4x/#/zh-CN/component/form` | **京东官方 NutUI 移动端业务录入与校验表单**：右侧真机模拟器展示必填红星 `* 姓名 / * 年龄 / * 联系电话`、京东标志红 `#FA2C19` 胶囊「提交」按钮与浅灰描边辅助胶囊按钮组。 |

---

### D. 桌面端企业级多维表 / SCRM 工作台 / 进销存台账 · AntD ProTable / AntD 6 / Element Plus

| 序号 | 文件名 | 分辨率 | 对应官方来源 | ChatGPT 看图必抄的原生视觉细节 |
| :--- | :--- | :--- | :--- | :--- |
| 20 | `20_antd_protable_query_spec.png` | `2160×1440` | `https://procomponents.ant.design/components/table` | **中后台/企微 SCRM/进销存高级表格四段式黄金骨架**：官方红框标注的标准四层解剖结构——① 顶部「高级筛选栏」（字段输入＋重置/查询蓝色主钮）→ ②「标题栏」（左业务表名＋右工具图标与新建主钮）→ ③「表格区域 Table Area」（左多选框列＋紧凑斑马/细线行）→ ④ 底部右对齐「分页栏 Pagination Bar」。 |
| 21 | `21_antd_table_cn_tags_actions.png` | `2160×1440` | `https://ant-design.antgroup.com/components/table-cn` | **桌面数据表柔和彩色胶囊标签＆操作列规范**：`#FAFAFA` 浅灰表头配 `1px` `#F0F0F0` 极细横线、低饱和柔和圆角描边状态胶囊（浅绿底绿字 `NICE / COOL`、浅蓝底蓝字 `DEVELOPER / TEACHER`、浅橙红底暖橙字 `KAWAII`——对应多维表与 Notion 的红黄绿库存预警胶囊！）、右侧蓝色操作动作词与右下角方形页码器 `1`。 |
| 22 | `22_element_plus_erp_status_table.png` | `2880×1920` | `https://element-plus.org/zh-CN/component/table.html` | **传统仓库/物业/工厂桌面 ERP 带边框＆预警底色台账规范**：上半部展示 `border` 1px 纵横全网格线严谨台账表；下半部「带状态表格」展示整行暖黄预警底色（`#FDF6EC` 库存偏紧/待核对）与整行浅绿安全底色（`#F0F9EB` 已结清/安全在库），绝不用刺眼纯红纯绿涂满表格！ |

---

## 二、17 类商业场景（`ui_archetypes.json`）1对1 官方参考图绑定速查表

供 `tools/query_r_ui_archetype.py` 与 `assets/catalog/ui_archetypes.json` 直接绑定 `official_ref_png` 字段：

| 序号 | Archetype ID | 场景名称 | 主绑定 `official_ref_png`（`assets/real-app-references/...`） | 辅助参考 PNG |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `wechat_personal_transfer` | 个人微信 1v1 聊天转账 / 待确认收款 / 已收款闭环 | `04_weui_msg_success_result.png` | `01_weui_home_overview.png` |
| 2 | `wechat_miniprogram_pay` | 微信小程序半屏收银台 / 原生商户支付成功（返回商家） | `05_weui_half_screen_dialog.png` | `04_weui_msg_success_result.png`、`14_tdesign_miniprogram_overview.png` |
| 3 | `wechat_group_morning_report` | 微信店务群 · 每日早报机器人与小程序分享卡片 | `07_weui_preview_bill_receipt.png` | `01_weui_home_overview.png` |
| 4 | `wechat_service_notification` | 微信官方「服务通知」订阅消息推送卡片流 | `07_weui_preview_bill_receipt.png` | `03_weui_list_cells_swipe.png` |
| 5 | `wechat_chat_service` | 原生微信 1v1 客户私聊 · 语音条 / 实拍图问价 / 小程序卡 | `06_weui_actionsheet_menu.png` | `01_weui_home_overview.png` |
| 6 | `retail_shelf_catalog` | 社区小店 / 五金 / 便利店 · 左分类右商品闪购自提小程序 | `11_vant_tree_select_sidebar.png` | `08_vant_product_card.png`、`18_nutui_jd_sidenavbar_spec.png` |
| 7 | `beauty_booking_slots` | 美发 / 美甲 / 私教 / 洗车 · 分时错峰预约小程序 | `16_tdesign_calendar_booking_sheet.png` | `12_vant_coupon_sheet_drawer.png`、`14_tdesign_miniprogram_overview.png` |
| 8 | `food_tea_order` | 精品咖啡 / 奶茶 / 烘焙 · 门店点单与闭店日结账本小程序 | `08_vant_product_card.png` | `09_vant_submit_bar_checkout.png`、`10_vant_goods_action_bar.png` |
| 9 | `agri_wholesale_ledger` | 农产品 / 生鲜 / 批发档口 · 微信同款语音快记小程序 | `02_weui_form_cells_input.png` | `03_weui_list_cells_swipe.png`、`19_nutui_jd_form_simulator.png` |
| 10 | `ai_photo_ocr_scanner` | 手写送货单 / 小票 · 手机拍照 AI OCR 识别入库小程序 | `17_tdesign_upload_ocr_progress.png` | `19_nutui_jd_form_simulator.png` |
| 11 | `tailor_repair_queue` | 社区改衣 / 洗护 / 修车 · 工时负荷预警与挂衣牌排单小程序 | `13_vant_address_edit_form.png` | `15_tdesign_sidebar_category_grid.png` |
| 12 | `notion_database_table` | Notion 桌面数据库 1:1 克隆 · 门店库存与补货表 | `21_antd_table_cn_tags_actions.png` | `20_antd_protable_query_spec.png` |
| 13 | `feishu_airtable_sheet` | 飞书多维表格（Bitable）1:1 克隆 · 自动算账与预警看板 | `21_antd_table_cn_tags_actions.png` | `22_element_plus_erp_status_table.png` |
| 14 | `qiwei_crm_sidebar` | 企业微信 PC 双栏聊天窗 ＋ 右侧 SCRM 标准话术库工作台 | `20_antd_protable_query_spec.png` | `21_antd_table_cn_tags_actions.png` |
| 15 | `retail_pos_cashier` | 实体门店收银日结与快单台 | `09_vant_submit_bar_checkout.png` | `10_vant_goods_action_bar.png`、`20_antd_protable_query_spec.png` |
| 16 | `warehouse_erp_desktop` | 传统仓库 / 物业 / 工厂 · 桌面进销存与收费台账 | `22_element_plus_erp_status_table.png` | `20_antd_protable_query_spec.png` |
| 17 | `freelancer_portfolio_card` | 个人接活 / 摄影 / 设计 / 家教 · 明码标价与档期锁位小程序 | `16_tdesign_calendar_booking_sheet.png` | `10_vant_goods_action_bar.png`、`13_vant_address_edit_form.png` |
