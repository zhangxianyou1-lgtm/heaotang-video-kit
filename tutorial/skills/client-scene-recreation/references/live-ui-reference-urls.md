# 免登录官方公开 UI 组件库与真品色值速查目录（Live UI Reference URLs）

> **核心铁律（1:1 真品克隆 vs “按某某风格设计”）**  
> 实测证明：让大模型“参考某某风格从零手写 CSS”，极易退化成灰绿线框、假姓氏圆圈头像、错位状态栏与自创按钮；而**直接复制包内 `assets/templates/` 下的 1:1 像素级 HTML 母版**，并在扩展组件时通过联网浏览（Web Browsing）打开下方**零登录、免账号公开访问的官方组件库 Live Preview** 核对真实 DOM 结构与色值，即可稳定产出与真实商业软件肉眼无异的录屏画面。

---

## 一、零登录公开官方组件库与在线预览站（ChatGPT 联网直连免登录）

以下全部站点均为**纯公开静态文档与实时交互预览页**，无需手机号、无需扫码、无需企业账号即可直接访问组件规格与在线 Demo：

| 序号 | 体系与归属 | 官方免登录直连 URL | 覆盖宿主与典型场景 | 核心可参考组件（Live Preview） |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **WeUI**（微信官方设计团队） | `https://weui.io/` | 微信原生界面、个人转账结果、微信服务通知、基础小程序表单 | `Button`、`Cells`、`Msg（结果页）`、`Half-screen Dialog（半屏弹窗收银台）`、`Toast`、`SearchBar`、`ActionSheet` |
| 2 | **TDesign MiniProgram**（腾讯企业级设计体系·小程序版） | `https://tdesign.tencent.com/miniprogram/overview` | 预约排期小程序、AI 拍照识单小程序、农批记账小程序、企微移动端 | `Navbar（胶囊顶栏）`、`SideBar（侧边分类栏）`、`Tabs`、`Calendar`、`Tag`、`Stepper`、`Upload`、`NoticeBar` |
| 3 | **Vant Weapp**（有赞开源新零售小程序组件库） | `https://vant-ui.github.io/vant-weapp/` | 咖啡茶饮点单、美业预约、社区改衣工单、有赞微商城货架 | `TreeSelect`、`Card（商品卡）`、`SubmitBar（底部结算栏）`、`GoodsAction`、`Stepper`、`Tag`、`Popup` |
| 4 | **NutUI**（京东移动端与多端小程序组件库） | `https://nutui.jd.com/` | 便利店/五金店即时零售、美团闪购/京东到家类左分类右商品货架 | `Price（标准电商价格字阶）`、`Category`、`Sku`、`NumberKeyboard`、`CountDown`、`Badge`、`Address` |
| 5 | **Semi Design**（字节跳动 / 飞书生态企业级设计系统） | `https://semi.design/`<br>（中文直达：`https://semi.design/zh-CN/`） | 飞书多维表格（Bitable）、飞书云文档工作台、现代 SaaS 看板 | `Table`、`Tag（多色圆角胶囊）`、`Select`、`Popover`、`SideSheet`、`AvatarGroup`、`Form` |
| 6 | **Arco Design**（字节跳动企业级中后台设计体系） | `https://arco.design/` | 多维数据表、筛选器胶囊条、进销存看板、高密度状态标签 | `Table（冻结列与汇总栏）`、`Tag`、`Badge`、`Trigger`、`Descriptions`、`Statistic` |
| 7 | **Ant Design ProComponents**（蚂蚁集团重型中后台高级组件） | `https://procomponents.antdigital.dev/` | 企业微信 PC 侧边栏 SCRM、门店进销存后台、触屏收银与工单台账 | `ProTable（高级查询表格：`https://procomponents.antdigital.dev/components/table`）`、`ProLayout`、`ProCard`、`StatisticCard` |
| 8 | **Notion Templates**（Notion 官方公开模板中心） | `https://www.notion.com/templates` | Notion 桌面数据库（Database Table / Board / Filter / Formula） | 左侧 `#FBFBFA` 工作区导航栏、`⊞/⚑/◫` 数据库视图签、`Filter / Sort / New ▾` 工具条、底部 `COUNT / SUM / MIN` 计算行 |

---

## 二、包内 1:1 母版文件与免登录官方参考站对应表

在制作 R 类软件画面时，**优先直接复制对应母版 HTML**，仅需微调局部控件时再去核对右侧免登录 URL：

| 业务场景分类 | 包内 1:1 真品母版路径（`assets/templates/...`） | 对应免登录官方参考 URL |
| :--- | :--- | :--- |
| 个人微信聊天转账 / 待收款 / 已收款 | `wechat-pay/personal-transfer.html` | `https://weui.io/` |
| 小程序半屏收银台 / 商户支付成功（返回商家） | `wechat-pay/miniprogram-pay.html` | `https://weui.io/#msg` · `https://tdesign.tencent.com/miniprogram/overview` |
| 微信店务群早报机器人 ＋ 小程序分享卡片 | `wechat-chat/group-morning-report.html` | `https://weui.io/` |
| 微信官方「服务通知」订阅消息卡片 | `wechat-chat/service-notification.html` | `https://weui.io/` |
| 微信 1v1 客户语音条 / 实拍图 / 报价私聊 | `wechat-chat/customer-chat-quote.html` | `https://weui.io/` |
| 美业 / 理发馆分时错峰预约小程序 | `miniprogram-a/salon-booking.html` | `https://tdesign.tencent.com/miniprogram/overview` · `https://vant-ui.github.io/vant-weapp/` |
| 五金 / 便利店左分类右商品闪购自提小程序 | `miniprogram-a/retail-shelf.html` | `https://nutui.jd.com/` · `https://vant-ui.github.io/vant-weapp/` |
| 精品咖啡 / 茶饮点单与闭店日结账本小程序 | `miniprogram-a/cafe-order-closeout.html` | `https://vant-ui.github.io/vant-weapp/` |
| 农产品收购档口「按住说话」语音快记小程序 | `miniprogram-b/agri-voice-ledger.html` | `https://weui.io/` · `https://tdesign.tencent.com/miniprogram/overview` |
| 手写送货单 AI 拍照 OCR 识别入库小程序 | `miniprogram-b/photo-ocr-slip.html` | `https://tdesign.tencent.com/miniprogram/overview` |
| 社区改衣 / 洗护工时负荷预警与排单小程序 | `miniprogram-b/repair-workorder.html` | `https://vant-ui.github.io/vant-weapp/` |
| Notion 桌面数据库 1:1 门店库存与补货表 | `desktop-pro/notion-database-clone.html` | `https://www.notion.com/templates` |
| 飞书多维表格（Bitable）1:1 缺货预警与公式表 | `desktop-pro/feishu-bitable-clone.html` | `https://semi.design/` · `https://arco.design/` |
| 企业微信 PC 聊天窗 ＋ 右侧 SCRM 标准话术侧边栏 | `desktop-pro/qiwei-scrm-sidebar.html` | `https://procomponents.antdigital.dev/` |

---

## 三、六大国民级软件精确 Hex 色值令牌字典（严禁凭印象编造！）

### 1. WeChat（微信原生聊天 ＆ 个人转账 ＆ 微信支付）
- **聊天室与导航底色**：聊天背景 `#EDEDED` ｜ 顶部导航栏 `#EDEDED` ｜ 底部输入栏 `#F7F7F7` ｜ 输入框白底 `#FFFFFF`
- **文字与分割线**：主标题与正文 `#111111` ｜ 次要提示灰 `#7F7F7F` ｜ 时间戳文字 `#888888` ｜ 细分割线 `#DCDCDC` / `rgba(0,0,0,0.08)`
- **聊天气泡与品牌绿**：我方右侧气泡 `#95EC69`（带右尖角） ｜ 对方左侧气泡 `#FFFFFF`（带左尖角） ｜ 微信品牌主绿 / 确认支付绿 `#07C160`
- **个人微信转账专属色（严禁与商户支付混用）**：未收款转账深橙卡 `#FA9D3B` ｜ 已接收浅橙卡 `#F9DFC5`（或 `#FCE1C3`） ｜ 完成按钮绿字/灰底 `#F2F2F2`
- **小程序商户支付结果页专属色**：纯白全屏底 `#FFFFFF` ｜ 顶部微信支付绿勾气泡 `#07C160` ｜ 底部「返回商家」按钮底色 `#F2F2F2` ＋ 文字 `#161616`

### 2. Notion（Light Mode 桌面数据库）
- **画布与侧栏**：主文档画布 `#FFFFFF` ｜ 左侧工作区导航侧栏 `#FBFBFA` ｜ 行悬停 `rgba(55,53,47,0.045)` ｜ 侧栏选中项 `rgba(55,53,47,0.075)`（`#EFEFED`）
- **文字与网格线**：主正文与标题 `#37352F` ｜ 属性列头文字与类型图标 `#787774` ｜ 1px 数据库网格细线 `rgba(55,53,47,0.09)`
- **主操作按钮**：右上角 `New ▾` 拆分主按钮 `#2383E2` ｜ 激活筛选胶囊浅蓝底 `#EBF5FE`
- **Notion 官方 Tag 胶囊标准色对**：
  - 红色（`急需订货`）：底 `#FAECEC` / 字 `#C4554D`
  - 黄色（`库存偏低`）：底 `#FAF3DD` / 字 `#C29343`
  - 绿色（`库存充足`）：底 `#EEF3ED` / 字 `#548164`
  - 蓝色（`饮水/纸品`分类）：底 `#E9F3F7` / 字 `#487CA5`
  - 紫色（扩展标签）：底 `#F6F3F9` / 字 `#9065B0`

### 3. Feishu Bitable（飞书多维表格 / Universe Design）
- **品牌主蓝体系**：飞书多维表核心深蓝 `#1456F0` ｜ 亮交互蓝 `#3370FF` ｜ 筛选/公式激活浅蓝底 `#E8F0FF` ｜ 选中单元格描边 `2px solid #1456F0` ＋ `#F0F5FF` 底
- **中性表面与文字**：顶部应用栏与视图标签条 `#F5F6F7` ｜ 冻结序号列与表头底 `#F8F9FA` ｜ 正文墨黑 `#1F2329` ｜ 字段次要灰 `#646A73` ｜ 序号灰 `#8F959E` ｜ 表格网格线 `#DEE0E3`
- **多维表彩色状态胶囊**：
  - 预警红（`立即补货`）：底 `#FEECEE` / 字 `#D83931`
  - 紧缺橙（`库存偏紧`）：底 `#FFF3DB` / 字 `#C26C06`
  - 安全绿（`安全在库`）：底 `#E3F9E9` / 字 `#18794E`
  - 分组紫（`家清纸品`）：底 `#EFE6FE` / 字 `#6425D0`
  - 速食青（`休闲速食`）：底 `#DEF6F8` / 字 `#07788A`

### 4. Luckin Coffee（瑞幸咖啡点单与门店小程序体系）
- **品牌克莱因深蓝**：核心品牌深蓝 `#0022AB` ｜ 按钮悬停/渐变辅蓝 `#1938B8` ｜ 规格选中浅蓝底 `#EEF2FF`
- **价格与点缀色**：到手价高对比暖红橙 `#F04438`（或 `#E02E24`） ｜ 咖啡豆/热销金棕 `#C69C6D` ｜ 页面浅灰底 `#F7F8FA` ｜ 商品卡片纯白 `#FFFFFF`

### 5. Meituan（美团闪购即时零售 ＆ 美团丽人到店预约体系）
- **美团即时零售/闪购色板**：美团品牌黄 `#FFD100` ｜ 闪购加购活力橙 `#FF6B00` ｜ 浅橙促销底 `#FFF3EB` ｜ 折后价红橙 `#FF4A26`
- **美团丽人/博卡美业预约色板**：高级深炭黑主标题 `#18181B` ｜ 错峰可约松石青绿 `#0D9488`（浅底 `#E6FFFA`） ｜ 闲时立减星级暖橙 `#F59E0B` / `#FF7700` ｜ 已约满禁用灰底 `#F3F4F6` ＋ 灰字 `#9CA3AF`

### 6. WeCom（企业微信 PC 聊天窗 ＆ 右侧 SCRM 侧边栏工作台）
- **企微主操作蓝**：PC 侧边栏主按钮与激活下划线 `#3B73E0`（悬停 `#2E62C9`） ｜ 浅蓝标签与匹配提示底 `#EBF2FF` ｜ 企微深蓝顶栏 `#1E3A6E`
- **PC 双栏聊天与工作台表面**：左侧会话聊天流背景 `#F2F3F5` ｜ 右侧 SCRM 工作台灰蓝底 `#F4F6F9` ｜ 我方顾问发出消息浅天蓝气泡 `#CFE8FF`（边框 `#BDD9F7`） ｜ 客户来信纯白气泡 `#FFFFFF`
- **身份标识与线框**：外部微信客户 `@微信` 官方绿字 `#07C160` ｜ 分栏与输入框分割线 `#DCDFE6` ｜ 话术卡片边框 `#E3E8F0`

---

## 四、桌面端 9:16 竖屏「左对齐定幅裁切（Desktop Left-Crop）」规范

在 `1080×1920` 竖屏成片中呈现桌面端多维表或双栏工作台（`data-device="desktop-crop"`）时：
1. **严禁**把宽屏网页硬缩成字号 `<12px` 的全屏蚂蚁字，也**严禁**乱加推拉摇移镜头。
2. **标准做法**：画布设为 `1420×1920`（Windows 高分屏 150%–175% 真实字号比例），视口锁定左起 `[0..1080, 0..1920]` 固定裁切：
   - 核心业务列（商品名、库存、日均、公式结果、预警状态）全部落在 `x <= 985` 安全区内清晰完整；
   - 次要关联列（供货渠道、进货箱价）从 `x ≈ 975..990` 自然向右延伸并在 `x = 1080` 处干脆截断；
   - 第 17–18 行数据在底部汇总栏上方自然截断，配合 `x = 1068` 处的纵向滚动条，一秒建立“真实大型桌面业务软件局部实录”的视觉可信度。
