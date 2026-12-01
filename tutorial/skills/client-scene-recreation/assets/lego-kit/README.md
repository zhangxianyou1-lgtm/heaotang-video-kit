# 大厂原生原子积木与多流派参数化引擎 (`BigTechLego` v2.0 · 2,500,000+ 种排列组合)

本目录提供 **零手写野生 CSS** 的大厂商业级微信小程序参数化积木引擎（`bigtech-lego.css` + `bigtech-lego.js`），严格锁定 `1080×1920`（9:16 竖屏真机比例），并与 `../shells/chrome-kit.js`（触摸涟漪 + 像素级局部淡马赛克）及 `../templates/wechat-pay/phone-statusbars.js`（iOS / Android / 裁切态导航胶囊栏）无缝协同。

## 1. 超两百五十万种正交组合维度（`64+ 色板 × 6 美学流派 × 3 圆角 × 5 门头 × 5 导航 × 6 主区 × 4 底栏 × 微观卡片变异 > 2,500,000`）

| 维度 | 属性 / 接口 | 支持能力 |
| :--- | :--- | :--- |
| **1. 参数化色板 & 8大经典皮肤** | `customTokens` / `data-skin` | 支持注入任意 `customTokens: { primary, primarySoft, accent, bg, cardBg, ink, muted, border }`（自动计算 WCAG 前景对比度），同时保留 `luckin-cobalt` · `meituan-amber` · `heytea-obsidian` · `vant-crimson` · `tdesign-blue` · `wechat-emerald` · `boka-teal` · `bakery-espresso` |
| **2. 六大视觉美学流派 (6)** | `data-genre` | `commercial` (大厂标准卡片) · `brutalist-pop` (`2.5px` 粗黑描边 + 硬投影街头潮店) · `editorial-minimal` (纯白留白细线高定沙龙) · `pastel-cream` (奶油暖调烘焙萌宠) · `industrial-dense` (高密度紧凑批发工单) · `dark-lounge` (`#121418` 暗黑流光台球精酿夜店) |
| **3. 圆角性格 (3)** | `data-radius` | `sharp` (`8px` 利落工装风) · `soft` (`18px/12px` 现代卡片风) · `pill` (`24px/999px` 胶囊亲和风) |
| **4. 门店门头 (5)** | `renderHeader(type, data)` | `hero-banner-float` · `compact-fulfillment-switch` · `immersive-search-header` · `community-service-card` · `manager-kpi-strip` |
| **5. 导航/金刚区 (5)** | `renderNav(type, items)` | `left-sidebar-rail` (22%/78% 双栏) · `capsule-scroll-pills` · `indicator-bold-tabs` · `segmented-control` · `kingkong-5grid` |
| **6. 核心业务区 (6)** | `renderBody(type, data)` | `sku-list-stepper` · `sku-2col-grid` · `booking-slot-matrix` · `workorder-capacity-feed` · `ledger-timeline-rows` · `package-tier-cards` |
| **7. 底部转化栏 (4)** | `renderDock(type, data)` | `floating-dark-pill-cart` · `vant-submit-bar` · `tabbar-4items` · `action-dual-buttons` |
| **8. 卡片微观变异** | `cardVariant` | `imgPos` (`left` · `right` · `top` · `circle` · `compact-none`) × `ctaStyle` (`plus-circle` · `pill-text` · `stepper` · `outline-btn`) × `statusOS` (`ios` · `android` · `cropped`) |

## 2. 三组跨流派零撞脸实机参考（看不出源自同一套引擎！）

- [`demo-seed-a.html`](./demo-seed-a.html)：**`pastel-cream` 奶油萌宠风**（暖杏蜜桃色板 + `community-service-card` + `kingkong-5grid` + `sku-2col-grid` [`pill-text`] + `vant-submit-bar`）
- [`demo-seed-b.html`](./demo-seed-b.html)：**`brutalist-pop` 街头波普潮店风**（焦糖橘电光黄 + `2.5px` 硬边投影 + `compact-fulfillment-switch` + `capsule-scroll-pills` + 右图左字 `sku-list-stepper` + `floating-dark-pill-cart`）
- [`demo-seed-c.html`](./demo-seed-c.html)：**`dark-lounge` 暗黑流光夜店风**（`#121418` 暗色模式 + 霓虹青绿 `#00DF9A` + `hero-banner-float` + `segmented-control` + `booking-slot-matrix` + `action-dual-buttons`）
