# 每期独享实拍图与中国大陆真实微信头像生态规范（严禁跨期复用示例图）

## 一、 核心红线：为什么严禁跨期直接照搬 `assets/photos/`（官方默认灰头像标尺除外）

包内 `tutorial/skills/client-scene-recreation/assets/photos/` 预置的 16 张视网膜级高清图片（含粉荷花 `avatar-lotus.jpg`、橘猫 `avatar-cat.jpg`、晨雾青山 `avatar-mountain.jpg`、功夫茶 `avatar-tea.jpg`、理发店实景 `banner-salon.jpg`、冰拿铁 `item-latte.jpg` 及**微信官方默认灰底白剪影头像 `avatar-wx-default.jpg`** 等），其定位是：

1. **画质与无水印标尺（Visual Quality Benchmark）**：供多模态视觉（`view_image`）对照检查图像锐度、色阶质感与零乱码标准；
2. **母版静态预览占位图（Template Demo Placeholders）**：保证包内 15 套 HTML 母版与 `assets/lego-kit/` 演示页在离线状态下可直接打开预览；
3. **微信默认灰头像唯一通用特例（`avatar-wx-default.jpg`）**：全国未换头像的门店收银机号、送水大叔、临时工作号统一显示 `#DFE1E5` 浅冷灰方块＋纯白圆头双肩剪影（`400×400`），当 `compose_ui_recipe.py` 抽中 `wechat_default_gray` 槽位时，可直接复制 `assets/photos/avatar-wx-default.jpg` 到本期 `apps/<store>/photos/` 对应文件名。

> **硬性禁令**：**严禁直接跨期照搬 `assets/photos/` 里的示例图片！必须调用生图工具为本期生成全新独享实拍图！**
> 除全网统一的微信官方默认灰头像（复制到本期 `apps/<store>/photos/`）外，如果第 3 期、第 5 期、第 8 期视频里反复出现同一朵荷花、同一只橘猫或同一间咖啡馆门头，观众一眼就会看出“套用同一套假模板”！每一期都必须调用生图工具现场生成**当期独享、与历史期数零撞车**的微信头像、门店实景横幅与商品实拍图。

---

## 二、 中国大陆真实微信头像分布铁律：普通微信严禁用真人正脸证件/写实大头照！

真实的中国大陆微信会话（店务群、邻里熟客、供货老板、年轻店员）有一个极其鲜明的本土铁律：
- **普通微信用户几乎绝不用真人正脸写实大头照当微信头像！**（欧美 AI 最爱生成的“看着镜头微笑的真人半身正脸头像”在中国微信群里一眼假！）
  - **真人正脸工作照（`staff_avatar`）总权重严格封顶 `≤ 4%`**：**仅限**美业造型师、资深顾问等**小程序店内服务工牌卡**使用，**普通微信聊天与转账会话中 `0%` 严禁出现真人正脸照**！
  - **若微信头像里出现真人，必为“看不清正脸的旅行/海边/雪山远景背影剪影”**（归入 `young_trendy_life` 背影与不露脸生活流）。
- **`12%–15%` 必配「微信官方默认灰底白剪影头像」（`wechat_default_gray`）**：门店前台收银机微信号、忙得没空换头像的送水/批发大叔、新注册临时工作号大量使用 `#DFE1E5` 浅灰底纯白人像剪影默认头像（画面一旦混入 1 个默认灰头像，真实感瞬间拉满！）。
- **`82%+` 主力覆盖六大高频国民审美流派**（怀旧卡通动漫、搞笑表情包/线条小狗、梵高莫奈油画艺术、INS 花束冰咖小清新、招财猫/财神/锦鲤喜庆摆件、怼脸萌宠），辅以少量旅行背影与自然风景（`middle_age_outdoor ≤ 15%`），同屏多角色强制异类打散！

| 类别 ID (`avatar_category`) | 中国大陆真实人群画像 | 典型头像题材举例 | 目标抽样权重 |
| --- | --- | --- | --- |
| `cartoon_retro_anime` | 85后–05后通用怀旧动漫 | 蓝胖子圆头机器猫风卡通、粗眉红衣搞怪小孩蜡笔漫、90年代赛璐璐黑猫、吉卜力水彩夏日云海 | **~15.0%** |
| `youth_meme_doodle` | 95后/00后店员与年轻熟客 | 韩系极简黑白线条小狗、头顶橘子泡温泉卡皮巴拉、眯眼嫌弃猫狗表情包、8-bit像素恐龙、盲盒公仔 | **~14.5%** |
| `cute_pets_closeup` | 全年龄养宠人群 | 0.5倍广角大鼻子金毛怼脸、打哈欠橘猫、蓝眼睛布偶猫、抱花生仓鼠、微笑萨摩耶歪头杀 | **~14.0%** |
| `fresh_ins_aesthetic` | 年轻女性客群、咖啡花店常客 | 阳光玻璃杯冰Dirty、牛皮纸白郁金香、橘子海落日波光、35mm胶片街角薄荷绿单车 | **~13.5%** |
| `folksy_kitschy_lucky` | 个体户老板、档口店主喜庆派 | Q版红金捧元宝财神摆件、摇手金色招财猫、红金双锦鲤戏水、开业花篮、翡翠平安扣 | **~13.5%** |
| `art_painting` | 文艺白领、设计师、主理人 | 梵高厚涂星空/向日葵油画、莫奈睡莲、克莱因蓝/莫兰迪肌理画、浮世绘海浪、植物水彩 | **~12.0%** |
| **`wechat_default_gray`** | **前台收银机号、送货大叔、临时号** | **微信官方默认头像：`#DFE1E5` 浅冷灰方块＋纯白圆头双肩剪影（`avatar-wx-default.jpg`）** | **`12%–15%` (~13.5%)** |
| `young_trendy_life` | 旅行背影剪影与不露脸潮酷日常 | **海边橘色日落远景背影剪影、雪山垭口冲锋衣背影、洱海栈道草帽背影**、不露脸手机壳对镜拍 | **~1.5%** |
| `middle_age_outdoor` | 沉稳长辈自然风景（零正脸） | 水库夜钓浮漂微光、自家阳台陶盆多肉、川西远山云海（**总权重严格 `≤ 15%`**） | **~1.0% (≤15%)** |
| `staff_avatar` *(仅工牌)* | **仅限小程序美业/顾问服务工牌** | 造型师/护理顾问店内工装半身照（**普通微信聊天严禁使用！全库占比与抽样严格 `≤ 4%`**） | **`≤ 4%` (~2.0%)** |

> **铁律验算**：六大主力高频类别（卡通动漫＋搞笑表情包/线条狗＋油画艺术＋INS花束咖啡＋招财猫/财神/锦鲤＋萌宠）合计 **`82.5% ≥ 82%`**（加上旅行背影与风景达 **`85.0%`**）；微信官方默认灰头像 **`13.5%`（严格落在 `12%–15%`）**；真人正脸照 **`≤ 4%`（且仅限工牌卡，微信会话 `0%`）**！

---

## 三、 四大宿主模式下的「UI 外壳策略 × 本土化头像与实拍图」双轨架构

| `host_mode` 宿主模式 | UI 视觉架构策略 | 头像与实拍图策略（每期必换！） | 本期图片存放路径 |
| --- | --- | --- | --- |
| `wechat-chat-locked`（微信单聊 / 群早报 / 服务通知） | **1:1 像素锁死**官方微信外壳（复制 `assets/templates/wechat-chat/*.html`） | **0% 真人正脸**！群成员/私聊双方按 **卡通/表情包/萌宠/招财/INS/油画 ＋ `12%–15%` 默认灰头像** 异类混搭；实拍配图当期新生成 | `apps/<store>/photos/` |
| `wechat-pay-locked`（个人微信转账 / 小程序商户支付） | **1:1 像素锁死**双支付母版（`personal-transfer.html` / `miniprogram-pay.html`） | **0% 真人正脸**！收付款双方微信头像、订单商品缩略图全部当期生成（或按槽位配默认灰头像） | `apps/<store>/photos/` |
| `desktop-crop-clone`（Notion / 飞书多维表 / 企微 SCRM / 桌面台账） | **1:1 像素锁死** `1420×1920 → 左中 1080×1920` 桌面克隆母版 | 外部客户多元非正脸微信头像、表格商品无标实拍缩略图全部当期新生成 | `apps/<store>/photos/` |
| `miniprogram-lego-combo`（千店千面行业小程序） | **4,405万+ 种参数化大厂与潮店积木组合**（`64色板+HSL微移 × 6审美流派 × 5门头 × 5导航 × 6主区 × 4底栏 × 卡片微变体`） | 门店横幅、无字商品图、顾客多元微信头像当期新生成；仅美业/主理人预约工牌按 `≤4%` 配工装照 | `apps/<store>/photos/` |

---

## 四、 本期独享图像精确像素规格与零乱码提示词准则

### 1. 标准像素尺寸与存储规范

| 资产类别 | 标准像素尺寸 | 画幅比例 | 存放路径示例 | 导出编码参数 |
| --- | --- | --- | --- | --- |
| **微信多元头像 / 默认灰头像 / 工牌头像** | **`400×400`** | `1:1` 正方 | `apps/<store>/photos/avatar-*.jpg` | JPEG `quality=92, subsampling=0` (`4:4:4`) |
| **门店室内 / 门头环境横幅** | **`1080×540`** | `2:1` 横屏 | `apps/<store>/photos/banner-store.jpg` | JPEG `quality=93, subsampling=0` (`4:4:4`) |
| **商品 / 服务项目实拍图** | **`600×600`** | `1:1` 正方 | `apps/<store>/photos/item-*.jpg` | JPEG `quality=92, subsampling=0` (`4:4:4`) |
| **手写单据 / 现场表计俯拍图**（按需） | **`1080×720`** | `3:2` 横屏 | `apps/<store>/photos/scene-*.jpg` | JPEG `quality=92, subsampling=0` (`4:4:4`) |

### 2. 零文字防乱码硬约束（Anti-Gibberish Guardrail）
生图工具在门头招牌、招财条幅、饮料杯贴上直接生成的汉字极易变成缺笔少画的“AI 鬼画符”！因此所有 Prompt 必须显式包含：
- **所有类型通用禁令**：`NO text, NO Chinese characters, NO English letters, NO speech bubbles, NO watermarks, NO brand logos`（即便是喜庆招财猫/财神摆件，也通过金元宝、红金配色、祥云纹样传达喜庆感，绝不在图里写字！店名、标签、价格全部交给 HTML DOM 高清渲染）。
- **写实摄影类附加指令**（门店横幅、商品图、旅行背影、生活实拍头像）：`natural smartphone sensor grain, authentic everyday Chinese lighting, candid unposed framing, NOT glossy stock photo`.

---

## 五、 无缝接入工作流：`compose_ui_recipe.py` → 生图 / 默认灰头像落盘 → PIL 居中裁切

### 第一步：运行配方器获取不撞车的「4400万级 UI 积木配方 ＋ 本土化多元头像生图单」

```powershell
python tools/compose_ui_recipe.py --episode E04 --query "宠物洗澡 预约"
```

返回的 `fresh_photo_generation_tasks` 已自动完成：
- 按「真人正脸 `≤4%`（仅工牌）、微信默认灰剪影 `12%–15%`、卡通/表情包/油画/INS/招财/萌宠 `82%+`」本土权重抽取与最近 5 期零撞车的图片任务；
- 绑定精确目标像素尺寸（`400x400` / `1080x540` / `600x600`）与本期本地保存路径 `apps/<store>/photos/...`。

### 第二步：调用 ChatGPT 生图工具并用 Python Pillow 无损居中裁切（`wechat_default_gray` 可直接复制 `avatar-wx-default.jpg`）

```python
import shutil
from pathlib import Path
from PIL import Image, ImageOps

def save_episode_photo(raw_image_path: str, target_path: str, width: int, height: int, quality: int = 92) -> dict:
    """将生图原图等比居中裁切（零拉伸变形）并输出为精确像素规格的 Retina JPEG。"""
    out = Path(target_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(raw_image_path) as im:
        fitted = ImageOps.fit(
            im.convert("RGB"),
            (width, height),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        fitted.save(out, format="JPEG", quality=quality, subsampling=0, optimize=True)

    size_bytes = out.stat().st_size
    assert size_bytes >= 4096, f"图片文件过小，疑似空白异常: {out}"
    with Image.open(out) as chk:
        assert chk.size == (width, height), f"像素尺寸不符: 期望 {(width, height)}, 实际 {chk.size}"
    return {"path": str(out), "dimensions": f"{width}x{height}", "kb": round(size_bytes / 1024, 2)}
```

### 第三步：多模态 `view_image` 双重质检
落盘渲染后，必须调用 `view_image` 核查：
1. 每张新生成的头像、门头与商品图**零乱码伪字、零水印、比例自然无挤压**，普通微信会话 **0 张真人正脸写实大头照**，同屏头像呈现真实的卡通/表情包/萌宠/招财/默认灰剪影混搭感；
2. 页面源码与图片路径 **100% 指向本期 `apps/<store>/photos/`**，零跨期偷懒直引 `assets/photos/`！
