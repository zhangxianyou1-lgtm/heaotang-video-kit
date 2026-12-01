"""Parametric Multi-Million Big-Tech/Trendy UI Recipe & Mainland-China Localized Photo CLI (R6.2 v2.1).

Eliminates cross-episode UI cloning, Western front-face headshot habits, and monochrome WeChat avatars:
1. **Parametric Multi-Million Combinatorial Lego Engine (`44,059,680` valid combinations)**:
   - `64` Curated Commercial/Trendy/Night Palettes × `5` WCAG-Verified Procedural HSL Shifts (`320` token sets)
   - `6` Aesthetic Genres (`commercial`, `brutalist-pop`, `editorial-minimal`, `pastel-cream`,
     `industrial-dense`, `dark-lounge`)
   - `3` Geometry Radii (`sharp`, `soft`, `pill`)
   - `5` Headers × `5` Navs × `6` Body Modules × `4` Bottom Docks
   - `60` Card Micro-Variants (`5 imgPos × 4 ctaStyle × 3 statusOS`)
   -> **8,811,936 discrete compatible combinations** (**44,059,680** with WCAG procedural HSL shifts)!
2. **Mainland China WeChat Avatar Reality (`9` WeChat Categories + Restricted Service Badge Portraits)**:
   - Front-facing real human headshots strictly `<= 4%` weight (restricted ONLY to stylist/consultant service badge cards; `0%` in ordinary WeChat chats; real-person WeChat photos are unidentifiable back-view travel/seaside silhouettes!)
   - `wechat_default_gray` (`12%–15%` weight): store register phones, busy uncles, delivery drivers & temp accounts using the official `#DFE1E5` gray silhouette avatar (`assets/photos/avatar-wx-default.jpg`)
   - `82%+` weight across `cartoon_retro_anime`, `youth_meme_doodle` (line-puppies/memes), `art_painting`, `fresh_ins_aesthetic` (flowers/coffee), `folksy_kitschy_lucky` (`招财猫/财神/锦鲤`), and `cute_pets_closeup`!
3. **History-Aware Anti-Collision Selector**:
   - Tracks recent episodes in local untracked `jobs/.ui_recipe_history.json` (or `--history-file`)
   - Guarantees zero adjacent/recent collisions across consecutive episodes.

Usage:
  python tools/compose_ui_recipe.py --episode E04 --query "宠物洗澡 预约"
  python tools/compose_ui_recipe.py --episode E05 --query "精酿酒馆 台球 夜宵" --seed 42
  python tools/compose_ui_recipe.py --self-check
"""
from __future__ import annotations

from pathlib import Path
import argparse
import colorsys
import hashlib
import itertools
import json
import re
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "tutorial/skills/client-scene-recreation"
CATALOG_PATH = SKILL_ROOT / "assets/catalog/ui_archetypes.json"
LEGO_KIT_ROOT = SKILL_ROOT / "assets/lego-kit"
FRESH_PHOTO_SPEC_PATH = SKILL_ROOT / "references/fresh-photo-generation-spec.md"
DEFAULT_HISTORY_PATH = ROOT / "jobs/.ui_recipe_history.json"

HARD_ANTI_REUSE_WARNING = (
    "严禁直接跨期照搬 `assets/photos/` 里的示例图片！必须调用生图工具为本期生成全新独享实拍图！"
)

PHOTO_GUARDRAIL = (
    "Shot on everyday smartphone camera in China, natural ambient lighting, subtle authentic "
    "smartphone sensor grain, candid unposed framing, crisp focus, NO text, NO Chinese characters, "
    "NO English letters, NO logos, NO signage words, NO watermarks, NOT glossy stock photo."
)

ART_AVATAR_GUARDRAIL = (
    "Square 1:1 avatar artwork, rich authentic texture, clean composition, "
    "NO text, NO Chinese characters, NO English letters, NO speech bubbles, NO signatures, "
    "NO watermarks, natural smartphone sensor grain overlay."
)

# ============================================================================
# 1. Exact Locked Axes Synced 1:1 with assets/lego-kit/{bigtech-lego.css,js}
# ============================================================================

SKINS: tuple[str, ...] = (
    "luckin-cobalt",
    "meituan-amber",
    "heytea-obsidian",
    "vant-crimson",
    "tdesign-blue",
    "wechat-emerald",
    "boka-teal",
    "bakery-espresso",
)

GENRES: tuple[str, ...] = (
    "commercial",         # Crisp TDesign/Vant/Meituan shadow cards
    "brutalist-pop",      # 2.5px solid #141414 borders + 5px 5px 0 #141414 hard offset shadow + pop tags
    "editorial-minimal",  # High-end boutique pure white canvas, hairline dividers, airy typography
    "pastel-cream",       # Bakery/pet/florist soft warm pastel cards, pillowy radii, zero harsh borders
    "industrial-dense",   # Hardware/wholesale compact high-density rows, tabular bold numbers
    "dark-lounge",        # #121418 dark-mode craft-beer/billiards/night-service charcoal cards + neon accents
)

RADII: tuple[str, ...] = ("sharp", "soft", "pill")

HEADERS: tuple[str, ...] = (
    "hero-banner-float",
    "compact-fulfillment-switch",
    "immersive-search-header",
    "community-service-card",
    "manager-kpi-strip",
)

NAVS: tuple[str, ...] = (
    "left-sidebar-rail",
    "capsule-scroll-pills",
    "indicator-bold-tabs",
    "segmented-control",
    "kingkong-5grid",
)

BODIES: tuple[str, ...] = (
    "sku-list-stepper",
    "sku-2col-grid",
    "booking-slot-matrix",
    "workorder-capacity-feed",
    "ledger-timeline-rows",
    "package-tier-cards",
)

DOCKS: tuple[str, ...] = (
    "floating-dark-pill-cart",
    "vant-submit-bar",
    "tabbar-4items",
    "action-dual-buttons",
)

CARD_IMG_POSITIONS: tuple[str, ...] = ("left", "right", "top", "circle", "compact-none")
CARD_CTA_STYLES: tuple[str, ...] = ("plus-circle", "pill-text", "stepper", "outline-btn")
STATUS_OS_MODES: tuple[str, ...] = ("ios", "android", "cropped")
PROCEDURAL_HSL_SHIFTS_DEG: tuple[int, ...] = (-8, -4, 0, 4, 8)

WECHAT_DEFAULT_GRAY_REL_PATH = "tutorial/skills/client-scene-recreation/assets/photos/avatar-wx-default.jpg"
WECHAT_DEFAULT_GRAY_ASSET = ROOT / WECHAT_DEFAULT_GRAY_REL_PATH

CORE6_AVATAR_CATEGORIES: tuple[str, ...] = (
    "cartoon_retro_anime",
    "youth_meme_doodle",
    "art_painting",
    "fresh_ins_aesthetic",
    "folksy_kitschy_lucky",
    "cute_pets_closeup",
)

AVATAR_CATEGORIES: tuple[str, ...] = (
    "cartoon_retro_anime",
    "youth_meme_doodle",
    "art_painting",
    "fresh_ins_aesthetic",
    "folksy_kitschy_lucky",
    "cute_pets_closeup",
    "wechat_default_gray",  # 12%-15% weight: store register phones, busy uncles, temp accounts (#DFE1E5 gray silhouette)
    "young_trendy_life",    # Back-view travel/seaside silhouettes & faceless lifestyle (ZERO front-facing portraits!)
    "middle_age_outdoor",   # Natural scenery/bonsai/fishing float (ZERO front-facing portraits, capped <= 15%!)
)

# Mainland China WeChat & Store UI Avatar Distribution Weights (sums to 1.000):
# - Front-facing human portraits (staff_avatar): <= 4% (0.020), restricted ONLY to stylist/consultant service badge cards!
# - Official WeChat default gray silhouette (wechat_default_gray): 12%-15% (0.135)
# - Core 6 diverse categories (cartoon/anime, memes/line-puppies, oil paintings, INS flowers/coffee, lucky figurines, pets): 82.5% (>= 82%!)
# - Unidentifiable back-view travel/seaside silhouettes + outdoor scenery: 2.0% (total non-default non-front-face = 84.5%)
CN_AVATAR_DISTRIBUTION_WEIGHTS: dict[str, float] = {
    "cartoon_retro_anime": 0.150,
    "youth_meme_doodle": 0.145,
    "cute_pets_closeup": 0.140,
    "fresh_ins_aesthetic": 0.135,
    "folksy_kitschy_lucky": 0.135,
    "art_painting": 0.120,
    "wechat_default_gray": 0.135,
    "young_trendy_life": 0.012,
    "middle_age_outdoor": 0.008,
    "staff_avatar": 0.020,
}


# ============================================================================
# 2. 64 Curated Real-World Palettes + WCAG 2.1 Procedural HSL Engine
# ============================================================================

def _pal(
    pid: str,
    name_zh: str,
    base_skin: str,
    genres: tuple[str, ...],
    primary: str,
    primary_soft: str,
    accent: str,
    bg: str,
    card_bg: str,
    ink: str,
    muted: str,
    border: str,
) -> dict:
    return {
        "id": pid,
        "name_zh": name_zh,
        "base_skin": base_skin,
        "suited_genres": genres,
        "tokens": {
            "primary": primary,
            "primarySoft": primary_soft,
            "accent": accent,
            "bg": bg,
            "cardBg": card_bg,
            "ink": ink,
            "muted": muted,
            "border": border,
        },
    }


CURATED_PALETTES: tuple[dict, ...] = (
    # --- Group 1: 16 Commercial Brand & Chain Retail Palettes ---
    _pal("luckin_klein_cobalt", "瑞幸克莱因深海蓝", "luckin-cobalt", ("commercial", "editorial-minimal", "industrial-dense"),
         "#0022AB", "#EEF2FF", "#D97706", "#F6F7FB", "#FFFFFF", "#141824", "#5B6478", "#E2E6F0"),
    _pal("meituan_flash_amber", "美团闪购琥珀活力橙", "meituan-amber", ("commercial", "brutalist-pop"),
         "#C2410C", "#FFF4E6", "#D97706", "#F5F6F8", "#FFFFFF", "#18191C", "#5E636E", "#E5E7EB"),
    _pal("tdesign_tencent_blue", "腾讯TDesign科技正蓝", "tdesign-blue", ("commercial", "industrial-dense"),
         "#0052D9", "#ECF2FE", "#E37318", "#F5F7FA", "#FFFFFF", "#18181B", "#525866", "#E3E6EB"),
    _pal("vant_youzan_crimson", "有赞微商城朱砂红", "vant-crimson", ("commercial", "brutalist-pop"),
         "#D90B24", "#FFF1F0", "#D97706", "#F7F8FA", "#FFFFFF", "#191919", "#5C5F66", "#EBEDF0"),
    _pal("wechat_native_emerald", "微信生态原生翠绿", "wechat-emerald", ("commercial", "industrial-dense"),
         "#067D42", "#E8F8F0", "#D97706", "#F6F7F8", "#FFFFFF", "#141A17", "#55635B", "#E2E8E5"),
    _pal("boka_salon_teal", "博卡美业松石青绿", "boka-teal", ("commercial", "editorial-minimal", "pastel-cream"),
         "#0F766E", "#CCFBF1", "#C2410C", "#F5F7F7", "#FFFFFF", "#13201F", "#526361", "#DCE6E5"),
    _pal("sam_club_royal_navy", "仓储会员深海藏青", "tdesign-blue", ("commercial", "industrial-dense"),
         "#004B8D", "#EBF4FF", "#0284C7", "#F4F6F9", "#FFFFFF", "#111827", "#4B5563", "#DCE3EC"),
    _pal("hema_ocean_azure", "鲜生水产海冰蔚蓝", "tdesign-blue", ("commercial", "industrial-dense"),
         "#0369A1", "#E0F2FE", "#EA580C", "#F4F8FB", "#FFFFFF", "#0F172A", "#475569", "#DBE7F0"),
    _pal("dingdong_fresh_leaf", "社区生鲜春芽翠绿", "wechat-emerald", ("commercial", "pastel-cream"),
         "#15803D", "#DCFCE7", "#EA580C", "#F5F8F6", "#FFFFFF", "#142118", "#4D5E52", "#DCE8DF"),
    _pal("jddj_instant_scarlet", "即时零售曜石烈红", "vant-crimson", ("commercial", "industrial-dense"),
         "#B91C1C", "#FEE2E2", "#2563EB", "#F6F6F7", "#FFFFFF", "#18181B", "#52525B", "#E4E4E7"),
    _pal("eleme_cerulean_ crisp", "同城专送晴空钴蓝", "tdesign-blue", ("commercial", "brutalist-pop"),
         "#1D4ED8", "#DBEAFE", "#D97706", "#F4F7FB", "#FFFFFF", "#111827", "#4B5563", "#DFE5F0"),
    _pal("chagee_oriental_cinnabar", "东方国风朱砂绛红", "vant-crimson", ("commercial", "editorial-minimal", "pastel-cream"),
         "#9E1B24", "#FCE8E9", "#92400E", "#FAF7F5", "#FFFFFF", "#211615", "#635350", "#EADFD9"),
    _pal("manner_espresso_brick", "街头精品咖啡红砖", "vant-crimson", ("commercial", "editorial-minimal", "brutalist-pop"),
         "#B8292F", "#FDECEC", "#18181B", "#F8F8F8", "#FFFFFF", "#171717", "#525252", "#E5E5E5"),
    _pal("atour_bamboo_indigo", "人文竹居黛青蓝灰", "boka-teal", ("commercial", "editorial-minimal"),
         "#1F4E5F", "#E6F0F3", "#9A5B25", "#F6F7F7", "#FFFFFF", "#182226", "#546369", "#DFE6E9"),
    _pal("iris_boutique_violet", "都市生活馆鸢尾深紫", "luckin-cobalt", ("commercial", "pastel-cream"),
         "#6D28D9", "#F3E8FF", "#DB2777", "#F8F7FC", "#FFFFFF", "#1E1B2E", "#5B5670", "#E6E2F2"),
    _pal("forest_outdoor_kelly", "山系露营松针森绿", "wechat-emerald", ("commercial", "editorial-minimal"),
         "#166534", "#DCFCE7", "#B45309", "#F5F7F4", "#FFFFFF", "#162019", "#526055", "#DDE5DD"),

    # --- Group 2: 10 Brutalist-Pop Youth Trendy Shop Palettes ---
    _pal("tagi_pop_cobalt_lemon", "潮牌杂货克莱因撞明黄", "luckin-cobalt", ("brutalist-pop", "commercial"),
         "#1D4ED8", "#DBEAFE", "#CA8A04", "#FEFCE8", "#FFFFFF", "#141414", "#3F3F46", "#141414"),
    _pal("shake_burger_kelly_pop", "美式汉堡复古绿撞橙", "wechat-emerald", ("brutalist-pop", "commercial"),
         "#15803D", "#DCFCE7", "#C2410C", "#FFFBEB", "#FFFFFF", "#141414", "#404040", "#141414"),
    _pal("acid_berry_magenta", "多巴胺甜酷莓果玫红", "vant-crimson", ("brutalist-pop", "pastel-cream"),
         "#BE185D", "#FCE7F3", "#1D4ED8", "#FFF5F9", "#FFFFFF", "#141414", "#44403C", "#141414"),
    _pal("retro_diner_tomato", "复古快餐番茄红撞奶白", "vant-crimson", ("brutalist-pop", "commercial"),
         "#DC2626", "#FEE2E2", "#B45309", "#FFFDF7", "#FFFFFF", "#141414", "#44403C", "#141414"),
    _pal("vinyl_electric_purple", "黑胶咖啡电光紫撞青", "luckin-cobalt", ("brutalist-pop", "commercial"),
         "#6D28D9", "#EDE9FE", "#0F766E", "#FAF8FF", "#FFFFFF", "#141414", "#3F3F46", "#141414"),
    _pal("skate_street_tangerine", "街头滑板炽热焦橙黑", "meituan-amber", ("brutalist-pop", "commercial"),
         "#C2410C", "#FFEDD5", "#18181B", "#FAF9F6", "#FFFFFF", "#141414", "#3F3F46", "#141414"),
    _pal("risograph_ultramarine", "独立插画孔版宝蓝撞粉", "tdesign-blue", ("brutalist-pop", "commercial"),
         "#1E40AF", "#DBEAFE", "#BE123C", "#F8FAFC", "#FFFFFF", "#141414", "#334155", "#141414"),
    _pal("gashapon_teal_coral", "潮玩扭蛋青绿撞珊瑚", "boka-teal", ("brutalist-pop", "commercial"),
         "#0F766E", "#CCFBF1", "#BE123C", "#F5FBF9", "#FFFFFF", "#141414", "#3F3F46", "#141414"),
    _pal("lemon_tea_punch_green", "暴打柠茶鲜绿撞柠黄", "wechat-emerald", ("brutalist-pop", "commercial"),
         "#15803D", "#DCFCE7", "#A16207", "#F7FEE7", "#FFFFFF", "#141414", "#3F3F46", "#141414"),
    _pal("bagel_mustard_ink", "手作贝果浓墨撞芥末黄", "heytea-obsidian", ("brutalist-pop", "editorial-minimal"),
         "#18181B", "#FEF08A", "#B45309", "#FEFCE8", "#FFFFFF", "#141414", "#404040", "#141414"),

    # --- Group 3: 10 Editorial-Minimal Boutique & Studio Palettes ---
    _pal("heytea_obsidian_gold", "喜茶极简曜石黑金", "heytea-obsidian", ("editorial-minimal", "commercial"),
         "#18181B", "#F4F4F5", "#9A6B32", "#FFFFFF", "#FFFFFF", "#18181B", "#52525B", "#E4E4E7"),
    _pal("aesop_apothecary_umber", "草本实验室深棕琥珀", "bakery-espresso", ("editorial-minimal", "pastel-cream"),
         "#3F2E21", "#F5EFE6", "#9A5828", "#FCFAF6", "#FFFFFF", "#231B14", "#665A4E", "#E6DFD5"),
    _pal("lelabo_concrete_charcoal", "极简买手水泥冷灰墨", "heytea-obsidian", ("editorial-minimal", "industrial-dense"),
         "#27272A", "#F4F4F5", "#52525B", "#FAFAFA", "#FFFFFF", "#18181B", "#52525B", "#E4E4E7"),
    _pal("muji_unbleached_crimson", "无印原木本白深茜红", "vant-crimson", ("editorial-minimal", "pastel-cream"),
         "#7F1D1D", "#F9EBEB", "#78716C", "#FBF9F6", "#FFFFFF", "#1C1917", "#57534E", "#E7E5E4"),
    _pal("celadon_gallery_jade", "东方茶空间青瓷墨绿", "boka-teal", ("editorial-minimal", "pastel-cream"),
         "#28524A", "#EAF2F0", "#854D0E", "#F9FBFA", "#FFFFFF", "#162421", "#536360", "#DFE8E6"),
    _pal("atelier_slate_navy", "光影约拍馆深岩灰蓝", "heytea-obsidian", ("editorial-minimal", "commercial"),
         "#1E293B", "#F1F5F9", "#9A5B25", "#FFFFFF", "#FFFFFF", "#0F172A", "#475569", "#E2E8F0"),
    _pal("pilates_sage_olive", "普拉提禅意橄榄深绿", "wechat-emerald", ("editorial-minimal", "pastel-cream"),
         "#3F6212", "#ECFCCB", "#78350F", "#FAFCF8", "#FFFFFF", "#1A2E05", "#4D5E3C", "#E2EBD8"),
    _pal("optician_titanium_blue", "设计师眼镜钛灰藏蓝", "luckin-cobalt", ("editorial-minimal", "industrial-dense"),
         "#1E3A8A", "#EFF6FF", "#475569", "#FFFFFF", "#FFFFFF", "#0F172A", "#475569", "#E2E8F0"),
    _pal("bridal_champagne_taupe", "高定妆造暖灰香槟棕", "heytea-obsidian", ("editorial-minimal", "pastel-cream"),
         "#44403C", "#F5F5F4", "#92400E", "#FDFCFB", "#FFFFFF", "#1C1917", "#57534E", "#E7E5E4"),
    _pal("ceramic_kiln_terracotta", "手作器皿陶土赤褐", "bakery-espresso", ("editorial-minimal", "pastel-cream"),
         "#9A3412", "#FFEDD5", "#78350F", "#FDFBF9", "#FFFFFF", "#27160E", "#634B41", "#ECDFD8"),

    # --- Group 4: 10 Pastel-Cream Bakery / Pet / Florist Palettes ---
    _pal("bakery_oat_espresso", "手作烘焙暖燕麦可可", "bakery-espresso", ("pastel-cream", "commercial"),
         "#8C4215", "#FEF3C7", "#B45309", "#FAF6F0", "#FFFFFF", "#291D14", "#6B5848", "#EFE6D8"),
    _pal("holiland_blush_berry", "法式甜品奶油树莓粉", "vant-crimson", ("pastel-cream", "commercial"),
         "#BE185D", "#FCE7F3", "#9D174D", "#FFF8FA", "#FFFFFF", "#2A1520", "#6E505F", "#F5E1E9"),
    _pal("pet_apricot_caramel", "萌宠洗护杏仁焦糖奶白", "bakery-espresso", ("pastel-cream", "commercial"),
         "#B45309", "#FEF3C7", "#0F766E", "#FFFBF4", "#FFFFFF", "#271C12", "#695847", "#F2E7D5"),
    _pal("cat_mint_pistachio", "猫咪无应激开心果奶绿", "boka-teal", ("pastel-cream", "commercial"),
         "#0F766E", "#CCFBF1", "#B45309", "#F4FBF9", "#FFFFFF", "#132624", "#4F6966", "#D9EFEA"),
    _pal("florist_peony_rosewood", "自然花艺豆沙玫瑰粉白", "vant-crimson", ("pastel-cream", "editorial-minimal"),
         "#9F1239", "#FFE4E6", "#15803D", "#FFF9FA", "#FFFFFF", "#261419", "#694F56", "#F3E1E5"),
    _pal("uji_matcha_oatmilk", "宇治抹茶燕麦厚乳绿", "wechat-emerald", ("pastel-cream", "commercial"),
         "#2F6324", "#E6F4EA", "#92400E", "#F7FAF5", "#FFFFFF", "#192616", "#53644E", "#E0EBDC"),
    _pal("taro_lavender_cream", "手作芋泥香芋奶紫", "luckin-cobalt", ("pastel-cream", "commercial"),
         "#6D28D9", "#EDE9FE", "#BE185D", "#FAF7FF", "#FFFFFF", "#211832", "#5D5273", "#E9E2F6"),
    _pal("butterful_warm_brioche", "黄油面包布里欧修暖金", "bakery-espresso", ("pastel-cream", "editorial-minimal"),
         "#78350F", "#FEF3C7", "#B45309", "#FEFDF8", "#FFFFFF", "#241911", "#665547", "#EFE8D8"),
    _pal("baby_cotton_periwinkle", "亲子绘本云朵棉柔蓝", "tdesign-blue", ("pastel-cream", "commercial"),
         "#1D4ED8", "#DBEAFE", "#C2410C", "#F6FAFF", "#FFFFFF", "#152238", "#50607A", "#DFEAFA"),
    _pal("persimmon_latte_cream", "秋日柿柿如意暖奶油橙", "meituan-amber", ("pastel-cream", "commercial"),
         "#C2410C", "#FFEDD5", "#15803D", "#FFF9F5", "#FFFFFF", "#291811", "#6B5349", "#F3E4DA"),

    # --- Group 5: 8 Industrial-Dense Hardware / Wholesale / Logistics Palettes ---
    _pal("makita_tool_cyan_teal", "五金机电工业青蓝", "boka-teal", ("industrial-dense", "commercial"),
         "#0E7490", "#CFFAFE", "#C2410C", "#F1F5F8", "#FFFFFF", "#0F172A", "#475569", "#CBD5E1"),
    _pal("bosch_engineering_navy", "精密汽配工程钢蓝", "tdesign-blue", ("industrial-dense", "commercial"),
         "#1E40AF", "#DBEAFE", "#DC2626", "#F1F5F9", "#FFFFFF", "#0F172A", "#475569", "#CBD5E1"),
    _pal("worksite_amber_steel", "建材五金重工琥珀棕", "meituan-amber", ("industrial-dense", "commercial"),
         "#B45309", "#FEF3C7", "#1D4ED8", "#F3F4F6", "#FFFFFF", "#111827", "#4B5563", "#D1D5DB"),
    _pal("agri_market_forest", "果品农批过磅翠竹绿", "wechat-emerald", ("industrial-dense", "commercial"),
         "#15803D", "#DCFCE7", "#B91C1C", "#F2F6F3", "#FFFFFF", "#111C14", "#4B594F", "#CBD8CE"),
    _pal("coldchain_arctic_blue", "水产冻品冷链深海蓝", "tdesign-blue", ("industrial-dense", "commercial"),
         "#0369A1", "#E0F2FE", "#D97706", "#F0F5F9", "#FFFFFF", "#0F172A", "#475569", "#CBD5E1"),
    _pal("express_cargo_crimson", "快运档口高对比深红", "vant-crimson", ("industrial-dense", "commercial"),
         "#B91C1C", "#FEE2E2", "#1E40AF", "#F4F4F5", "#FFFFFF", "#18181B", "#52525B", "#D4D4D8"),
    _pal("wholesale_ledger_slate", "副食批发进销存钢灰", "heytea-obsidian", ("industrial-dense", "editorial-minimal"),
         "#334155", "#E2E8F0", "#C2410C", "#F1F5F9", "#FFFFFF", "#0F172A", "#475569", "#CBD5E1"),
    _pal("plumbing_copper_rust", "水暖管材紫铜深褐", "bakery-espresso", ("industrial-dense", "commercial"),
         "#9A3412", "#FFEDD5", "#0369A1", "#F5F4F2", "#FFFFFF", "#1C1917", "#57534E", "#D6D3D1"),

    # --- Group 6: 10 Dark-Lounge Craft-Beer / Billiards / Night-Service Palettes ---
    _pal("dark_craft_hop_amber", "精酿酒馆琥珀流金夜色", "meituan-amber", ("dark-lounge",),
         "#F59E0B", "#2D2414", "#FBBF24", "#121418", "#1B1F27", "#F3F5F8", "#94A3B8", "#2C3340"),
    _pal("dark_billiards_neon_emerald", "24h自助台球翡翠霓虹黑", "wechat-emerald", ("dark-lounge",),
         "#10B981", "#132A23", "#34D399", "#101413", "#18201E", "#F1F7F5", "#94A8A1", "#283632"),
    _pal("dark_esports_cyber_cyan", "电竞潮玩馆赛博冰青黑", "boka-teal", ("dark-lounge",),
         "#22D3EE", "#132830", "#F472B6", "#0F131A", "#181E29", "#F1F5F9", "#94A3B8", "#2A3447"),
    _pal("dark_izakaya_lantern_coral", "深夜烧鸟屋暖珊瑚夜色", "vant-crimson", ("dark-lounge",),
         "#FB7185", "#301920", "#FBBF24", "#141216", "#1F1B23", "#F8F3F5", "#A89BA0", "#342D3B"),
    _pal("dark_barber_whisky_gold", "男士复古油头馆威士忌金", "heytea-obsidian", ("dark-lounge",),
         "#E2B170", "#2B241B", "#F59E0B", "#121214", "#1C1C21", "#F4F4F6", "#A1A1AA", "#2E2E36"),
    _pal("dark_ktv_electric_violet", "自助K歌影音室星云紫黑", "luckin-cobalt", ("dark-lounge",),
         "#A78BFA", "#231D36", "#38BDF8", "#12101B", "#1B1829", "#F5F3FF", "#A39EB8", "#302A47"),
    _pal("dark_carclub_cobalt_volt", "夜间超跑洗美电光蓝黑", "tdesign-blue", ("dark-lounge",),
         "#38BDF8", "#142636", "#FACC15", "#0F141C", "#18202C", "#F0F6FC", "#94A3B8", "#293649"),
    _pal("dark_bbq_charcoal_flame", "夜市炭火烧烤炽橙暗黑", "meituan-amber", ("dark-lounge",),
         "#FB923C", "#2F1E14", "#FACC15", "#151210", "#211C19", "#FAF5F0", "#A89B91", "#362E29"),
    _pal("dark_gym_iron_lime", "24h无人铁馆荧光青柠黑", "wechat-emerald", ("dark-lounge",),
         "#A3E635", "#222B14", "#22D3EE", "#111411", "#1A1F1A", "#F4F7F4", "#9CA89C", "#2C352C"),
    _pal("dark_spa_moonlight_teal", "晚间音疗足道月光青黛", "boka-teal", ("dark-lounge",),
         "#2DD4BF", "#132B29", "#FBBF24", "#101617", "#182224", "#F0FAFA", "#93A8AC", "#28383B"),
)


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    ri = max(0, min(255, round(r * 255)))
    gi = max(0, min(255, round(g * 255)))
    bi = max(0, min(255, round(b * 255)))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def _rel_luminance(hex_color: str) -> float:
    r, g, b = _hex_to_rgb(hex_color)

    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def wcag_contrast_ratio(hex_a: str, hex_b: str) -> float:
    l1 = _rel_luminance(hex_a)
    l2 = _rel_luminance(hex_b)
    bright, dark = (l1, l2) if l1 >= l2 else (l2, l1)
    return (bright + 0.05) / (dark + 0.05)


def apply_procedural_hsl_variation(base_tokens: dict[str, str], genre: str, hue_shift_deg: int) -> dict[str, str]:
    """Apply subtle procedural HSL hue variation while strictly clamping lightness to WCAG >= 4.5:1."""
    tokens = dict(base_tokens)

    for key in ("primary", "accent"):
        r, g, b = _hex_to_rgb(tokens[key])
        h, l_val, s = colorsys.rgb_to_hls(r, g, b)
        if hue_shift_deg != 0 and s > 0.08:
            h = (h + hue_shift_deg / 360.0) % 1.0
        # Enforce WCAG contrast against cardBg (and #FFFFFF button label on light genres)
        if genre == "dark-lounge":
            while wcag_contrast_ratio(_rgb_to_hex(*colorsys.hls_to_rgb(h, l_val, s)), tokens["cardBg"]) < 4.6 and l_val < 0.86:
                l_val = min(0.86, l_val + 0.02)
        else:
            if key == "primary":
                while wcag_contrast_ratio(_rgb_to_hex(*colorsys.hls_to_rgb(h, l_val, s)), "#FFFFFF") < 4.6 and l_val > 0.12:
                    l_val = max(0.12, l_val - 0.02)
        tokens[key] = _rgb_to_hex(*colorsys.hls_to_rgb(h, l_val, s))

    return tokens


# ============================================================================
# 3. Combinatorial Compatibility Rules & Exact Multi-Million Space Math
# ============================================================================

def is_compatible_structural_combo(
    genre: str,
    radius: str,
    header: str,
    nav: str,
    body: str,
    dock: str,
) -> bool:
    """Filter out cramped/mismatched structural combinations while preserving >2,500,000 valid UIs."""
    # 1. Width protection: 22% left sidebar + wide 2-col waterfall or 4-col booking grid is cramped
    if nav == "left-sidebar-rail" and body in ("sku-2col-grid", "booking-slot-matrix"):
        return False
    # 2. Internal workbench bodies/headers don't pair with consumer takeout pill cart
    if body in ("workorder-capacity-feed", "ledger-timeline-rows") and dock == "floating-dark-pill-cart":
        return False
    if header == "manager-kpi-strip" and dock == "floating-dark-pill-cart":
        return False
    # 3. Aesthetic genre <-> radius harmony
    if genre == "pastel-cream" and radius == "sharp":
        return False
    if genre == "industrial-dense" and radius == "pill":
        return False
    return True


def valid_card_variants_for_body(body: str) -> list[tuple[str, str, str]]:
    """Return ergonomic `(imgPos, ctaStyle, statusOS)` tuples compatible with `body`."""
    out: list[tuple[str, str, str]] = []
    for img_pos, cta_style, status_os in itertools.product(CARD_IMG_POSITIONS, CARD_CTA_STYLES, STATUS_OS_MODES):
        if body == "sku-2col-grid" and img_pos in ("left", "right", "compact-none"):
            continue
        out.append((img_pos, cta_style, status_os))
    return out


PALETTES_BY_GENRE: dict[str, tuple[dict, ...]] = {
    g: tuple(p for p in CURATED_PALETTES if g in p["suited_genres"])
    for g in GENRES
}

COMPATIBLE_STRUCTURAL_COMBOS: tuple[tuple[str, str, str, str, str, str], ...] = tuple(
    (genre, radius, header, nav, body, dock)
    for genre, radius, header, nav, body, dock in itertools.product(
        GENRES, RADII, HEADERS, NAVS, BODIES, DOCKS
    )
    if is_compatible_structural_combo(genre, radius, header, nav, body, dock)
)


def _compute_combinatorial_space_sizes() -> tuple[int, int]:
    discrete_64 = 0
    for genre, _radius, _header, _nav, body, _dock in COMPATIBLE_STRUCTURAL_COMBOS:
        n_pal = len(PALETTES_BY_GENRE[genre])
        n_cv = len(valid_card_variants_for_body(body))
        discrete_64 += n_pal * n_cv
    parametric_hsl = discrete_64 * len(PROCEDURAL_HSL_SHIFTS_DEG)
    return discrete_64, parametric_hsl


DISCRETE_COMPATIBLE_SPACE_SIZE, COMBINATORIAL_SPACE_SIZE = _compute_combinatorial_space_sizes()


# ============================================================================
# 4. Mainland-China Localized WeChat Avatar Bank (9 Categories) + Commercial Bank
# ============================================================================

def _av(
    pid: str,
    cat: str,
    label_zh: str,
    desc_en: str,
    is_art: bool = False,
    default_asset: str = "",
) -> dict[str, str]:
    guard = ART_AVATAR_GUARDRAIL if is_art else PHOTO_GUARDRAIL
    entry: dict[str, str] = {
        "id": pid,
        "kind": "wechat_avatar",
        "avatar_category": cat,
        "dimensions": "400x400",
        "label_zh": label_zh,
        "prompt": f"{desc_en} {guard}",
    }
    if default_asset:
        entry["default_asset"] = default_asset
    return entry


def _av_wx_gray(pid: str, role_zh: str) -> dict[str, str]:
    return _av(
        pid,
        "wechat_default_gray",
        f"微信官方默认灰底白剪影头像（{role_zh}）",
        "Authentic WeChat default user avatar icon: flat soft cool-gray #DFE1E5 square background with a centered crisp pure-white rounded head circle and smooth rounded shoulder silhouette.",
        is_art=True,
        default_asset=WECHAT_DEFAULT_GRAY_REL_PATH,
    )


WECHAT_AVATAR_BANK: tuple[dict[str, str], ...] = (
    # --- 1. cartoon_retro_anime (21 prompts) ---
    _av("av_anime_blue_bell_cat", "cartoon_retro_anime", "童年圆头蓝白铃铛机器猫风卡通头像",
        "Nostalgic 1990s Japanese TV anime cel-shaded illustration of a cheerful round blue-and-white futuristic robot cat wearing a small golden collar bell eating a dorayaki pancake against a sunny sky.", True),
    _av("av_anime_cheeky_brows_kid", "cartoon_retro_anime", "粗眉红衣搞怪小男孩蜡笔动画风头像",
        "Playful retro crayon-and-marker anime cartoon avatar of a cheeky 5-year-old Asian kindergarten boy with thick black eyebrows, red t-shirt, and goofy grin doing a peace sign on warm cream paper.", True),
    _av("av_anime_90s_crescent_blackcat", "cartoon_retro_anime", "90年代赛璐璐额头月牙黑猫复古动画头像",
        "Retro 1990s VHS cel-shaded anime close-up of a sleek black cat with golden eyes and a tiny crescent moon mark on its forehead sitting on a moonlit rooftop.", True),
    _av("av_anime_ghibli_summer_clouds", "cartoon_retro_anime", "吉卜力水彩夏日积雨云与绿草坡动画头像",
        "Hand-painted Ghibli-inspired gouache anime landscape square avatar showing towering fluffy white summer cumulonimbus clouds above a lush sunlit green hillside meadow.", True),
    _av("av_anime_ink_wash_little_monk", "cartoon_retro_anime", "上海美影厂水墨风憨态小和尚扫叶头像",
        "Classic 1980s Chinese ink-wash animation style illustration of a cute chubby little novice monk sleeping peacefully beside a bamboo broom under autumn leaves.", True),
    _av("av_anime_chibi_shiba_ramen", "cartoon_retro_anime", "治愈系Q版柴犬厨师端拉面动漫头像",
        "Warm cozy anime illustration of a smiling chibi Shiba Inu dog wearing a tied white headband happily holding a steaming ceramic bowl of noodles.", True),
    _av("av_anime_retro_seaside_breeze", "cartoon_retro_anime", "90年代复古赛璐璐海边微风少女背影头像",
        "Vintage 90s cel-animation frame with subtle film grain showing a short-haired girl in summer school uniform looking out at sparkling cobalt ocean waves from behind.", True),
    _av("av_anime_pink_puff_star", "cartoon_retro_anime", "软萌粉色圆球小精灵骑黄星卡通头像",
        "Cute pastel-colored 2D cartoon illustration of a joyful chubby round pink puffball creature floating among sparkling yellow stars in a dreamy lavender sky.", True),
    _av("av_anime_forest_leaf_umbrella", "cartoon_retro_anime", "水彩童话风圆肚森林毛绒精灵撑荷叶头像",
        "Storybook watercolor anime illustration of a gentle plump gray furry forest spirit holding a giant green taro leaf umbrella in soft summer rain.", True),
    _av("av_anime_hotblood_hoops_90s", "cartoon_retro_anime", "90年代热血篮球少年红球衣扣篮剪影头像",
        "Dynamic retro 1990s cel-shaded sports anime illustration of a spiky-haired teenage basketball player leaping toward the rim in sunset stadium light.", True),
    _av("av_anime_kotatsu_tangerine_cat", "cartoon_retro_anime", "暖冬被炉上趴着睡午觉的三花猫动漫头像",
        "Cozy slice-of-life anime cel art of a plump calico cat sleeping next to a bowl of peeled tangerines on a warm wooden table.", True),
    _av("av_anime_watercolor_paper_plane", "cartoon_retro_anime", "新海诚风绚烂晚霞与白色纸飞机动画头像",
        "Luminous anime sky painting with vivid violet-and-amber twilight clouds and a single white paper airplane gliding across sunbeams.", True),
    _av("av_anime_retro_mecha_chibi", "cartoon_retro_anime", "复古Q版红白机甲小机器人头像",
        "Chunky retro 1980s chibi toy robot head illustration in glossy red, white, and yellow cel shading with glowing friendly visor eyes.", True),
    _av("av_anime_frog_yellow_raincoat", "cartoon_retro_anime", "绘本风穿黄雨衣小青蛙踩水坑卡通头像",
        "Charming children's picture-book crayon-and-watercolor illustration of a tiny green frog wearing bright yellow rain boots splashing in a puddle.", True),
    _av("av_anime_strawhat_sunny_ocean", "cartoon_retro_anime", "草帽海风少年背对镜头看大海热血动漫头像",
        "Vibrant cel-shaded anime illustration from behind of a straw-hat youth sitting on a wooden ship railing gazing out over sunlit turquoise sea.", True),
    _av("av_anime_white_fox_lantern", "cartoon_retro_anime", "国漫风提暖光小灯笼Q版小白狐头像",
        "Cute modern Chinese 2D animation illustration of a fluffy white baby fox spirit carrying a tiny glowing warm amber paper lantern in bamboo mist.", True),
    _av("av_anime_panda_bamboo_teacup", "cartoon_retro_anime", "复古动画风抱竹筒喝茶圆滚滚熊猫头像",
        "Nostalgic Shanghai-animation-inspired gouache cartoon of a chubby baby panda happily hugging a green bamboo cup under dappled shade.", True),
    _av("av_anime_train_window_sunset", "cartoon_retro_anime", "动画电影感绿皮火车窗外金色麦浪晚霞头像",
        "Cinematic anime background painting viewed through a train window showing golden sunset wheat fields and power lines rushing past.", True),
    _av("av_anime_penguin_chef_onigiri", "cartoon_retro_anime", "治愈动画风捏饭团戴厨师帽小企鹅头像",
        "Warm hand-drawn anime cel illustration of a tiny round penguin wearing a mini chef hat holding a triangular rice ball.", True),
    _av("av_anime_little_witch_broom_cat", "cartoon_retro_anime", "吉卜力风红蝴蝶结少女与黑猫屋顶远眺背影头像",
        "Painterly anime illustration from behind of a girl with a red ribbon bow and a small black cat perched on terracotta roof tiles overlooking a harbor town.", True),
    _av("av_anime_sleepy_bear_cloud", "cartoon_retro_anime", "柔和蜡笔童话风趴在云朵上睡觉小棕熊头像",
        "Soft pastel crayon cartoon illustration of a peaceful baby brown bear napping on a fluffy cream cloud surrounded by tiny stars.", True),

    # --- 2. youth_meme_doodle (21 prompts) ---
    _av("av_meme_korean_line_puppy", "youth_meme_doodle", "韩系极简黑白线条小狗比心涂鸦头像",
        "Minimalist trendy Korean doodle illustration on warm off-white paper of a floppy-eared white Maltese line-art puppy drawn with wobbly black marker strokes and tiny pink blush cheeks.", True),
    _av("av_meme_capybara_orange_zen", "youth_meme_doodle", "情绪稳定头顶橘子泡温泉卡皮巴拉头像",
        "Funny adorable candid close-up of a completely unbothered capybara soaking in steaming water with two bright orange tangerines balanced calmly on top of its head."),
    _av("av_meme_squinting_judgy_cat", "youth_meme_doodle", "眯眼嫌弃脸大橘猫搞笑表情包风头像",
        "Hilarious candid smartphone close-up of a chubby ginger cat squinting suspiciously sideways at the camera like a classic speechless reaction meme."),
    _av("av_meme_sideeye_shiba_doge", "youth_meme_doodle", "歪头斜眼偷瞄柴犬经典搞笑大头照头像",
        "Funny close-up home photo of a Shiba Inu dog giving an exaggerated skeptical side-eye glance with raised eyebrows."),
    _av("av_meme_pixel_8bit_knight", "youth_meme_doodle", "复古8-bit像素风戴耳机小恐龙头像",
        "Crisp colorful 16-bit retro pixel-art square avatar of a cute green little pixel dinosaur wearing chunky headphones on a pastel teal background.", True),
    _av("av_meme_blindbox_vinyl_bunny", "youth_meme_doodle", "潮玩盲盒磨砂马卡龙宇航兔公仔头像",
        "Macro tabletop photo of a cute designer blind-box matte-vinyl chubby astronaut bunny figurine in pastel mint and peach under soft studio lighting."),
    _av("av_meme_cool_sunglasses_duck", "youth_meme_doodle", "戴墨镜拽酷小白鸭手绘简笔搞怪头像",
        "Quirky flat hand-drawn doodle of a chubby white duck wearing tiny black pixel sunglasses looking effortlessly cool on a butter-yellow background.", True),
    _av("av_meme_dramatic_stick_cat", "youth_meme_doodle", "潦草简笔画委屈猫猫头流泪搞笑头像",
        "Funny minimalist MS-Paint-style black-line doodle on white background of a round-headed stick cat with huge dramatic watery cartoon eyes.", True),
    _av("av_meme_shocked_hamster_macro", "youth_meme_doodle", "瞳孔地震双手捂嘴小仓鼠搞笑抓拍头像",
        "Ultra-funny candid macro photo of a tiny Syrian hamster holding both tiny paws to its plump cheeks with a hilarious surprised expression."),
    _av("av_meme_sleepy_monday_sloth", "youth_meme_doodle", "黑眼圈打哈欠打工人树懒手绘头像",
        "Cute humorous pastel marker illustration of a sleepy sloth hugging a giant pillow with droopy half-open eyes.", True),
    _av("av_meme_clay_chubby_dino", "youth_meme_doodle", "超轻粘土手作呆萌圆肚小怪兽头像",
        "Close-up photo of a handmade colorful polymer-clay chubby round blue monster figurine with goofy googly eyes on a wooden desk."),
    _av("av_meme_windswept_alpaca", "youth_meme_doodle", "发型炸毛呆萌羊驼大头搞笑实拍头像",
        "Funny outdoor close-up smartphone shot of a white fluffy alpaca with hilariously wind-blown bangs covering its eyes against a blue sky."),
    _av("av_meme_waddle_penguin_doodle", "youth_meme_doodle", "肚皮滑行圆滚滚小企鹅涂鸦头像",
        "Playful pastel crayon doodle of a round tuxedo baby penguin sliding happily on its belly across pale blue ice.", True),
    _av("av_meme_happy_toast_bread", "youth_meme_doodle", "微笑竖大拇指荷包蛋烤吐司可爱涂鸦头像",
        "Kawaii Japanese-style marker illustration of a golden toasted bread slice with a sunny-side-up egg face giving a cheerful thumbs-up.", True),
    _av("av_meme_line_puppy_boba", "youth_meme_doodle", "线条小狗捧珍珠奶茶鼓腮帮简笔涂鸦头像",
        "Playful Korean marker line-art doodle on cream paper of a chubby white puppy slurping iced bubble tea with rosy cheeks.", True),
    _av("av_meme_polite_smile_frog", "youth_meme_doodle", "礼貌假笑绿青蛙玩偶搞笑静物抓拍头像",
        "Funny candid desk snapshot of a plush green frog doll sitting stiffly upright with an awkwardly polite closed-mouth smile."),
    _av("av_meme_derpy_orange_kitten_blur", "youth_meme_doodle", "高糊动态抓拍飞扑小橘猫搞笑表情包头像",
        "Hilarious slightly motion-blurred home smartphone shot of a tiny ginger kitten mid-jump with wide excited eyes."),
    _av("av_meme_crayon_potato_couch", "youth_meme_doodle", "躺平小土豆盖被子手绘简笔搞怪头像",
        "Humorous flat crayon doodle of a cute round potato character tucked cozy under a checkered blanket refusing to get up.", True),
    _av("av_meme_chubby_seal_pillow", "youth_meme_doodle", "圆成球的海豹团子眯眼微笑搞怪头像",
        "Funny close-up photo of an ultra-round spotted seal resting on pebbles with a blissful squinting smile."),
    _av("av_meme_doodle_bear_coffee", "youth_meme_doodle", "灵魂画手黑眼圈小熊端冰美式涂鸦头像",
        "Wobbly black-ink doodle on ivory paper of a tiny round bear with sleepy eye bags holding an oversized cup of iced coffee.", True),
    _av("av_meme_goose_flower_hat", "youth_meme_doodle", "戴小碎花草帽大白鹅歪头搞怪头像",
        "Funny charming outdoor smartphone close-up of a white domestic goose wearing a tiny woven straw hat tilting its head."),

    # --- 3. art_painting (19 prompts) ---
    _av("av_art_vangogh_starry_swirl", "art_painting", "梵高厚涂旋转星夜深蓝金黄油画局部头像",
        "Expressive post-impressionist thick impasto oil painting canvas detail inspired by Van Gogh showing swirling cobalt-blue night sky, luminous crescent moon, and golden stars.", True),
    _av("av_art_vangogh_sunflowers_impasto", "art_painting", "梵高风厚重笔触金黄向日葵油画头像",
        "Vibrant heavy palette-knife oil painting close-up of radiant chrome-yellow sunflowers in a rustic earthenware vase with visible canvas weave.", True),
    _av("av_art_monet_waterlilies_pond", "art_painting", "莫奈印象派光影睡莲池塘粉紫笔触头像",
        "Dreamy French Impressionist oil painting crop of pink and ivory waterlilies floating on emerald-and-lavender dappled water reflections.", True),
    _av("av_art_klein_blue_abstract", "art_painting", "克莱因蓝石英砂肌理极简抽象画头像",
        "Contemporary minimalist gallery canvas featuring rich matte International Klein Blue mineral pigment plaster ridges splashed with a single stroke of warm gold leaf.", True),
    _av("av_art_morandi_still_life", "art_painting", "莫兰迪灰粉鼠尾草绿静物陶瓶油画头像",
        "Quiet Giorgio Morandi-inspired muted oil still life of matte chalky terracotta, dusty sage, and oatmeal ceramic bottles in soft diffused studio light.", True),
    _av("av_art_ukiyoe_indigo_wave", "art_painting", "浮世绘普鲁士蓝巨浪浪花木版画局部头像",
        "Traditional Edo woodblock print aesthetic close-up of dramatic Prussian-blue ocean wave crests and curling white seafoam against aged warm washi paper.", True),
    _av("av_art_botanical_lemon_watercolor", "art_painting", "清新植物水彩手绘黄柠檬枝叶画头像",
        "Loose translucent botanical watercolor sketch on cold-press cotton paper showing two bright yellow lemons with green leaves and delicate blossom.", True),
    _av("av_art_matisse_coral_cutout", "art_painting", "马蒂斯风珊瑚橙与钴蓝剪纸艺术拼贴头像",
        "Bold mid-century Henri Matisse-style organic paper cut-out collage of cobalt blue botanical leaf shapes and warm coral-pink arches on cream paper.", True),
    _av("av_art_tuscany_olive_oilpaint", "art_painting", "阳光原野丝柏树与麦田刮刀油画头像",
        "Sun-drenched plein-air impasto oil painting of golden wheat fields, cypress trees, and terracotta farmhouse roof under azure summer sky.", True),
    _av("av_art_qinglv_shanshui_mineral", "art_painting", "宋代千里江山青绿矿物设色山水局部头像",
        "Classical Song-dynasty blue-and-green mineral pigment landscape painting detail on aged silk showing malachite emerald peaks and azurite mist.", True),
    _av("av_art_pastel_chalk_cloudscape", "art_painting", "粉彩棒手绘温柔粉橘色晚霞云朵画头像",
        "Soft dry-pastel chalk illustration on textured paper depicting glowing peach, lilac, and butter-yellow evening clouds.", True),
    _av("av_art_bauhaus_geometric_arch", "art_painting", "包豪斯复古几何红黄蓝圆弧构成版画头像",
        "Clean vintage Bauhaus geometric risograph print combining warm terracotta circle, navy arch, and mustard triangle on textured ivory stock.", True),
    _av("av_art_gouache_twilight_cat_window", "art_painting", "不透明水彩手绘黄昏暖灯窗台黑猫插画头像",
        "Warm storybook gouache painting of a cozy glowing amber apartment window framed by ivy at indigo dusk with a tiny cat silhouette on the sill.", True),
    _av("av_art_monet_sunrise_harbor", "art_painting", "印象派晨雾橘红朝阳与小船水波油画头像",
        "Loose impressionist oil-on-canvas painting of a glowing vermilion morning sun reflecting in misty blue-gray harbor ripples.", True),
    _av("av_art_almond_blossom_turquoise", "art_painting", "松石蓝底盛放白杏花枝油画肌理头像",
        "Thick oil-painted blossoming white almond branches against a vibrant turquoise-teal sky canvas inspired by post-impressionist brushwork.", True),
    _av("av_art_oil_pastel_tulip_meadow", "art_painting", "重彩油画棒涂抹春日彩色郁金香花田头像",
        "Richly textured oil-pastel artwork of red, yellow, and lavender tulips blooming under fluffy white clouds.", True),
    _av("av_art_ink_lotus_kingfisher", "art_painting", "工笔水墨设色翠鸟立荷苞雅致画作局部头像",
        "Delicate traditional Chinese brush-and-mineral-color painting detail of a tiny turquoise kingfisher perched on a pink lotus bud.", True),
    _av("av_art_acrylic_terracotta_sun", "art_painting", "侘寂肌理砂岩拱门与暖阳丙烯装饰画头像",
        "Minimalist textured acrylic plaster art showing warm burnt-sienna arches and an ivory sun disc with tactile palette-knife ridges.", True),
    _av("av_art_watercolor_hydrangea_blue", "art_painting", "水彩晕染蓝紫色绣球花团手绘画头像",
        "Soft wet-on-wet botanical watercolor painting of blooming periwinkle-and-lilac hydrangea clusters on textured cotton paper.", True),

    # --- 4. fresh_ins_aesthetic (21 prompts) ---
    _av("av_ins_sunlit_iced_dirty", "fresh_ins_aesthetic", "阳光咖啡馆亚麻桌布冰拿铁分层光影头像",
        "Aesthetic sunlit cafe mobile photo of a short ribbed glass of iced dirty latte with espresso marbling into cold milk, crisp sunlight refraction shadows on beige linen."),
    _av("av_ins_white_tulips_kraft", "fresh_ins_aesthetic", "牛皮纸包裹白郁金香捧花清新街拍头像",
        "Effortless lifestyle mobile shot cropping hands in an oatmeal knit sleeve holding fresh crisp white tulips wrapped in unprinted brown kraft paper."),
    _av("av_ins_orange_sea_sunset", "fresh_ins_aesthetic", "橘子海波光粼粼落日海面胶片感头像",
        "Romantic 35mm film-look mobile photo of sparkling golden-tangerine sunset reflections dancing across gentle ocean swells at dusk."),
    _av("av_ins_mint_bicycle_ivy", "fresh_ins_aesthetic", "35mm胶片风爬山虎砖墙边复古薄荷绿单车头像",
        "Nostalgic Fujifilm-toned street snapshot of a vintage mint-green commuter bicycle with woven rattan basket parked against a sunlit ivy-covered wall."),
    _av("av_ins_meadow_picnic_berries", "fresh_ins_aesthetic", "春日草地红白格野餐布草莓牛角包头像",
        "Overhead natural-light snapshot on a gingham picnic blanket over green grass with a bowl of fresh red strawberries, croissant, and daisies."),
    _av("av_ins_breezy_white_curtain", "fresh_ins_aesthetic", "夏日微风吹起白纱窗帘与绿植光影头像",
        "Serene sunlit room corner snapshot where a sheer white linen curtain billows gently in summer breeze beside a potted monstera leaf."),
    _av("av_ins_ceramic_bunny_tails", "fresh_ins_aesthetic", "侘寂风粗陶小花瓶兔尾草晨光极简头像",
        "Minimalist wabi-sabi interior close-up of fluffy dried cream bunny-tail grass stems in a handmade stoneware vase against warm plaster wall shadow."),
    _av("av_ins_matcha_whisk_foam", "fresh_ins_aesthetic", "手作粗陶碗翠绿抹茶绵密奶泡俯拍头像",
        "Clean natural-light top-down shot of vibrant emerald ceremonial matcha froth in a speckled ceramic chawan bowl beside a bamboo whisk on oak."),
    _av("av_ins_sparkling_lime_sky", "fresh_ins_aesthetic", "举杯对着盛夏晴空气泡柠檬冰饮头像",
        "Refreshing summer POV mobile shot holding up a clear glass of sparkling ice water with green lime slices and mint against a vivid blue sky."),
    _av("av_ins_vinyl_turntable_warm", "fresh_ins_aesthetic", "胡桃木黑胶唱片机暖黄台灯氛围感头像",
        "Cozy evening close-up of a spinning black vinyl record with a blank terracotta center label on a walnut turntable bathed in warm tungsten lamp light."),
    _av("av_ins_white_camellia_rain", "fresh_ins_aesthetic", "雨后带水珠纯白山茶花深绿叶特写头像",
        "Delicate natural-light close-up of a blooming pure-white camellia flower with tiny clear raindrops nestled among dark glossy leaves."),
    _av("av_ins_beeswax_candle_oak", "fresh_ins_aesthetic", "黄昏木桌琥珀香薰蜡烛微光治愈头像",
        "Minimalist cozy desk snapshot of a lit unbranded amber-glass soy candle casting warm golden glow beside dried baby's-breath flowers."),
    _av("av_ins_autumn_latte_maple", "fresh_ins_aesthetic", "拉花热拿铁配金黄银杏叶木盘随手拍头像",
        "Warm autumn cafe mobile photo of a ceramic cup with heart latte art sitting beside two fallen golden ginkgo leaves on an outdoor wooden table."),
    _av("av_ins_chamomile_glass_jar", "fresh_ins_aesthetic", "玻璃瓶插满清新小雏菊窗台晨光头像",
        "Bright airy morning window snapshot of fresh white-and-yellow chamomile daisies arranged loosely in a clear glass jar with dappled leaf shadows."),
    _av("av_ins_iced_americano_lemon", "fresh_ins_aesthetic", "冰美式加鲜黄柠檬片透明玻璃杯光影头像",
        "Crisp minimalist cafe table close-up of an unbranded glass of sparkling iced Americano garnished with a fresh yellow lemon wheel in sunshine."),
    _av("av_ins_pink_peony_vase", "fresh_ins_aesthetic", "奶油白桌面玻璃花瓶盛放粉芍药鲜切花头像",
        "Soft natural-light interior photo of three fluffy blush-pink peonies blooming in a fluted clear vase beside a linen coaster."),
    _av("av_ins_fig_ricotta_toast", "fresh_ins_aesthetic", "无花果奶油奶酪开放式吐司木盘早午餐头像",
        "Appetizing sunlit brunch overhead mobile shot of sliced fresh purple figs and honey drizzled on toasted sourdough over a matte ceramic plate."),
    _av("av_ins_sunflower_blue_sky", "fresh_ins_aesthetic", "仰拍单朵金黄向日葵映衬澄澈晴空头像",
        "Cheerful summer mobile snapshot looking up at a single bright yellow sunflower head against a clean vivid cerulean sky."),
    _av("av_ins_lavender_bouquet_linen", "fresh_ins_aesthetic", "亚麻绳扎紫色薰衣草干花束木椅静物头像",
        "Calm rustic lifestyle close-up of a fragrant bundle of purple lavender tied with plain jute twine resting on a warm bentwood cafe chair."),
    _av("av_ins_pour_over_coffee_steam", "fresh_ins_aesthetic", "手冲咖啡陶瓷滤杯琥珀咖啡液滴落微距头像",
        "Warm cozy morning close-up of hot water pouring from a gooseneck kettle into a ceramic coffee dripper with rising steam in sunlit kitchen."),
    _av("av_ins_cherry_blossom_eaves", "fresh_ins_aesthetic", "春风粉白樱花枝探过浅灰屋檐胶片感头像",
        "Soft Fujifilm-style spring snapshot of delicate pale-pink cherry blossom branches blooming against a soft pastel-blue morning sky."),

    # --- 5. folksy_kitschy_lucky (21 prompts: 招财猫/财神/锦鲤/喜庆烟火气) ---
    _av("av_lucky_caishen_gold_ingot", "folksy_kitschy_lucky", "喜庆红金Q版捧大金元宝笑脸财神摆件头像",
        "Festive auspicious 3D glossy ceramic figurine of a cheerful chubby Chinese God of Wealth dressed in ornate red-and-gold brocade robes holding a gleaming giant gold Yuanbao ingot against a warm crimson bokeh background."),
    _av("av_lucky_waving_maneki_cat", "folksy_kitschy_lucky", "金光闪闪摇手招财猫红丝绒坐垫喜庆头像",
        "Bright lucky close-up photo of a gleaming golden porcelain Maneki-neko beckoning lucky cat figurine with red bell collar sitting on a festive red silk cushion surrounded by gold coins, zero characters."),
    _av("av_lucky_double_golden_koi", "folksy_kitschy_lucky", "锦鲤附体红金双锦鲤碧水莲叶招财头像",
        "Vibrant auspicious overhead photo of two shimmering metallic gold-and-vermilion koi carp swimming in a circle under emerald lotus pads in crystal water."),
    _av("av_lucky_nightmarket_bbq_beer", "folksy_kitschy_lucky", "深夜大排档滋滋冒油烤羊肉串配冰扎啤头像",
        "Mouthwatering lively Chinese night-market smartphone shot of sizzling charcoal-grilled lamb skewers dusted with cumin and chili beside two frosty mugs of golden draft beer."),
    _av("av_lucky_grand_opening_basket", "folksy_kitschy_lucky", "生意兴隆红金太阳花红玫瑰庆典花篮头像",
        "Festive Chinese storefront celebration flower stand overflowing with vibrant red gerbera daisies, red roses, golden foliage, and plain glossy red satin bows in sunshine."),
    _av("av_lucky_brass_hulu_gourd", "folksy_kitschy_lucky", "包浆黄铜招财葫芦挂红绳中国结车挂头像",
        "Warm close-up photo of a polished auspicious brass Wu Lou gourd charm tied with a traditional braided red silk Chinese lucky knot tassel hanging in warm sunlight."),
    _av("av_lucky_red_lanterns_dusk", "folksy_kitschy_lucky", "古镇飞檐成串大红灯笼高挂暖光夜景头像",
        "Festive evening mobile photo of glowing traditional round red silk lanterns hanging beneath curved timber eaves against a deep indigo twilight sky."),
    _av("av_lucky_spicy_crayfish_feast", "folksy_kitschy_lucky", "夏日宵夜红亮油润十三香麻辣小龙虾头像",
        "Appetizing candid Chinese street-food table shot of a heaped enamel basin of glossy bright-red braised crayfish garnished with green scallions under warm stall lights."),
    _av("av_lucky_blooming_peony_king", "folksy_kitschy_lucky", "花开富贵硕大紫红洛阳牡丹盛放头像",
        "Rich saturated garden smartphone close-up of lush multi-layered magenta-and-crimson Chinese tree peony blossoms with golden stamens in morning sun."),
    _av("av_lucky_kumquat_newyear_pot", "folksy_kitschy_lucky", "大吉大利硕果累累年宵金桔树盆栽头像",
        "Bright festive close-up of a potted dwarf kumquat tree loaded with dozens of glossy bright-orange ripe fruits in morning sunshine."),
    _av("av_lucky_gold_persimmon_ornament", "folksy_kitschy_lucky", "事事如意红木底座琉璃金柿子招财摆件头像",
        "Warm indoor close-up of two translucent amber-orange crystal persimmon ornaments with gilt leaves resting on a dark rosewood stand."),
    _av("av_lucky_copper_hotpot_boil", "folksy_kitschy_lucky", "红红火火老北京铜锅涮肉沸腾烟火气头像",
        "Cozy lively winter dinner smartphone photo of a gleaming traditional brass charcoal hotpot bubbling vigorously alongside plates of marbled beef rolls."),
    _av("av_lucky_jadeite_peace_buckle", "folksy_kitschy_lucky", "温润阳绿翡翠平安扣配红金编绳特写头像",
        "Clean natural-light macro photo of a smooth translucent emerald-green jadeite round bi-disc pendant strung on a braided crimson-and-gold cord over natural wood."),
    _av("av_lucky_white_ceramic_maneki", "folksy_kitschy_lucky", "收银台白瓷举爪招财猫配金铃铛摆件头像",
        "Crisp close-up shop-counter photo of a cute glossy white porcelain lucky beckoning cat figurine wearing a golden bell collar on a wooden shelf, zero text."),
    _av("av_lucky_nine_koi_lotus_painting", "folksy_kitschy_lucky", "九鱼呈祥红金锦鲤戏碧荷吉祥国风画头像",
        "Auspicious Chinese decorative painting detail of shimmering red-and-gold koi fish swimming joyfully around blooming pink lotus flowers.", True),
    _av("av_lucky_golden_pixiu_tea_pet", "folksy_kitschy_lucky", "茶桌黄铜鎏金招财貔貅茶宠摆件头像",
        "Warm close-up photo of a chubby auspicious polished brass Pixiu mythical lucky figurine sitting on a dark walnut tea tray."),
    _av("av_lucky_red_pomegranate_branch", "folksy_kitschy_lucky", "笑口常开枝头裂口晶莹红石榴丰收头像",
        "Sunny orchard close-up of a ripe red pomegranate splitting open on the branch to reveal sparkling ruby-red seeds."),
    _av("av_lucky_gold_tree_citrine", "folksy_kitschy_lucky", "黄水晶发财树金丝缠枝招财桌面摆件头像",
        "Bright indoor close-up of a miniature feng-shui money tree crafted with golden wire branches and glowing yellow citrine crystal leaves in a porcelain pot."),
    _av("av_lucky_lion_dance_head_toy", "folksy_kitschy_lucky", "非遗喜庆红金绒球醒狮小摆件头像",
        "Festive close-up photo of a handcrafted miniature Cantonese lion-dance figurine with vibrant red-and-gold pom-poms and expressive big eyes."),
    _av("av_lucky_fortune_apple_crystal", "folksy_kitschy_lucky", "平平安安红琉璃金叶平安果摆件头像",
        "Warm sunlit tabletop photo of a faceted ruby-red crystal apple ornament with a gleaming gold leaf stem on natural oak."),
    _av("av_lucky_fortune_money_bag_ceramic", "folksy_kitschy_lucky", "金玉满堂红金陶瓷福袋元宝桌面摆件头像",
        "Auspicious shop-counter close-up of a glossy red-and-gold ceramic lucky pouch figurine overflowing with tiny gold ingots, zero characters."),

    # --- 6. cute_pets_closeup (21 prompts) ---
    _av("av_pet_fisheye_golden_nose", "cute_pets_closeup", "0.5倍超广角大鼻子金毛怼脸憨笑头像",
        "Hilarious 0.5x ultra-wide-angle smartphone close-up of a golden retriever's big wet black nose right at the lens with happy squinting eyes behind."),
    _av("av_pet_yawning_ginger_cat", "cute_pets_closeup", "张大嘴打哈欠橘猫粉鼻头沙发抓拍头像",
        "Candid home smartphone shot of a plump orange tabby cat mid-giant-yawn on a gray fabric sofa showing curled pink tongue and whiskers."),
    _av("av_pet_sapphire_ragdoll_face", "cute_pets_closeup", "仙女颜值蓝宝石眼布偶猫歪头特写头像",
        "Crisp natural-light close-up portrait of a fluffy bicolor Ragdoll cat with ocean-blue eyes tilting its head curiously by a sunny window."),
    _av("av_pet_peanut_cheek_hamster", "cute_pets_closeup", "鼓腮帮双手抱花生米金丝熊仓鼠特写头像",
        "Adorable macro home photo of a golden-and-white hamster sitting upright clutching a shelled peanut with stuffed round cheeks."),
    _av("av_pet_smiling_cloud_samoyed", "cute_pets_closeup", "棉花糖微笑天使萨摩耶阳光草地歪头头像",
        "Bright outdoor smartphone portrait of a fluffy pure-white Samoyed dog flashing its signature big happy smile on green park grass."),
    _av("av_pet_cardboard_box_kitten", "cute_pets_closeup", "从无字纸箱探出小脑袋银渐层奶猫头像",
        "Heart-melting home snapshot of a round-eyed silver shaded British Shorthair kitten peeking just its chin and paws over a plain brown cardboard box edge."),
    _av("av_pet_sunpatch_calico_nap", "cute_pets_closeup", "木地板阳光方斑里蜷成毛球睡午觉三花猫头像",
        "Cozy afternoon mobile photo of a tricolor calico cat curled into a tight circle fast asleep inside a warm rectangle of sunlight on oak flooring."),
    _av("av_pet_ears_up_corgi_tilt", "cute_pets_closeup", "大耳朵竖立歪头杀黄白柯基犬特写头像",
        "Candid close-up smartphone portrait of a fawn-and-white Welsh Corgi with oversized radar ears cocking its head quizzically."),
    _av("av_pet_chinchilla_apple_chip", "cute_pets_closeup", "圆滚滚灰色龙猫小爪捧苹果干特写头像",
        "Cute indoor close-up of a velvety pearl-gray chinchilla holding a thin dried apple slice with tiny paws."),
    _av("av_pet_finger_perch_budgie", "cute_pets_closeup", "站在手指上歪头歪脑黄绿虎皮鹦鹉头像",
        "Crisp cheerful home photo of a bright yellow-and-green budgerigar parakeet perched tamely on a person's index finger near balcony plants."),
    _av("av_pet_boop_twin_kittens", "cute_pets_closeup", "两只黑白奶牛小猫鼻尖碰鼻尖贴贴头像",
        "Sweet candid home photo of two tiny black-and-white tuxedo kittens touching noses on a soft cream fleece blanket."),
    _av("av_pet_bath_soggy_pom", "cute_pets_closeup", "洗澡湿漉漉变小外星人博美犬委屈萌照头像",
        "Funny adorable bath-time smartphone snapshot of a wet white Pomeranian wrapped in a plain pink towel looking tiny and round-eyed."),
    _av("av_pet_void_blackcat_eyes", "cute_pets_closeup", "煤球黑猫圆溜溜大黄眼睛暗中观察头像",
        "Playful home close-up of a fluffy solid-black Bombay cat peeking over the edge of a beige bed duvet with huge round golden-amber eyes."),
    _av("av_pet_bichon_cotton_ball", "cute_pets_closeup", "刚吹干毛圆成一颗白棉花糖比熊犬头像",
        "Adorable sunny home close-up of a freshly fluffed white Bichon Frise dog with a perfectly round cotton-ball head and dark button eyes."),
    _av("av_pet_british_blue_chubby", "cute_pets_closeup", "发腮圆脸铜色大眼蓝猫趴猫抓板头像",
        "Candid home smartphone close-up of a chubby-cheeked British Shorthair blue-gray cat resting its chin lazily on a corrugated sisal scratcher."),
    _av("av_pet_dachshund_blanket_burrow", "cute_pets_closeup", "从毛毯卷里钻出长鼻子棕色腊肠犬头像",
        "Cozy home snapshot of a smooth chocolate-tan dachshund poking its snout out of a knitted oatmeal throw blanket."),
    _av("av_pet_lop_bunny_clover", "cute_pets_closeup", "垂耳小灰兔嚼三叶草毛茸茸特写头像",
        "Gentle natural-light close-up of a fluffy pearl-gray Holland Lop bunny nibbling a green clover stem."),
    _av("av_pet_cockatiel_blush_crest", "cute_pets_closeup", "自带腮红竖冠羽玄凤鹦鹉呆萌歪头头像",
        "Cheerful indoor close-up of a lutino cockatiel bird with bright orange cheek patches and a tall yellow crest tilting its head."),
    _av("av_pet_border_collie_frisbee", "cute_pets_closeup", "草地叼橙色飞盘黑白边牧犬阳光特写头像",
        "Energetic outdoor park smartphone shot of a black-and-white Border Collie happily holding a plain orange frisbee on green lawn."),
    _av("av_pet_kitten_pink_beans", "cute_pets_closeup", "仰睡露粉嫩肉垫猫爪小奶猫治愈头像",
        "Heartwarming close-up home photo of a sleeping cream tabby kitten stretching both front paws up to show tiny pink toe beans."),
    _av("av_pet_pug_head_tilt_sofa", "cute_pets_closeup", "满脸褶子委屈巴巴巴哥犬趴沙发头像",
        "Funny candid indoor smartphone portrait of a fawn Pug resting its wrinkled chin on a sofa armrest with big soulful eyes."),

    # --- 7. wechat_default_gray (20 prompts -> 13.25% of WeChat pool, strictly in 12%-15%!) ---
    _av_wx_gray("av_wx_default_gray_01", "门店前台收银机微信号"),
    _av_wx_gray("av_wx_default_gray_02", "忙得没空换头像的送水老李"),
    _av_wx_gray("av_wx_default_gray_03", "冻品冷链厢货送货张师傅"),
    _av_wx_gray("av_wx_default_gray_04", "店里备用值班工作手机"),
    _av_wx_gray("av_wx_default_gray_05", "纸品塑料袋批发行老板"),
    _av_wx_gray("av_wx_default_gray_06", "社区水电急修刘师傅"),
    _av_wx_gray("av_wx_default_gray_07", "新注册门店团购核销号"),
    _av_wx_gray("av_wx_default_gray_08", "农贸市场凌晨送菜陈叔"),
    _av_wx_gray("av_wx_default_gray_09", "仓库盘点扫码专用号"),
    _av_wx_gray("av_wx_default_gray_10", "商铺房东收租微信号"),
    _av_wx_gray("av_wx_default_gray_11", "桶装水配送站值班号"),
    _av_wx_gray("av_wx_default_gray_12", "五金机电档口赵叔"),
    _av_wx_gray("av_wx_default_gray_13", "同城跑腿急送骑手小哥"),
    _av_wx_gray("av_wx_default_gray_14", "夜班收银交接平板号"),
    _av_wx_gray("av_wx_default_gray_15", "果品冷库过磅员老周"),
    _av_wx_gray("av_wx_default_gray_16", "干洗店取送件司机师傅"),
    _av_wx_gray("av_wx_default_gray_17", "粮油副食月结供货号"),
    _av_wx_gray("av_wx_default_gray_18", "物业工程部报修对接号"),
    _av_wx_gray("av_wx_default_gray_19", "刚加微信的街坊临时号"),
    _av_wx_gray("av_wx_default_gray_20", "烘焙原料冷链业务员"),

    # --- 8. young_trendy_life (4 prompts: ONLY unidentifiable back-view travel/seaside silhouettes & faceless!) ---
    _av("av_backview_seaside_sunset", "young_trendy_life", "海边橘色日落远景完全看不清脸的背影剪影头像",
        "Candid smartphone travel photo taken strictly from behind of a distant unidentifiable person silhouette in a loose white shirt standing on a quiet beach facing sparkling golden-orange sunset ocean waves, zero face visible."),
    _av("av_backview_mountain_clouds", "young_trendy_life", "高山云海垭口冲锋衣远景背影剪影头像",
        "Wide outdoor travel smartphone shot strictly from behind showing an unidentifiable hiker silhouette in a dark windbreaker facing a vast sea of white mountain clouds at dawn, zero face visible."),
    _av("av_backview_erhai_boardwalk", "young_trendy_life", "湖畔栈道戴草帽看水鸟远景背影头像",
        "Breezy travel mobile snapshot strictly from behind of a person wearing a woven straw hat leaning on a lakeside wooden railing looking toward distant blue hills, completely unidentifiable back view."),
    _av("av_trend_mirror_silver_phonecase", "young_trendy_life", "潮酷银色波浪手机壳不露脸卫衣局部头像",
        "Trendy Gen-Z faceless crop showing only a charcoal hoodie sleeve holding a smartphone in a sculpted chrome ripple case under warm light, zero face."),

    # --- 9. middle_age_outdoor (3 prompts: natural scenery/bonsai/fishing, ZERO human faces, <= 15%!) ---
    _av("av_mid_reservoir_fishing_float", "middle_age_outdoor", "水库傍晚垂钓夜光浮漂静水涟漪头像",
        "Candid mobile photo POV from a quiet Chinese reservoir bank at dusk, slim glowing fishing float upright in calm dark-green water with blurred fishing rod tip."),
    _av("av_mid_balcony_succulent_pots", "middle_age_outdoor", "自家阳光阳台多肉植物红陶盆头像",
        "Everyday smartphone close-up of plump colorful rosette succulents in small terracotta pots along a sunlit residential apartment balcony sill."),
    _av("av_mid_highway_snow_mountain", "middle_age_outdoor", "川西自驾公路远眺雪山云海蓝天头像",
        "Crisp outdoor smartphone landscape of distant snow-capped mountain peaks rising above green pine valleys and white clouds under deep blue sky."),
)

COMMERCIAL_PHOTO_BANK: tuple[dict[str, str], ...] = (
    # --- 4 Stylist / Consultant Service Badge Portraits ONLY (<= 4% of avatar pool; NEVER for ordinary WeChat chats!) ---
    {
        "id": "staff_stylist_su", "kind": "staff_avatar", "dimensions": "400x400",
        "label_zh": "美业设计师苏老师（仅限小程序店内预约服务工牌卡）",
        "prompt": f"Candid portrait of a stylish 28-year-old Chinese female hair stylist in minimal matte black salon workwear inside a sunlit wood-and-mirror boutique salon. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "staff_consultant_wen", "kind": "staff_avatar", "dimensions": "400x400",
        "label_zh": "门店服务顾问温姐（仅限小程序顾问服务工牌卡）",
        "prompt": f"Natural indoor portrait of a poised 32-year-old Chinese female store service consultant wearing a neat cream knit work cardigan in a modern reception corner. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "staff_pet_groomer_zhou", "kind": "staff_avatar", "dimensions": "400x400",
        "label_zh": "宠物美容师小周（仅限小程序洗护预约工牌卡）",
        "prompt": f"Candid waist-up portrait of a friendly 27-year-old Chinese female pet groomer with ponytail wearing a clean olive waterproof grooming smock inside a warm-wood pet spa room. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "staff_coach_liu", "kind": "staff_avatar", "dimensions": "400x400",
        "label_zh": "运动私教刘教练（仅限小程序私教约课工牌卡）",
        "prompt": f"Candid natural-light portrait of an athletic 29-year-old Chinese male fitness coach in a plain slate-gray athletic work tee inside a sunlit training studio. {PHOTO_GUARDRAIL}",
    },

    # --- 10 Lived-In Chinese Storefront / Interior Banners (1080x540) ---
    {
        "id": "banner_pet_grooming_studio", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "阳光原木宠物洗护美容门店实景",
        "prompt": f"Wide 2:1 interior photo of a clean cozy Chinese neighborhood pet grooming salon with warm oak cabinetry, glass viewing partition, stainless bath tub, and warm track lights. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_flower_boutique_interior", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "街角自然光鲜花店花桶花艺台实景",
        "prompt": f"Wide 2:1 interior photo of a charming Chinese flower shop filled with buckets of fresh roses, tulips, hydrangeas, and eucalyptus around a wooden wrapping table. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_auto_detailing_bay", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "现代化汽车精洗贴膜工位实景",
        "prompt": f"Wide 2:1 photo of a clean modern Chinese auto detailing bay with hexagonal LED ceiling lights, wet gray epoxy floor, pressure hose reel, and snow-foam on car fender (no license plate). {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_artisan_bakery_counter", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "社区手作烘焙坊原木面包玻璃柜实景",
        "prompt": f"Wide 2:1 warm interior photo of a cozy Chinese bakery display case filled with golden croissants, country loaves, and brioche buns under warm 3000K spotlights. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_tea_coffee_bar", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "精品茶饮咖啡门店极简吧台实景",
        "prompt": f"Wide 2:1 interior photo of a contemporary Chinese tea and coffee counter with matte silver espresso machine, fresh lemons in glass bowl, and walnut counter. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_boutique_beauty_studio", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "暖调原木美业造型美甲沙龙实景",
        "prompt": f"Wide 2:1 lived-in interior photo of a tasteful Chinese hair and nail salon with arched backlit mirrors, camel leather chairs, and terrazzo floor. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_community_hardware_mart", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "整洁社区五金水电生活超市货架实景",
        "prompt": f"Wide 2:1 interior photo of a well-organized Chinese neighborhood hardware and daily goods store aisle stocked with sorted brass fittings, wire coils, and clear bins. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_garment_laundry_workshop", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "社区专业洗护改衣工坊挂衣区实景",
        "prompt": f"Wide 2:1 interior photo of a clean Chinese dry-cleaning and garment tailoring shop with chrome racks of pressed wool coats in sheer covers and steam iron station. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_badminton_fitness_hall", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "阳光室内羽毛球与运动训练馆实景",
        "prompt": f"Wide 2:1 interior photo of a bright indoor badminton and fitness hall with clean maple and matte emerald court flooring, taut net, and daylight clerestory windows. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "banner_night_craft_billiards_lounge", "kind": "store_banner", "dimensions": "1080x540",
        "label_zh": "夜间精酿酒馆与自助台球潮玩空间实景",
        "prompt": f"Wide 2:1 atmospheric interior photo of a sleek modern Chinese craft-beer taproom and billiards lounge with emerald pool table felt, brass draft taps, and warm amber pendant lights. {PHOTO_GUARDRAIL}",
    },

    # --- 16 Unbranded Clean Product / Service Studio & Counter Shots (600x600) ---
    {
        "id": "item_pet_bubble_bath", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "小型犬温和香波泡泡浴护理实拍",
        "prompt": f"Clean 1:1 close-up photo of an adorable white Bichon puppy enjoying a warm spa bubble bath with fluffy white shampoo foam on its head inside a white tub. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_pet_teddy_grooming", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "贵宾比熊泰迪装圆润全身精修实拍",
        "prompt": f"Clean 1:1 photo of a freshly groomed apricot Toy Poodle with a round fluffy teddy-cut face sitting neatly on an oak grooming table. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_cat_deshedding_spa", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "猫咪无应激柔顺梳毛洗护实拍",
        "prompt": f"Clean 1:1 photo of a calm fluffy cream British Longhair cat wrapped snugly in a beige waffle bath towel on a warm wooden counter after grooming. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_pink_rose_bouquet", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "粉荔枝玫瑰尤加利叶手捧花束实拍",
        "prompt": f"Clean 1:1 product photo of a lush bouquet of soft pink garden roses and eucalyptus wrapped in plain matte kraft paper with unprinted cream ribbon. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_tulip_spring_basket", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "郁金香洋牡丹藤编手提花篮实拍",
        "prompt": f"Clean 1:1 product photo of a woven rattan basket overflowing with fresh yellow and coral tulips and white chamomile on light stone. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_car_snow_foam_wash", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "汽车漆面绵密雪花泡沫精洗特写",
        "prompt": f"Clean 1:1 close-up photo of thick white snow-foam clinging to a glossy dark-gray car hood beside a plush blue microfiber wash mitt. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_car_interior_detail", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "汽车真皮内饰桑拿养护清洁特写",
        "prompt": f"Clean 1:1 close-up photo of spotless cognac-tan perforated leather car seat stitching freshly detailed in soft garage light, zero brand emblem. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_butter_croissant_plate", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "现烤法式黄油可颂酥皮牛角包实拍",
        "prompt": f"Clean 1:1 overhead photo of two flaky golden-brown artisan butter croissants on a matte ivory ceramic plate over warm oak wood. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_berry_cream_cake", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "动物奶油鲜草莓戚风切块蛋糕实拍",
        "prompt": f"Clean 1:1 product photo of a slice of light sponge shortcake layered with whipped cream and fresh red strawberries on a stoneware plate. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_iced_fruit_jasmine_tea", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "手打鲜柠茉莉冰茶透明无标杯实拍",
        "prompt": f"Clean 1:1 beverage photo of an unbranded crystal-clear cup filled with iced jasmine green tea, fresh lime slices, and ice condensation droplets. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_coconut_dirty_coffee", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "生椰拿铁分层冰咖啡无标杯实拍",
        "prompt": f"Clean 1:1 beverage photo of a clear glass cup showing rich dark espresso marbling into chilled white coconut milk over ice on travertine stone. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_cashmere_coat_care", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "精洗熨烫双面羊绒大衣质感实拍",
        "prompt": f"Clean 1:1 product photo of a freshly dry-cleaned camel double-faced wool coat neatly folded beside a wooden hanger on linen. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_sneaker_deep_clean", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "白运动鞋深度焕白洗护实拍",
        "prompt": f"Clean 1:1 product photo of spotless freshly cleaned minimalist white leather-and-suede sneakers with wooden shoe trees on light gray surface. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_brass_angle_valve_kit", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "全铜加厚三角阀与不锈钢波纹管实拍",
        "prompt": f"Clean 1:1 hardware product photo of a heavy brushed-brass plumbing angle valve and braided stainless hose on matte-white tabletop. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_fresh_orchard_apples", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "高山糖心红富士鲜果竹篮实拍",
        "prompt": f"Clean 1:1 product photo of five crisp dew-kissed red Fuji apples with green leaves in a shallow woven bamboo tray on wood. {PHOTO_GUARDRAIL}",
    },
    {
        "id": "item_craft_beer_flight", "kind": "product_item", "dimensions": "600x600",
        "label_zh": "精酿鲜啤琥珀IPA品鉴杯泡沫实拍",
        "prompt": f"Clean 1:1 atmospheric bar photo of an unbranded tulip craft-beer glass filled with glowing amber IPA and dense creamy foam head on dark walnut coaster. {PHOTO_GUARDRAIL}",
    },
)

PERSONA_PHOTO_BANK: tuple[dict[str, str], ...] = WECHAT_AVATAR_BANK + COMMERCIAL_PHOTO_BANK


# ============================================================================
# 5. Host Mode Router & Industry Affinity Profiles (Including All 6 Genres)
# ============================================================================

INDUSTRY_PROFILES: tuple[dict, ...] = (
    {
        "id": "pet_grooming_care",
        "keywords": ("宠物", "洗澡", "萌宠", "修毛", "寄养", "驱虫", "狗", "猫房", "猫咪洗护"),
        "store_slug": "pet-care",
        "mosaic_prefix": "橘子",
        "store_suffix": "萌宠洗护研习社",
        "nav_title": "萌宠洗护预约",
        "preferred_genres": ("pastel-cream", "commercial", "brutalist-pop", "editorial-minimal"),
        "preferred_headers": ("hero-banner-float", "community-service-card", "compact-fulfillment-switch"),
        "preferred_navs": ("kingkong-5grid", "capsule-scroll-pills", "segmented-control", "indicator-bold-tabs"),
        "preferred_bodies": ("booking-slot-matrix", "package-tier-cards", "sku-2col-grid", "sku-list-stepper"),
        "preferred_docks": ("vant-submit-bar", "action-dual-buttons", "tabbar-4items"),
        "banner_pool": ("banner_pet_grooming_studio", "banner_boutique_beauty_studio"),
        "staff_pool": ("staff_pet_groomer_zhou", "staff_consultant_wen"),
        "item_pool": ("item_pet_bubble_bath", "item_pet_teddy_grooming", "item_cat_deshedding_spa"),
        "sample_categories": ["狗狗精洗", "猫咪无应激", "手剪造型", "碳酸SPA", "次卡套餐"],
        "sample_items": [
            {"title": "小型犬温和泡泡浴十项洗护", "spec": "适用16斤内 · 约75分钟 · 含清耳剪甲", "sales": "已售 286", "price": 68, "origPrice": 88, "tag": "到店免等"},
            {"title": "比熊/贵宾泰迪装圆润全身手剪", "spec": "适用20斤内 · 约120分钟 · 店长主理", "sales": "已售 194", "price": 138, "origPrice": 168, "tag": "闲时立减"},
            {"title": "猫咪低噪独立猫房恒温柔顺洗护", "spec": "全程一对一 · 零混洗防应激", "sales": "已售 143", "price": 118, "origPrice": 148, "tag": "独立猫房"},
        ],
    },
    {
        "id": "flower_gift_boutique",
        "keywords": ("花店", "鲜花", "花束", "玫瑰", "花艺", "绿植", "郁金香"),
        "store_slug": "flower-shop",
        "mosaic_prefix": "春野",
        "store_suffix": "花艺生活馆",
        "nav_title": "鲜花同城定制",
        "preferred_genres": ("pastel-cream", "editorial-minimal", "commercial", "brutalist-pop"),
        "preferred_headers": ("hero-banner-float", "immersive-search-header", "compact-fulfillment-switch"),
        "preferred_navs": ("capsule-scroll-pills", "indicator-bold-tabs", "kingkong-5grid", "left-sidebar-rail"),
        "preferred_bodies": ("sku-2col-grid", "sku-list-stepper", "package-tier-cards"),
        "preferred_docks": ("floating-dark-pill-cart", "vant-submit-bar", "tabbar-4items"),
        "banner_pool": ("banner_flower_boutique_interior", "banner_tea_coffee_bar"),
        "staff_pool": ("staff_consultant_wen", "staff_stylist_su"),
        "item_pool": ("item_pink_rose_bouquet", "item_tulip_spring_basket"),
        "sample_categories": ["当日鲜束", "生日手提篮", "开业花礼", "侘寂桌花", "绿植盆栽"],
        "sample_items": [
            {"title": "洛神粉玫瑰19枝混搭尤加利手捧", "spec": "高原A级鲜切花 · 附手写贺卡保鲜剂", "sales": "月售 342", "price": 128, "origPrice": 158, "tag": "1小时闪送"},
            {"title": "郁金香洋牡丹藤编元气手提花篮", "spec": "含保鲜花泥底座 · 送礼拎走即得", "sales": "月售 165", "price": 168, "origPrice": 198, "tag": "主理手作"},
            {"title": "晨露重瓣白郁金香10枝牛皮纸鲜切", "spec": "每日清晨限量 · 出花前拍实图确认", "sales": "月售 219", "price": 59.9, "origPrice": 79, "tag": "每日鲜配"},
        ],
    },
    {
        "id": "youth_coffee_burger_tea",
        "keywords": ("咖啡", "奶茶", "柠檬茶", "汉堡", "贝果", "烘焙", "面包", "蛋糕", "甜品", "点单", "取餐"),
        "store_slug": "cafe-pop",
        "mosaic_prefix": "麦禾",
        "store_suffix": "手作烘焙·冰咖",
        "nav_title": "免排队快取点单",
        "preferred_genres": ("brutalist-pop", "pastel-cream", "commercial", "editorial-minimal"),
        "preferred_headers": ("compact-fulfillment-switch", "hero-banner-float", "immersive-search-header"),
        "preferred_navs": ("left-sidebar-rail", "capsule-scroll-pills", "indicator-bold-tabs", "kingkong-5grid"),
        "preferred_bodies": ("sku-list-stepper", "sku-2col-grid", "package-tier-cards"),
        "preferred_docks": ("floating-dark-pill-cart", "vant-submit-bar", "tabbar-4items"),
        "banner_pool": ("banner_artisan_bakery_counter", "banner_tea_coffee_bar"),
        "staff_pool": ("staff_consultant_wen", "staff_stylist_su"),
        "item_pool": ("item_butter_croissant_plate", "item_coconut_dirty_coffee", "item_iced_fruit_jasmine_tea", "item_berry_cream_cake"),
        "sample_categories": ["刚出炉热卖", "招牌冰Dirty", "暴打鲜果茶", "双人下午茶", "手作整条吐司"],
        "sample_items": [
            {"title": "法国发酵黄油现烤蜂窝酥皮可颂", "spec": "每日两炉现烤 · 外酥内软奶香浓郁", "sales": "月售 620", "price": 13.5, "origPrice": 16, "tag": "刚出炉"},
            {"title": "冷萃厚乳生椰拿铁（大杯少冰）", "spec": "深烘拼配意式浓缩 · 鲜榨冷链生椰乳", "sales": "月售 845", "price": 14.9, "origPrice": 19, "tag": "门店TOP1"},
            {"title": "整颗香水柠檬手打茉莉冰茶", "spec": "现捶暴打香气足 · 清爽0奶精", "sales": "月售 512", "price": 12.9, "origPrice": 15, "tag": "人气必点"},
        ],
    },
    {
        "id": "night_lounge_billiards_bar",
        "keywords": ("台球", "精酿", "酒馆", "酒吧", "烧烤", "夜宵", "电竞", "网咖", "KTV", "足道", "晚间", "24h", "自助球房"),
        "store_slug": "night-lounge",
        "mosaic_prefix": "星聚",
        "store_suffix": "24h自助台球·精酿",
        "nav_title": "球台锁位与开台",
        "preferred_genres": ("dark-lounge", "brutalist-pop", "commercial"),
        "preferred_headers": ("compact-fulfillment-switch", "hero-banner-float", "community-service-card"),
        "preferred_navs": ("segmented-control", "capsule-scroll-pills", "indicator-bold-tabs", "kingkong-5grid"),
        "preferred_bodies": ("booking-slot-matrix", "package-tier-cards", "sku-2col-grid"),
        "preferred_docks": ("action-dual-buttons", "vant-submit-bar", "tabbar-4items"),
        "banner_pool": ("banner_night_craft_billiards_lounge", "banner_badminton_fitness_hall"),
        "staff_pool": ("staff_coach_liu", "staff_consultant_wen"),
        "item_pool": ("item_craft_beer_flight", "item_iced_fruit_jasmine_tea"),
        "sample_categories": ["中式黑八球台", "VIP独立包厢", "深夜畅打卡", "鲜打精酿IPA", "助教陪练"],
        "sample_items": [
            {"title": "赛级金腿恒温球台2小时畅打券", "spec": "扫码自动开灯落球 · 赠矿泉水2瓶", "sales": "月售 530", "price": 59.9, "origPrice": 88, "tag": "扫码即开"},
            {"title": "晚间黄金档精酿双杯+3小时欢聚包", "spec": "含鲜打琥珀IPA两杯 · 免包间服务费", "sales": "月售 216", "price": 118, "origPrice": 168, "tag": "夜猫特惠"},
            {"title": "午间闲时单人练球3小时锁台卡", "spec": "12:00-17:00可用 · 独立新风无烟区", "sales": "月售 308", "price": 39.9, "origPrice": 68, "tag": "闲时半价"},
        ],
    },
    {
        "id": "auto_wash_detailing",
        "keywords": ("洗车", "精洗", "贴膜", "保养", "汽修", "汽美", "镀晶", "打蜡"),
        "store_slug": "auto-detailing",
        "mosaic_prefix": "途匠",
        "store_suffix": "汽车精洗养护",
        "nav_title": "工位分时预约",
        "preferred_genres": ("industrial-dense", "commercial", "dark-lounge", "editorial-minimal"),
        "preferred_headers": ("compact-fulfillment-switch", "community-service-card", "hero-banner-float"),
        "preferred_navs": ("segmented-control", "indicator-bold-tabs", "capsule-scroll-pills", "kingkong-5grid"),
        "preferred_bodies": ("booking-slot-matrix", "package-tier-cards", "workorder-capacity-feed", "sku-list-stepper"),
        "preferred_docks": ("action-dual-buttons", "vant-submit-bar", "tabbar-4items"),
        "banner_pool": ("banner_auto_detailing_bay", "banner_community_hardware_mart"),
        "staff_pool": ("staff_consultant_wen", "staff_coach_liu"),
        "item_pool": ("item_car_snow_foam_wash", "item_car_interior_detail"),
        "sample_categories": ["两桶水精洗", "内饰蒸汽除菌", "手工棕榈打蜡", "无尘贴膜", "洗车次卡"],
        "sample_items": [
            {"title": "五座轿车PA流挂雪花泡沫无痕精洗", "spec": "约45分钟 · 含轮毂铁粉清洁+轮胎上光", "sales": "月售 418", "price": 58, "origPrice": 78, "tag": "免排队锁位"},
            {"title": "SUV全车精洗+真皮内饰高温桑拿养护", "spec": "约75分钟 · 双技师同步标准施工", "sales": "月售 163", "price": 128, "origPrice": 168, "tag": "闲时-¥15"},
            {"title": "进口棕榈手工固蜡全车镜面封体套餐", "spec": "含全车去柏油虫胶 · 泼水护漆30天", "sales": "月售 87", "price": 188, "origPrice": 238, "tag": "店长监工"},
        ],
    },
    {
        "id": "beauty_studio_editorial",
        "keywords": ("理发", "剪头", "剪发", "美发", "美甲", "美睫", "美容", "健身", "私教", "普拉提", "羽毛球", "球场", "摄影", "约拍", "教琴"),
        "store_slug": "studio-booking",
        "mosaic_prefix": "木白",
        "store_suffix": "主理人美学空间",
        "nav_title": "主理人档期预约",
        "preferred_genres": ("editorial-minimal", "pastel-cream", "commercial", "brutalist-pop"),
        "preferred_headers": ("hero-banner-float", "community-service-card", "compact-fulfillment-switch"),
        "preferred_navs": ("segmented-control", "indicator-bold-tabs", "capsule-scroll-pills", "kingkong-5grid"),
        "preferred_bodies": ("booking-slot-matrix", "package-tier-cards", "sku-list-stepper"),
        "preferred_docks": ("action-dual-buttons", "vant-submit-bar", "tabbar-4items"),
        "banner_pool": ("banner_boutique_beauty_studio", "banner_badminton_fitness_hall"),
        "staff_pool": ("staff_stylist_su", "staff_coach_liu"),
        "item_pool": ("item_pink_rose_bouquet", "item_berry_cream_cake"),
        "sample_categories": ["错峰特惠", "主理人定制", "深层养护", "双人同行", "储值次卡"],
        "sample_items": [
            {"title": "主理人裁剪设计+头皮碳酸舒缓洗护", "spec": "约50分钟 · 一客一消毒 · 全程零推销", "sales": "已售 312", "price": 68, "origPrice": 88, "tag": "闲时-¥10"},
            {"title": "建构日式纯欲猫眼美甲+手部去角质", "spec": "约75分钟 · 环保甲油胶持久30天", "sales": "已售 226", "price": 138, "origPrice": 178, "tag": "人气必约"},
            {"title": "工作日午间1对1专项体态私教课", "spec": "60分钟独立训练舱 · 含体测评估", "sales": "已售 95", "price": 99, "origPrice": 159, "tag": "新客专享"},
        ],
    },
    {
        "id": "repair_laundry_workorder",
        "keywords": ("改衣", "干洗", "洗护", "洗鞋", "裤脚", "排期", "加急", "工单", "取件", "维修", "配钥匙", "家政"),
        "store_slug": "care-workorder",
        "mosaic_prefix": "锦衣",
        "store_suffix": "精洗改衣工坊",
        "nav_title": "工单排期与取件",
        "preferred_genres": ("commercial", "industrial-dense", "pastel-cream", "editorial-minimal"),
        "preferred_headers": ("manager-kpi-strip", "community-service-card", "compact-fulfillment-switch"),
        "preferred_navs": ("segmented-control", "capsule-scroll-pills", "indicator-bold-tabs"),
        "preferred_bodies": ("workorder-capacity-feed", "package-tier-cards", "booking-slot-matrix", "sku-list-stepper"),
        "preferred_docks": ("action-dual-buttons", "tabbar-4items", "vant-submit-bar"),
        "banner_pool": ("banner_garment_laundry_workshop", "banner_community_hardware_mart"),
        "staff_pool": ("staff_consultant_wen", "staff_pet_groomer_zhou"),
        "item_pool": ("item_cashmere_coat_care", "item_sneaker_deep_clean"),
        "sample_categories": ["待完工排单", "待顾客取件", "羊绒大衣洗", "无痕改裤脚", "运动鞋焕白"],
        "sample_items": [
            {"title": "双面羊绒大衣进口柔顺精洗+立体整烫", "spec": "单件单洗 · 附防尘罩木衣架 · 48h可取", "sales": "已护 276", "price": 59, "origPrice": 79, "tag": "单件精洗"},
            {"title": "牛仔裤/西裤保留原边无痕裁短改裤脚", "spec": "老师傅手工锁边 · 当日18:00前可取", "sales": "已改 340", "price": 25, "origPrice": 35, "tag": "手工原边"},
            {"title": "麂皮网面运动鞋手工去黄除菌深度洗护", "spec": "含木鞋撑定型烘干 · 两双起免取送费", "sales": "已洗 198", "price": 32, "origPrice": 45, "tag": "手工刷洗"},
        ],
    },
    {
        "id": "hardware_agri_industrial",
        "keywords": ("五金", "灯泡", "三角阀", "便利店", "超市", "百货", "建材", "水电", "山货", "果园", "水果", "红富士", "收购", "批发", "档口", "记账", "自提", "闪购"),
        "store_slug": "supply-mart",
        "mosaic_prefix": "兴旺",
        "store_suffix": "水电五金便民店",
        "nav_title": "现货速查·到店秒提",
        "preferred_genres": ("industrial-dense", "commercial", "brutalist-pop"),
        "preferred_headers": ("immersive-search-header", "manager-kpi-strip", "compact-fulfillment-switch"),
        "preferred_navs": ("left-sidebar-rail", "capsule-scroll-pills", "indicator-bold-tabs", "kingkong-5grid"),
        "preferred_bodies": ("sku-list-stepper", "ledger-timeline-rows", "workorder-capacity-feed", "package-tier-cards"),
        "preferred_docks": ("vant-submit-bar", "floating-dark-pill-cart", "action-dual-buttons", "tabbar-4items"),
        "banner_pool": ("banner_community_hardware_mart", "banner_badminton_fitness_hall"),
        "staff_pool": ("staff_consultant_wen", "staff_coach_liu"),
        "item_pool": ("item_brass_angle_valve_kit", "item_fresh_orchard_apples"),
        "sample_categories": ["急用常备", "照明电工", "水暖管件", "整箱直发", "今日流水"],
        "sample_items": [
            {"title": "加厚全铜冷热三角止水阀（赠生料带）", "spec": "4分国标通用螺口 · 防爆陶瓷阀芯", "sales": "现货 86件", "price": 18.5, "origPrice": 24, "tag": "到店秒提"},
            {"title": "高显色护眼LED大螺口球泡灯 18W白光", "spec": "E27通用灯座 · 店铺库房高亮节能", "sales": "现货 142件", "price": 12.9, "origPrice": 16.5, "tag": "质保两年"},
            {"title": "阿克苏冰糖心红富士 85# 一级果整箱", "spec": "净重18斤原箱 · 当日冷链直发", "sales": "今日 42箱", "price": 76.5, "origPrice": 89, "tag": "产地直供"},
        ],
    },
)


def _stable_int(seed_text: str) -> int:
    return int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16], 16)


def detect_host_mode_and_archetype(query: str) -> tuple[str, dict]:
    cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    archetypes_by_id = {a["id"]: a for a in cat["archetypes"]}
    q = query.lower().strip()

    if any(k in q for k in ("个人转账", "个人微信转账", "转给老李", "待确认收款", "请收款", "已被接收", "私聊转账")):
        return "wechat-pay-locked", archetypes_by_id["wechat_personal_transfer"]
    if any(k in q for k in ("小程序支付", "商户支付", "半屏收银台", "确认支付", "支付成功", "返回商家")):
        return "wechat-pay-locked", archetypes_by_id["wechat_miniprogram_pay"]

    if any(k in q for k in ("店务群", "早上7点", "早报", "群机器人", "工作群", "群通知", "每日汇报")):
        return "wechat-chat-locked", archetypes_by_id["wechat_group_morning_report"]
    if any(k in q for k in ("服务通知", "订阅消息", "日结完成通知", "模板消息", "到账通知")):
        return "wechat-chat-locked", archetypes_by_id["wechat_service_notification"]
    if any(k in q for k in ("微信聊", "私聊", "没人回", "秒回", "语音条", "聊天框", "问价")):
        return "wechat-chat-locked", archetypes_by_id["wechat_chat_service"]

    if any(k in q for k in ("notion", "数据库", "补货表", "可售天数")):
        return "desktop-crop-clone", archetypes_by_id["notion_database_table"]
    if any(k in q for k in ("飞书", "多维表", "bitable", "公式列", "一张表", "自动算")):
        return "desktop-crop-clone", archetypes_by_id["feishu_airtable_sheet"]
    if any(k in q for k in ("企业微信", "企微", "scrm", "侧边栏", "话术", "销冠", "顾问工作台")):
        return "desktop-crop-clone", archetypes_by_id["qiwei_crm_sidebar"]
    if any(k in q for k in ("老系统", "erp", "电脑上", "水电表", "物业台账")):
        return "desktop-crop-clone", archetypes_by_id["warehouse_erp_desktop"]

    best_arch = archetypes_by_id["beauty_booking_slots"]
    best_score = -1
    for a in cat["archetypes"]:
        if a["host_shell"] not in ("wechat_mp", "tablet_pos"):
            continue
        sc = sum(6 for kw in a["keywords"] if kw.lower() in q)
        if sc > best_score:
            best_score = sc
            best_arch = a
    return "miniprogram-lego-combo", best_arch


def match_industry_profile(query: str) -> dict:
    q = query.lower()
    best_prof = INDUSTRY_PROFILES[0]
    best_hits = 0
    for prof in INDUSTRY_PROFILES:
        hits = sum(1 for kw in prof["keywords"] if kw in q)
        if hits > best_hits:
            best_hits = hits
            best_prof = prof
    if best_hits > 0:
        return best_prof
    return INDUSTRY_PROFILES[_stable_int(f"prof:{query}") % len(INDUSTRY_PROFILES)]


def select_reference_visuals(
    host_mode: str,
    archetype: dict,
    nav: str,
    body: str,
    dock: str,
) -> dict:
    if host_mode != "miniprogram-lego-combo":
        return {
            "preview_png": archetype["preview_png"],
            "preview_pngs": archetype.get("preview_pngs", [archetype["preview_png"]]),
            "official_ref_png": archetype["official_ref_png"],
            "official_ref_pngs": archetype.get("official_ref_pngs", [archetype["official_ref_png"]]),
            "locked_master_template": archetype["master_template"],
            "multimodal_gate_instruction": (
                "动笔前必须调用 view_image 同时精看 preview_png（1080x1920 标准答案图）与 official_ref_png；"
                "国民级软件外壳 1:1 锁死（375pt×2.88 真iPhone字号每行13-14字、输入框零黑框、普通个人微信群严禁画假机器人或@机器人标签、"
                "严禁对口播昵称如王姐/小刘打码），所有人物多元头像与实拍图必须按 fresh_photo_generation_tasks 当期全新生成！"
            ),
        }

    body_to_preview = {
        "booking-slot-matrix": "tutorial/skills/client-scene-recreation/assets/template-previews/10_mp_salon_booking.png",
        "package-tier-cards": "tutorial/skills/client-scene-recreation/assets/template-previews/10_mp_salon_booking.png",
        "sku-list-stepper": "tutorial/skills/client-scene-recreation/assets/template-previews/11_mp_retail_shelf.png",
        "sku-2col-grid": "tutorial/skills/client-scene-recreation/assets/template-previews/12_mp_cafe_order.png",
        "workorder-capacity-feed": "tutorial/skills/client-scene-recreation/assets/template-previews/16_mp_repair_workorder.png",
        "ledger-timeline-rows": "tutorial/skills/client-scene-recreation/assets/template-previews/14_mp_agri_voice_ledger.png",
    }
    preview_png = body_to_preview.get(body, archetype["preview_png"])

    official_candidates: list[str] = []
    if body == "booking-slot-matrix":
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/16_tdesign_calendar_booking_sheet.png")
    elif nav == "left-sidebar-rail":
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/11_vant_tree_select_sidebar.png")
    elif dock == "vant-submit-bar":
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/09_vant_submit_bar_checkout.png")
    elif dock == "action-dual-buttons":
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/10_vant_goods_action_bar.png")
    elif body in ("sku-list-stepper", "sku-2col-grid"):
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/08_vant_product_card.png")
    else:
        official_candidates.append("tutorial/skills/client-scene-recreation/assets/real-app-references/02_weui_form_cells_input.png")

    tdesign_mp = "tutorial/skills/client-scene-recreation/assets/real-app-references/14_tdesign_miniprogram_overview.png"
    if tdesign_mp not in official_candidates:
        official_candidates.append(tdesign_mp)

    return {
        "preview_png": preview_png,
        "preview_pngs": [preview_png],
        "official_ref_png": official_candidates[0],
        "official_ref_pngs": official_candidates,
        "lego_showcase_board": "tutorial/skills/client-scene-recreation/assets/template-previews/20_lego_combinatorial_3seeds.jpg",
        "multimodal_gate_instruction": (
            "动笔前必须调用 view_image 查看 preview_png、official_ref_png 与 20_lego_combinatorial_3seeds.jpg；"
            "直接使用 lego_recipe.starter_html 挂载 bigtech-lego.css/.js（含 data-genre 流派与 customTokens 参数化色板），"
            "严禁手写野生简陋 CSS！"
        ),
    }


# ============================================================================
# 6. History-Aware Non-Colliding Selector (UI Axes + 8-Category Avatars)
# ============================================================================

def load_history(history_path: Path) -> list[dict]:
    if not history_path.is_file():
        return []
    try:
        data = json.loads(history_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("episodes"), list):
            return data["episodes"]
        if isinstance(data, list):
            return data
    except (OSError, json.JSONDecodeError):
        return []
    return []


def save_history(history_path: Path, episodes: list[dict]) -> None:
    history_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "heaotang-r6.2-ui-recipe-history-v2",
        "note": "Local untracked episode UI & diverse WeChat avatar anti-collision history.",
        "episodes": episodes[-60:],
    }
    history_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def select_non_colliding_parametric_recipe(
    episode: str,
    query: str,
    profile: dict,
    prior_episodes: list[dict],
    seed: str,
) -> dict:
    """Select non-colliding `(genre, palette, customTokens, skin, radius, header, nav, body, dock, cardVariant)`."""
    last_5 = prior_episodes[-5:]
    last_4 = prior_episodes[-4:]
    last_3 = prior_episodes[-3:]
    last_2 = prior_episodes[-2:]
    last_1 = prior_episodes[-1:]

    genres_5 = {h.get("genre") for h in last_5}
    genres_4 = {h.get("genre") for h in last_4}
    skins_5 = {h.get("skin") for h in last_5}
    palettes_5 = {h.get("palette_id") for h in last_5}
    headers_4 = {h.get("header") for h in last_4}
    navs_4 = {h.get("nav") for h in last_4}
    bodies_5 = {h.get("body") for h in last_5}
    bodies_4 = {h.get("body") for h in last_4}
    docks_3 = {h.get("dock") for h in last_3}
    radii_2 = {h.get("radius") for h in last_2}

    # Step 1: Select structural 6-tuple (genre, radius, header, nav, body, dock)
    tiers = [
        lambda c: (
            c[0] not in (genres_5 if len(genres_5) < len(GENRES) else genres_4)
            and c[1] not in radii_2
            and c[2] not in headers_4
            and c[3] not in navs_4
            and c[4] not in bodies_5
            and c[5] not in docks_3
        ),
        lambda c: (
            c[0] not in genres_4
            and c[1] not in ({h.get("radius") for h in last_1})
            and c[2] not in ({h.get("header") for h in last_3})
            and c[3] not in ({h.get("nav") for h in last_3})
            and c[4] not in bodies_4
            and c[5] not in ({h.get("dock") for h in last_2})
        ),
        lambda c: all(
            c[idx] != last_1[0].get(k)
            for idx, k in enumerate(("genre", "radius", "header", "nav", "body", "dock"))
            if last_1
        ),
    ]

    struct_candidates: list[tuple[str, str, str, str, str, str]] = []
    for pred in tiers:
        struct_candidates = [c for c in COMPATIBLE_STRUCTURAL_COMBOS if pred(c)]
        if struct_candidates:
            break
    if not struct_candidates:
        struct_candidates = list(COMPATIBLE_STRUCTURAL_COMBOS)

    pref_genres = set(profile["preferred_genres"])
    pref_headers = set(profile["preferred_headers"])
    pref_navs = set(profile["preferred_navs"])
    pref_bodies = set(profile["preferred_bodies"])
    pref_docks = set(profile["preferred_docks"])

    best_struct = struct_candidates[0]
    best_rank = (-1, -1)
    for combo in struct_candidates:
        genre, radius, header, nav, body, dock = combo
        affinity = 0
        if genre in pref_genres:
            affinity += 4 if genre == profile["preferred_genres"][0] else 3
        if body in pref_bodies:
            affinity += 5 if body == profile["preferred_bodies"][0] else 3
        if header in pref_headers:
            affinity += 2
        if nav in pref_navs:
            affinity += 2
        if dock in pref_docks:
            affinity += 2
        jitter = _stable_int(f"{seed}|{episode}|{query}|{'/'.join(combo)}") % 7
        tie = _stable_int(f"tie|{seed}|{episode}|{'/'.join(combo)}")
        if (affinity + jitter, tie) > best_rank:
            best_rank = (affinity + jitter, tie)
            best_struct = combo

    genre, radius, header, nav, body, dock = best_struct

    # Step 2: Select non-colliding Palette + Base Skin (neither palette_id nor base_skin in last 5!)
    genre_palettes = list(PALETTES_BY_GENRE[genre])
    pal_candidates = [
        p for p in genre_palettes
        if p["id"] not in palettes_5 and p["base_skin"] not in skins_5
    ]
    if not pal_candidates:
        pal_candidates = [p for p in genre_palettes if p["id"] not in palettes_5]
    if not pal_candidates:
        pal_candidates = genre_palettes

    pal_scored = sorted(
        pal_candidates,
        key=lambda p: _stable_int(f"pal|{seed}|{episode}|{query}|{p['id']}"),
        reverse=True,
    )
    chosen_palette = pal_scored[0]
    skin = chosen_palette["base_skin"]

    shift_idx = _stable_int(f"hsl|{seed}|{episode}|{query}") % len(PROCEDURAL_HSL_SHIFTS_DEG)
    hsl_shift = PROCEDURAL_HSL_SHIFTS_DEG[shift_idx]
    custom_tokens = apply_procedural_hsl_variation(chosen_palette["tokens"], genre, hsl_shift)

    # Step 3: Select non-colliding Card Micro-Variants (imgPos, ctaStyle, statusOS)
    prev_img_pos = {h.get("img_pos") for h in last_2}
    prev_cta = {h.get("cta_style") for h in last_2}
    prev_os = {h.get("status_os") for h in last_2}
    valid_cvs = valid_card_variants_for_body(body)
    cv_filtered = [
        cv for cv in valid_cvs
        if cv[0] not in prev_img_pos and cv[1] not in prev_cta and cv[2] not in prev_os
    ]
    if not cv_filtered and last_1:
        cv_filtered = [
            cv for cv in valid_cvs
            if cv[0] != last_1[0].get("img_pos")
            and cv[1] != last_1[0].get("cta_style")
            and cv[2] != last_1[0].get("status_os")
        ]
    if not cv_filtered:
        cv_filtered = valid_cvs

    cv_winner = max(
        cv_filtered,
        key=lambda cv: _stable_int(f"cv|{seed}|{episode}|{query}|{'/'.join(cv)}"),
    )
    img_pos, cta_style, status_os = cv_winner

    return {
        "genre": genre,
        "palette_id": chosen_palette["id"],
        "palette_name_zh": chosen_palette["name_zh"],
        "hsl_shift_deg": hsl_shift,
        "custom_tokens": custom_tokens,
        "skin": skin,
        "radius": radius,
        "header": header,
        "nav": nav,
        "body": body,
        "dock": dock,
        "card_variant": {
            "imgPos": img_pos,
            "ctaStyle": cta_style,
            "statusOS": status_os,
        },
    }


def select_fresh_photo_tasks(
    episode: str,
    query: str,
    host_mode: str,
    profile: dict,
    header: str,
    body: str,
    prior_episodes: list[dict],
    seed: str,
) -> tuple[list[dict], list[str], list[str]]:
    """Select episode-exclusive fresh photo tasks enforcing Mainland China WeChat avatar reality.

    Enforces:
      - <= 4% front-facing human portraits (`staff_avatar`), restricted ONLY to stylist/consultant service badge cards
        (`0%` in ordinary WeChat chats / transfers / desktop chats!)
      - 12%-15% `wechat_default_gray` (official #DFE1E5 WeChat default gray silhouette for store register phones,
        busy uncles, delivery drivers & temp accounts)
      - >= 82% across `cartoon_retro_anime`, `youth_meme_doodle`, `art_painting`, `fresh_ins_aesthetic`,
        `folksy_kitschy_lucky`, and `cute_pets_closeup` (plus back-view travel/seaside silhouettes & scenery)
    """
    used_personas_5: set[str] = set()
    for h in prior_episodes[-5:]:
        used_personas_5.update(h.get("avatar_personas", []))

    prev_ep_cats: set[str] = set()
    for h in prior_episodes[-1:]:
        prev_ep_cats.update(h.get("avatar_categories", []))

    # Track rolling avatar categories (including staff_avatar when used) across up to 14 prior episodes
    recent_avatar_cats: list[str] = []
    for h in prior_episodes[-14:]:
        recent_avatar_cats.extend(h.get("avatar_categories", []))

    ep_clean = re.sub(r"[^a-zA-Z0-9_-]+", "", episode.lower()) or "ep"
    store_dir = f"apps/{ep_clean}-{profile['store_slug']}/photos"

    wx_by_cat: dict[str, list[dict[str, str]]] = {
        cat: [p for p in WECHAT_AVATAR_BANK if p["avatar_category"] == cat]
        for cat in AVATAR_CATEGORIES
    }
    comm_by_kind: dict[str, list[dict[str, str]]] = {
        k: [p for p in COMMERCIAL_PHOTO_BANK if p["kind"] == k]
        for k in ("staff_avatar", "store_banner", "product_item")
    }

    chosen_ids: list[str] = []
    chosen_avatar_cats: list[str] = []

    def _pick_diverse_wechat_avatar(slot_salt: str, role_hint: str = "general") -> dict[str, str]:
        combined = recent_avatar_cats + chosen_avatar_cats
        total_so_far = len(combined)
        gray_so_far = sum(1 for c in combined if c == "wechat_default_gray")
        mid_so_far = sum(1 for c in combined if c == "middle_age_outdoor")
        non_core_so_far = sum(1 for c in combined if c not in CORE6_AVATAR_CATEGORIES)

        # 1. Cap wechat_default_gray strictly <= 15.0%, boost when rolling share < 12.6% so it lands right in 12%-15%
        allow_default_gray = (
            "wechat_default_gray" not in chosen_avatar_cats
            and ((gray_so_far + 1) / max(7, total_so_far + 1)) <= 0.148
        )
        need_default_gray = (
            allow_default_gray
            and total_so_far >= 4
            and (gray_so_far / max(1, total_so_far)) < 0.128
        )

        # 2. Protect >= 82% share for Core 6 categories across rolling window
        allow_minor_scenery_or_backview = (
            total_so_far >= 10
            and ((non_core_so_far + 1) / (total_so_far + 1)) <= 0.172
            and ((mid_so_far + 1) / max(10, total_so_far + 1)) <= 0.08
        )

        candidate_cats: list[str] = []
        for c in AVATAR_CATEGORIES:
            if c in chosen_avatar_cats:
                continue
            if c == "wechat_default_gray" and not allow_default_gray:
                continue
            if c in ("young_trendy_life", "middle_age_outdoor") and not allow_minor_scenery_or_backview:
                continue
            candidate_cats.append(c)

        if not candidate_cats:
            candidate_cats = [c for c in CORE6_AVATAR_CATEGORIES if c not in chosen_avatar_cats]

        fresh_cats = [c for c in candidate_cats if c not in prev_ep_cats or (c == "wechat_default_gray" and need_default_gray)]
        active_cats = fresh_cats if fresh_cats else candidate_cats

        cat_scored: list[tuple[int, str]] = []
        for c in active_cats:
            base_w = int(CN_AVATAR_DISTRIBUTION_WEIGHTS.get(c, 0.12) * 300)
            raw_mod = _stable_int(f"cat|{seed}|{episode}|{query}|{slot_salt}|{c}") % 100
            score = base_w + raw_mod
            if c == "wechat_default_gray":
                if need_default_gray and role_hint in ("register_or_uncle", "boss", "customer"):
                    score += 220
                elif role_hint == "register_or_uncle":
                    score += 38
                else:
                    score -= 18
            elif role_hint == "boss" and c == "folksy_kitschy_lucky":
                score += 18
            elif role_hint == "young_clerk" and c in ("youth_meme_doodle", "cartoon_retro_anime"):
                score += 14
            elif c in ("young_trendy_life", "middle_age_outdoor"):
                score -= 22
            cat_scored.append((score, c))

        cat_scored.sort(key=lambda x: x[0], reverse=True)
        picked_cat = cat_scored[0][1]
        chosen_avatar_cats.append(picked_cat)

        pool = [
            p for p in wx_by_cat[picked_cat]
            if p["id"] not in used_personas_5 and p["id"] not in chosen_ids
        ]
        if not pool:
            pool = [p for p in wx_by_cat[picked_cat] if p["id"] not in chosen_ids]
        winner = max(pool, key=lambda p: _stable_int(f"wxp|{seed}|{episode}|{query}|{slot_salt}|{p['id']}"))
        chosen_ids.append(winner["id"])
        return winner

    def _pick_commercial(kind: str, preferred_ids: tuple[str, ...] = (), slot_salt: str = "") -> dict[str, str]:
        pool = [
            p for p in comm_by_kind[kind]
            if p["id"] not in used_personas_5 and p["id"] not in chosen_ids
        ]
        if not pool:
            pool = [p for p in comm_by_kind[kind] if p["id"] not in chosen_ids]
        pref_set = set(preferred_ids)
        winner = max(
            pool,
            key=lambda p: (1 if p["id"] in pref_set else 0, _stable_int(f"cmp|{seed}|{episode}|{query}|{slot_salt}|{p['id']}")),
        )
        chosen_ids.append(winner["id"])
        return winner

    if host_mode in ("wechat-chat-locked", "wechat-pay-locked"):
        # STRICT 0% front-facing real human headshots in WeChat chats & transfers!
        av_peer = _pick_diverse_wechat_avatar("wx_peer", role_hint="register_or_uncle")
        av_boss = _pick_diverse_wechat_avatar("wx_boss", role_hint="boss")
        av_clerk = _pick_diverse_wechat_avatar("wx_clerk", role_hint="young_clerk")
        item1 = _pick_commercial("product_item", preferred_ids=profile["item_pool"], slot_salt="wx_item")
        raw_specs = [
            ("avatar_customer_or_peer", f"{store_dir}/avatar-peer-1.jpg", av_peer, "客户/供货叔/前台平板真实微信头像（含默认灰头像与多元非正脸）"),
            ("avatar_shop_boss", f"{store_dir}/avatar-boss.jpg", av_boss, "店主招财/卡通/萌宠真实微信头像（严禁真人正脸照）"),
            ("avatar_young_clerk", f"{store_dir}/avatar-clerk-1.jpg", av_clerk, "年轻店员线条小狗/表情包/动漫微信头像"),
            ("chat_or_order_photo", f"{store_dir}/item-1.jpg", item1, f"结合本期「{query}」的无字实物配图"),
        ]
    elif host_mode == "desktop-crop-clone":
        av_client1 = _pick_diverse_wechat_avatar("desk_c1", role_hint="register_or_uncle")
        av_client2 = _pick_diverse_wechat_avatar("desk_c2", role_hint="customer")
        av_operator = _pick_diverse_wechat_avatar("desk_op", role_hint="young_clerk")
        item1 = _pick_commercial("product_item", preferred_ids=profile["item_pool"], slot_salt="desk_item")
        raw_specs = [
            ("external_client_avatar_1", f"{store_dir}/avatar-client-1.jpg", av_client1, "外部客户1多元真实微信头像（零真人正脸）"),
            ("external_client_avatar_2", f"{store_dir}/avatar-client-2.jpg", av_client2, "外部客户2异类风格微信头像"),
            ("workbench_operator_avatar", f"{store_dir}/avatar-staff-1.jpg", av_operator, "店务工作台账号非正脸多元头像"),
            ("table_sku_thumb_1", f"{store_dir}/item-1.jpg", item1, f"表格商品无标实拍缩略图（{query}）"),
        ]
    else:
        banner = _pick_commercial("store_banner", preferred_ids=profile["banner_pool"], slot_salt="mp_banner")
        # Front-facing service badge portrait strictly <= 4% across all avatars, ONLY for stylist/consultant booking cards!
        combined_now = recent_avatar_cats + chosen_avatar_cats
        front_so_far = sum(1 for c in combined_now if c == "staff_avatar")
        is_stylist_service_badge = (
            profile["id"] == "beauty_studio_editorial"
            and body in ("booking-slot-matrix", "package-tier-cards")
            and any(k in query for k in ("美发", "剪发", "造型", "理发", "主理人", "顾问", "私教"))
        )
        allow_front_badge = (
            is_stylist_service_badge
            and ((front_so_far + 1) / max(28, len(combined_now) + 3)) <= 0.04
        )
        if allow_front_badge:
            badge_av = _pick_commercial("staff_avatar", preferred_ids=profile["staff_pool"], slot_salt="mp_staff")
            chosen_avatar_cats.append("staff_avatar")
            badge_usage = f"造型师/顾问小程序服务工牌照（严格受控 ≤4% 配额，仅限工牌卡，适配 {body}）"
        else:
            badge_av = _pick_diverse_wechat_avatar("mp_store_av", role_hint="boss")
            badge_usage = f"门店主理/店招多元品牌感头像（严禁普通账号滥用真人正脸，适配 {body}）"

        wx_av1 = _pick_diverse_wechat_avatar("mp_wx_1", role_hint="register_or_uncle")
        wx_av2 = _pick_diverse_wechat_avatar("mp_wx_2", role_hint="young_clerk")
        item1 = _pick_commercial("product_item", preferred_ids=profile["item_pool"], slot_salt="mp_item_1")
        raw_specs = [
            ("store_hero_banner", f"{store_dir}/banner-store.jpg", banner, f"门店实景环境横幅（适配 {header}）"),
            ("staff_or_artisan_avatar", f"{store_dir}/avatar-staff-1.jpg", badge_av, badge_usage),
            ("customer_wechat_avatar_1", f"{store_dir}/avatar-client-1.jpg", wx_av1, "顾客/熟客1中国本土多元微信头像（含12%-15%默认灰剪影抽样）"),
            ("customer_wechat_avatar_2", f"{store_dir}/avatar-client-2.jpg", wx_av2, "顾客/熟客2异类混搭微信头像（同屏跨类别打散）"),
            ("primary_sku_photo_1", f"{store_dir}/item-1.jpg", item1, f"主推商品/服务无字高清实拍图（{query}）"),
        ]

    tasks: list[dict] = []
    for slot_name, rel_save_path, persona, usage_zh in raw_specs:
        w_str, h_str = persona["dimensions"].split("x")
        cat_name = persona.get("avatar_category", persona["kind"])
        task_item: dict = {
            "slot": slot_name,
            "persona_id": persona["id"],
            "avatar_category": cat_name,
            "persona_label_zh": persona["label_zh"],
            "usage_zh": usage_zh,
            "dimensions": persona["dimensions"],
            "width": int(w_str),
            "height": int(h_str),
            "save_path": rel_save_path,
            "pil_export_spec": f"ImageOps.fit(img.convert('RGB'), ({w_str}, {h_str}), LANCZOS) -> JPEG quality=92, subsampling=0",
            "prompt": f"[Episode {episode} · {query}] {persona['prompt']}",
            "anti_reuse_warning": HARD_ANTI_REUSE_WARNING,
        }
        if cat_name == "wechat_default_gray":
            task_item["official_default_avatar_template"] = WECHAT_DEFAULT_GRAY_REL_PATH
            task_item["copy_hint_zh"] = (
                f"可直接复制包内 400x400 微信官方默认灰头像 `{WECHAT_DEFAULT_GRAY_REL_PATH}` 到 `{rel_save_path}`"
            )
        tasks.append(task_item)

    return tasks, chosen_ids, chosen_avatar_cats


# ============================================================================
# 7. Ready-to-Paste `BigTechLego` Parametric Starter HTML Builder
# ============================================================================

def build_bigtech_lego_starter_html(
    episode: str,
    profile: dict,
    selected: dict,
) -> str:
    """Build a 1080x1920 BigTechLego HTML page with genre, customTokens, cardVariant & zero violations."""
    ep_clean = re.sub(r"[^a-zA-Z0-9_-]+", "", episode.lower()) or "ep"
    app_rel_dir = f"apps/{ep_clean}-{profile['store_slug']}"
    genre = selected["genre"]
    skin = selected["skin"]
    radius = selected["radius"]
    header = selected["header"]
    nav = selected["nav"]
    body = selected["body"]
    dock = selected["dock"]
    cv = selected["card_variant"]
    tokens_json = json.dumps(selected["custom_tokens"], ensure_ascii=False)

    nav_items_objs = [
        {"id": f"cat-{idx}", "label": label, "active": idx == 0}
        for idx, label in enumerate(profile["sample_categories"])
    ]
    nav_items_json = json.dumps(nav_items_objs, ensure_ascii=False)
    it0, it1, it2 = profile["sample_items"]
    prefix = profile["mosaic_prefix"]
    suffix = profile["store_suffix"]
    nav_title = profile["nav_title"]

    return f"""<!doctype html>
<html lang="zh-CN" data-device="mobile" data-genre="{genre}" data-skin="{skin}" data-radius="{radius}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=1080,initial-scale=1">
  <title>{nav_title}</title>
  <!-- 部署于 {app_rel_dir}/index.html 时，直接挂载包内参数化大厂与潮店积木引擎 -->
  <link rel="stylesheet" href="../../tutorial/skills/client-scene-recreation/assets/lego-kit/bigtech-lego.css">
</head>
<body>
  <div id="lego-app"></div>

  <script src="../../tutorial/skills/client-scene-recreation/assets/shells/chrome-kit.js"></script>
  <script src="../../tutorial/skills/client-scene-recreation/assets/templates/wechat-pay/phone-statusbars.js"></script>
  <script src="../../tutorial/skills/client-scene-recreation/assets/lego-kit/bigtech-lego.js"></script>
  <script>
    // 本期独享图像统一从 ./photos/ 读取，禁止跨期复用历史示例照片
    const QUICK_BADGE_ICONS = [
      ShellKit.icon('store', 30),
      ShellKit.icon('calendar', 30),
      ShellKit.icon('sparkles', 30),
      ShellKit.icon('shopping-cart', 30)
    ];

    BigTechLego.mount({{
      target: '#lego-app',
      genre: '{genre}',
      skin: '{skin}',
      customTokens: {tokens_json},
      radius: '{radius}',
      navTitle: '{nav_title}',
      statusTime: '10:24',
      statusOS: '{cv["statusOS"]}',
      cardVariant: {{
        imgPos: '{cv["imgPos"]}',
        ctaStyle: '{cv["ctaStyle"]}',
        statusOS: '{cv["statusOS"]}'
      }},
      mosaicPrefixes: ['{prefix}'],
      header: {{
        type: '{header}',
        storeHtml: '<span data-mosaic>{prefix}</span>{suffix}',
        banner: './photos/banner-store.jpg',
        avatar: './photos/avatar-staff-1.jpg',
        rating: '4.9',
        hours: '营业中 09:30-21:30',
        distance: '距您 360m · 步行5分钟',
        notice: '线上提前锁位到店免排队 · 明码标价零隐形推销',
        trustBadges: ['明码标价', '到店免等', '微信支付'],
        kpis: [
          {{ label: '今日已约单量', value: '26 单', delta: '+18%' }},
          {{ label: '今日实收合计', value: '¥2486.50', delta: '营业顺畅' }},
          {{ label: '当前空余名额', value: '3 位可约', delta: '闲时立减' }}
        ]
      }},
      nav: {{
        type: '{nav}',
        items: {nav_items_json}
      }},
      body: {{
        type: '{body}',
        sectionTitle: '本店人气精选项目 (3)',
        sectionHint: '支持微信支付 · 团购券核销 · 会员储值扣款',
        cardVariant: {{
          imgPos: '{cv["imgPos"]}',
          ctaStyle: '{cv["ctaStyle"]}'
        }},
        staff: [
          {{
            name: '周店长',
            role: '8年资深主理',
            avatar: './photos/avatar-staff-1.jpg',
            service: '{it0["title"]}',
            price: {it0["price"]},
            quota: '早班余3位',
            active: true
          }},
          {{
            name: '林老师',
            role: '中班护理师',
            avatar: './photos/avatar-client-1.jpg',
            service: '{it1["title"]}',
            price: {it1["price"]},
            quota: '中班余2位',
            active: false
          }}
        ],
        days: [
          {{ wk: '今天', dt: '11/20', tag: '闲时惠', active: true }},
          {{ wk: '明天', dt: '11/21', tag: '可约' }},
          {{ wk: '周六', dt: '11/22', tag: '紧张' }},
          {{ wk: '周日', dt: '11/23', tag: '可约' }}
        ],
        slots: [
          {{ time: '10:30', status: 'full', label: '已约满' }},
          {{ time: '11:30', status: 'full', label: '已约满' }},
          {{ time: '13:30', status: 'open', label: '已选时段', promo: '闲时优惠', active: true }},
          {{ time: '15:00', status: 'open', label: '可约', promo: '闲时优惠' }},
          {{ time: '16:30', status: 'open', label: '余1位' }},
          {{ time: '19:00', status: 'full', label: '已约满' }}
        ],
        items: [
          {{
            id: 'sku-1',
            title: '{it0["title"]}',
            desc: '{it0["spec"]}',
            image: './photos/item-1.jpg',
            ribbon: '人气TOP1',
            tags: ['{it0["tag"]}', '明码标价'],
            sales: '{it0["sales"]}',
            price: {it0["price"]},
            origPrice: {it0["origPrice"]},
            qty: 1
          }},
          {{
            id: 'sku-2',
            title: '{it1["title"]}',
            desc: '{it1["spec"]}',
            image: './photos/item-1.jpg',
            tags: ['{it1["tag"]}'],
            sales: '{it1["sales"]}',
            price: {it1["price"]},
            origPrice: {it1["origPrice"]},
            qty: 0
          }},
          {{
            id: 'sku-3',
            title: '{it2["title"]}',
            desc: '{it2["spec"]}',
            image: './photos/banner-store.jpg',
            tags: ['{it2["tag"]}'],
            sales: '{it2["sales"]}',
            price: {it2["price"]},
            origPrice: {it2["origPrice"]},
            soldOut: true
          }}
        ],
        records: [
          {{
            user: '3栋王姐',
            phone: '138<span data-mosaic>5920</span>6618',
            avatar: './photos/avatar-client-1.jpg',
            title: '{it0["title"]}',
            amount: '¥{it0["price"]}',
            status: '微信支付',
            time: '10:12'
          }},
          {{
            user: '纸品配送-张哥',
            phone: '158<span data-mosaic>3084</span>1925',
            avatar: './photos/avatar-client-2.jpg',
            title: '{it1["title"]}',
            amount: '¥{it1["price"]}',
            status: '会员储值扣款',
            time: '09:46'
          }}
        ]
      }},
      dock: {{
        type: '{dock}',
        count: 1,
        total: {it0["price"]},
        discountText: '已享错峰特惠立减 · 到店免等（含税实付价）',
        subtitle: '已选 1 项 · 支持随时退改',
        secondaryLabel: '电话问店里',
        secondaryIcon: 'phone',
        primaryLabel: '立即锁位预约 · ¥{it0["price"]}',
        cta: '去结算 (1)'
      }}
    }});
  </script>
</body>
</html>"""


# ============================================================================
# 8. Main Recipe Composer Entrypoint
# ============================================================================

def compose_recipe(
    episode: str,
    query: str,
    seed: str | None = None,
    history_path: Path = DEFAULT_HISTORY_PATH,
    persist_history: bool = True,
) -> dict:
    episode_norm = (episode or "E01").strip()
    query_norm = (query or "宠物洗澡 预约").strip()
    effective_seed = str(seed) if seed is not None else "r62-v2-seed"

    history = load_history(history_path)
    prior_episodes = [h for h in history if h.get("episode") != episode_norm]

    host_mode, archetype = detect_host_mode_and_archetype(query_norm)
    profile = match_industry_profile(query_norm)

    selected = select_non_colliding_parametric_recipe(
        episode=episode_norm,
        query=query_norm,
        profile=profile,
        prior_episodes=prior_episodes,
        seed=effective_seed,
    )

    fresh_tasks, chosen_personas, chosen_wx_cats = select_fresh_photo_tasks(
        episode=episode_norm,
        query=query_norm,
        host_mode=host_mode,
        profile=profile,
        header=selected["header"],
        body=selected["body"],
        prior_episodes=prior_episodes,
        seed=effective_seed,
    )

    starter_html = build_bigtech_lego_starter_html(
        episode=episode_norm,
        profile=profile,
        selected=selected,
    )

    ref_visuals = select_reference_visuals(
        host_mode=host_mode,
        archetype=archetype,
        nav=selected["nav"],
        body=selected["body"],
        dock=selected["dock"],
    )

    if persist_history:
        cv = selected["card_variant"]
        updated_history = prior_episodes + [
            {
                "episode": episode_norm,
                "query": query_norm,
                "host_mode": host_mode,
                "genre": selected["genre"],
                "palette_id": selected["palette_id"],
                "skin": selected["skin"],
                "radius": selected["radius"],
                "header": selected["header"],
                "nav": selected["nav"],
                "body": selected["body"],
                "dock": selected["dock"],
                "img_pos": cv["imgPos"],
                "cta_style": cv["ctaStyle"],
                "status_os": cv["statusOS"],
                "avatar_personas": chosen_personas,
                "avatar_categories": chosen_wx_cats,
            }
        ]
        save_history(history_path, updated_history)

    return {
        "episode": episode_norm,
        "query": query_norm,
        "combinatorial_space_size": COMBINATORIAL_SPACE_SIZE,
        "discrete_64palette_compatible_space": DISCRETE_COMPATIBLE_SPACE_SIZE,
        "palette_bank_size": len(CURATED_PALETTES),
        "wechat_avatar_bank_size": len(WECHAT_AVATAR_BANK),
        "total_photo_prompt_bank_size": len(PERSONA_PHOTO_BANK),
        "host_mode": host_mode,
        "anti_reuse_hard_rule": HARD_ANTI_REUSE_WARNING,
        "cn_avatar_distribution_policy": {
            "weights": CN_AVATAR_DISTRIBUTION_WEIGHTS,
            "wechat_default_gray_asset": WECHAT_DEFAULT_GRAY_REL_PATH,
            "hard_rules": [
                "普通微信聊天与转账 0% 真人正脸照；真人正脸（staff_avatar）全库与跨期抽样严格 <= 4%，仅限美业/顾问小程序工牌卡！",
                "若微信头像出现真人元素，必为完全看不清正脸的旅行/海边/雪山远景背影剪影（young_trendy_life）！",
                "12%–15% 必配微信官方默认灰底白剪影头像（wechat_default_gray，对应前台平板、送水老李、临时工作号）！",
                "82%+ 主力覆盖卡通动漫、搞笑表情包/线条小狗、油画艺术、INS花束冰咖、招财猫/财神/锦鲤、怼脸萌宠六大国民流派！",
            ],
        },
        "fresh_photo_spec_doc": "tutorial/skills/client-scene-recreation/references/fresh-photo-generation-spec.md",
        "lego_recipe": {
            "genre": selected["genre"],
            "palette_id": selected["palette_id"],
            "palette_name_zh": selected["palette_name_zh"],
            "hsl_shift_deg": selected["hsl_shift_deg"],
            "customTokens": selected["custom_tokens"],
            "skin": selected["skin"],
            "radius": selected["radius"],
            "header": selected["header"],
            "nav": selected["nav"],
            "body": selected["body"],
            "dock": selected["dock"],
            "cardVariant": selected["card_variant"],
            "lego_css_path": "tutorial/skills/client-scene-recreation/assets/lego-kit/bigtech-lego.css",
            "lego_js_path": "tutorial/skills/client-scene-recreation/assets/lego-kit/bigtech-lego.js",
            "granular_js_calls": [
                f"BigTechLego.renderHeader('{selected['header']}', headerData)",
                f"BigTechLego.renderNav('{selected['nav']}', navItems)",
                f"BigTechLego.renderBody('{selected['body']}', bodyData)",
                f"BigTechLego.renderDock('{selected['dock']}', dockData)",
            ],
            "starter_html": starter_html,
        },
        "reference_visuals": ref_visuals,
        "fresh_photo_generation_tasks": fresh_tasks,
    }


# ============================================================================
# 9. Built-In Regression, WCAG Contrast & 15-Episode Localization Self-Check
# ============================================================================

def _read_png_size(path: Path) -> tuple[int, int]:
    hdr = path.read_bytes()[:24]
    assert len(hdr) == 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {path}"
    return struct.unpack(">II", hdr[16:24])


def _verify_wx_default_gray_jpeg(path: Path) -> None:
    assert path.is_file(), f"Missing official WeChat default gray avatar: {path}"
    raw = path.read_bytes()
    assert len(raw) >= 4096 and raw[:2] == b"\xff\xd8", f"Invalid JPEG for {path}"
    try:
        from PIL import Image
        with Image.open(path) as im:
            assert im.size == (400, 400), f"Expected 400x400 for {path}, got {im.size}"
            rgb = im.convert("RGB")
            corner = rgb.getpixel((16, 16))
            head_center = rgb.getpixel((200, 140))
            shoulder_center = rgb.getpixel((200, 285))
            # Corner ~ #DFE1E5 (223, 225, 229); head & shoulder centers pure white (~255)
            assert 215 <= corner[0] <= 232 and 217 <= corner[1] <= 234 and 220 <= corner[2] <= 238, (
                f"Expected #DFE1E5 cool-gray corner on {path}, got {corner}"
            )
            assert min(head_center) >= 248 and min(shoulder_center) >= 248, (
                f"Expected crisp white head-and-shoulders silhouette on {path}, got head={head_center}, shoulder={shoulder_center}"
            )
    except ImportError:
        pass


def self_check() -> None:
    # 1. Verify multi-million combinatorial space & axes
    assert len(CURATED_PALETTES) == 64, f"Expected 64 curated palettes, got {len(CURATED_PALETTES)}"
    assert len({p["id"] for p in CURATED_PALETTES}) == 64, "Duplicate palette IDs found"
    assert len(GENRES) == 6 and len(SKINS) == 8 and len(RADII) == 3
    assert len(HEADERS) == 5 and len(NAVS) == 5 and len(BODIES) == 6 and len(DOCKS) == 4
    assert DISCRETE_COMPATIBLE_SPACE_SIZE >= 2_500_000, (
        f"Expected discrete 64-palette compatible space >= 2,500,000, got {DISCRETE_COMPATIBLE_SPACE_SIZE}"
    )
    assert COMBINATORIAL_SPACE_SIZE >= 2_500_000, (
        f"Expected parametric combinatorial space >= 2,500,000, got {COMBINATORIAL_SPACE_SIZE}"
    )
    assert not is_compatible_structural_combo(
        "commercial", "soft", "hero-banner-float", "left-sidebar-rail", "sku-2col-grid", "vant-submit-bar"
    ), "Cramped left-sidebar-rail + sku-2col-grid must be excluded"

    # 2. Verify WCAG 2.1 contrast across all 64 palettes × all 5 procedural HSL shifts (320 token sets)
    for pal in CURATED_PALETTES:
        for genre in pal["suited_genres"]:
            for shift in PROCEDURAL_HSL_SHIFTS_DEG:
                toks = apply_procedural_hsl_variation(pal["tokens"], genre, shift)
                ink_contrast = wcag_contrast_ratio(toks["ink"], toks["cardBg"])
                assert ink_contrast >= 7.0, (
                    f"Low ink/cardBg contrast ({ink_contrast:.2f}) in {pal['id']} ({genre}, shift={shift})"
                )
                if genre == "dark-lounge":
                    prim_c = wcag_contrast_ratio(toks["primary"], toks["cardBg"])
                    assert prim_c >= 4.5, (
                        f"Low dark-lounge primary contrast ({prim_c:.2f}) in {pal['id']} (shift={shift})"
                    )
                else:
                    btn_c = wcag_contrast_ratio(toks["primary"], "#FFFFFF")
                    assert btn_c >= 4.5, (
                        f"Low button white-text contrast ({btn_c:.2f}) in {pal['id']} (shift={shift})"
                    )

    # 3. Verify Mainland-China WeChat Avatar Reality:
    #    - avatar-wx-default.jpg 400x400 #DFE1E5 + white silhouette verified on disk
    #    - front-facing human portraits <= 4% (service badges ONLY; 0% in WECHAT_AVATAR_BANK)
    #    - wechat_default_gray 12%–15%
    #    - Core 6 (cartoon/anime, memes/line-puppies, oil paintings, INS flowers/coffee, lucky figurines, pets) >= 82%
    _verify_wx_default_gray_jpeg(WECHAT_DEFAULT_GRAY_ASSET)
    assert abs(sum(CN_AVATAR_DISTRIBUTION_WEIGHTS.values()) - 1.0) < 1e-6, "Weights must sum to 1.0"
    assert CN_AVATAR_DISTRIBUTION_WEIGHTS["staff_avatar"] <= 0.04
    assert 0.12 <= CN_AVATAR_DISTRIBUTION_WEIGHTS["wechat_default_gray"] <= 0.15
    assert sum(CN_AVATAR_DISTRIBUTION_WEIGHTS[c] for c in CORE6_AVATAR_CATEGORIES) >= 0.82

    assert len(WECHAT_AVATAR_BANK) >= 140, f"Expected >=140 WeChat avatars, got {len(WECHAT_AVATAR_BANK)}"
    assert len(PERSONA_PHOTO_BANK) >= 170, f"Expected >=170 total photo prompts, got {len(PERSONA_PHOTO_BANK)}"
    all_ids = [p["id"] for p in PERSONA_PHOTO_BANK]
    assert len(set(all_ids)) == len(all_ids), "Duplicate IDs in PERSONA_PHOTO_BANK"

    cat_counts = {
        c: sum(1 for p in WECHAT_AVATAR_BANK if p["avatar_category"] == c)
        for c in AVATAR_CATEGORIES
    }
    staff_count = sum(1 for p in COMMERCIAL_PHOTO_BANK if p["kind"] == "staff_avatar")
    total_avatar_pool = len(WECHAT_AVATAR_BANK) + staff_count

    front_pool_share = staff_count / total_avatar_pool
    gray_wx_share = cat_counts["wechat_default_gray"] / len(WECHAT_AVATAR_BANK)
    gray_all_share = cat_counts["wechat_default_gray"] / total_avatar_pool
    core6_wx_share = sum(cat_counts[c] for c in CORE6_AVATAR_CATEGORIES) / len(WECHAT_AVATAR_BANK)
    mid_share = cat_counts["middle_age_outdoor"] / len(WECHAT_AVATAR_BANK)

    assert front_pool_share <= 0.04, f"Front-face staff_avatar share {front_pool_share:.3f} exceeds 4% cap!"
    assert 0.12 <= gray_wx_share <= 0.15, f"wechat_default_gray WeChat share {gray_wx_share:.3f} outside 12%-15%!"
    assert 0.12 <= gray_all_share <= 0.15, f"wechat_default_gray total avatar share {gray_all_share:.3f} outside 12%-15%!"
    assert core6_wx_share >= 0.82, f"Core 6 WeChat avatar share {core6_wx_share:.3f} below 82%!"
    assert mid_share <= 0.15, f"middle_age_outdoor pool share {mid_share:.3f} exceeds 15% cap!"

    for p in PERSONA_PHOTO_BANK:
        assert "NO text" in p["prompt"] and "NO watermarks" in p["prompt"], f"Missing NO text/watermarks in {p['id']}"
        assert "sensor grain" in p["prompt"], f"Missing sensor grain instruction in {p['id']}"
        assert p["dimensions"] in ("400x400", "1080x540", "600x600")

    # 4. Verify fresh-photo-generation-spec.md exists & documents all 9 WeChat categories + <=4% rule
    assert FRESH_PHOTO_SPEC_PATH.is_file(), f"Missing {FRESH_PHOTO_SPEC_PATH}"
    spec_text = FRESH_PHOTO_SPEC_PATH.read_text(encoding="utf-8")
    assert "严禁直接跨期照搬 `assets/photos/` 里的示例图片" in spec_text
    for c in AVATAR_CATEGORIES:
        assert c in spec_text, f"Category {c} missing from fresh-photo-generation-spec.md"

    # 4b. Verify 1:1 enum synchronization with assets/lego-kit/{bigtech-lego.css,bigtech-lego.js}
    lego_css = LEGO_KIT_ROOT / "bigtech-lego.css"
    lego_js = LEGO_KIT_ROOT / "bigtech-lego.js"
    if lego_css.is_file() and lego_js.is_file():
        lego_src = lego_css.read_text(encoding="utf-8") + "\n" + lego_js.read_text(encoding="utf-8")
        for token_enum in (
            *SKINS,
            *GENRES,
            *RADII,
            *HEADERS,
            *NAVS,
            *BODIES,
            *DOCKS,
            *CARD_IMG_POSITIONS,
            *CARD_CTA_STYLES,
            *STATUS_OS_MODES,
            "customTokens",
            "cardVariant",
        ):
            assert token_enum in lego_src, f"Contract mismatch: '{token_enum}' missing from bigtech-lego.css/.js!"

    lego_board = SKILL_ROOT / "assets/template-previews/20_lego_combinatorial_3seeds.jpg"
    if lego_board.is_file():
        b_data = lego_board.read_bytes()
        assert len(b_data) > 4096 and b_data[:2] == b"\xff\xd8", f"Invalid JPEG: {lego_board}"

    # 5. Host mode routing & 0% WeChat front-face portrait checks
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_hist = Path(tmpdir) / ".ui_recipe_history.json"
        mode_cases = [
            ("M1", "店务群 早上7点 早报 群机器人", "wechat-chat-locked"),
            ("M2", "个人微信转账 老李 待确认收款", "wechat-pay-locked"),
            ("M3", "小程序支付 半屏收银台 返回商家", "wechat-pay-locked"),
            ("M4", "飞书 多维表格 库存 自动算", "desktop-crop-clone"),
            ("M5", "宠物洗澡 预约", "miniprogram-lego-combo"),
        ]
        for ep_id, q_str, expected_mode in mode_cases:
            res = compose_recipe(ep_id, q_str, history_path=tmp_hist, persist_history=False)
            assert res["host_mode"] == expected_mode, f"Query '{q_str}' got {res['host_mode']}, expected {expected_mode}"
            if expected_mode in ("wechat-chat-locked", "wechat-pay-locked", "desktop-crop-clone"):
                assert all(t["avatar_category"] != "staff_avatar" for t in res["fresh_photo_generation_tasks"]), (
                    f"Forbidden front-facing staff_avatar emitted in {expected_mode}!"
                )
            wx_cats = [
                t["avatar_category"] for t in res["fresh_photo_generation_tasks"]
                if t["avatar_category"] in AVATAR_CATEGORIES
            ]
            assert len(wx_cats) == len(set(wx_cats)), f"Duplicate avatar category in single episode {ep_id}: {wx_cats}"

    # 6. Simulate 15 consecutive episodes in tempdir & assert ZERO collisions + Mainland China avatar weights!
    sys.path.insert(0, str(ROOT / "tools"))
    import check_r_sim_clean  # type: ignore

    episode_queries = [
        ("E01", "宠物洗澡 美容 预约"),
        ("E02", "手打柠檬茶 汉堡 免排队点单"),
        ("E03", "24h自助台球 精酿酒馆 锁台开球"),
        ("E04", "主理人美发 下午错峰 剪发预约"),
        ("E05", "五金水电 灯泡 三角阀 到店自提"),
        ("E06", "鲜花店 玫瑰花束 同城闪送"),
        ("E07", "洗车 精洗 内饰除菌 工位预约"),
        ("E08", "手作烘焙 黄油可颂 咖啡自取"),
        ("E09", "社区干洗 羊绒大衣 改裤脚 排期"),
        ("E10", "夜间电竞潮玩 烧烤精酿 包厢预订"),
        ("E11", "猫咪洗护 无应激 独立猫房预约"),
        ("E12", "水果店 红富士 产地直采 档口"),
        ("E13", "羽毛球馆 室内球场 错峰锁位"),
        ("E14", "美甲美睫 日式建构 下午预约"),
        ("E15", "洗鞋馆 运动鞋焕白 取件排单"),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        sim_hist = Path(tmpdir) / ".ui_recipe_history.json"
        sim_results: list[dict] = []
        sampled_avatar_cats_all: list[str] = []
        sampled_genres_all: set[str] = set()

        for ep_id, q_str in episode_queries:
            out = compose_recipe(ep_id, q_str, seed="self-check-r62-v2", history_path=sim_hist, persist_history=True)
            assert out["combinatorial_space_size"] >= 2_500_000
            assert out["host_mode"] == "miniprogram-lego-combo"
            sampled_genres_all.add(out["lego_recipe"]["genre"])

            prev_p = ROOT / out["reference_visuals"]["preview_png"]
            off_p = ROOT / out["reference_visuals"]["official_ref_png"]
            assert prev_p.is_file() and _read_png_size(prev_p) == (1080, 1920)
            ow, oh = _read_png_size(off_p)
            assert off_p.is_file() and ow >= 1080 and oh >= 1080

            tasks = out["fresh_photo_generation_tasks"]
            assert 3 <= len(tasks) <= 5
            ep_av_cats = [
                t["avatar_category"] for t in tasks
                if t["avatar_category"] in (*AVATAR_CATEGORIES, "staff_avatar")
            ]
            assert len(ep_av_cats) == len(set(ep_av_cats)), f"Monochrome avatar category collision in {ep_id}: {ep_av_cats}"
            sampled_avatar_cats_all.extend(ep_av_cats)

            for t in tasks:
                assert t["dimensions"] in ("400x400", "1080x540", "600x600")
                assert t["save_path"].startswith("apps/") and "/photos/" in t["save_path"]
                assert "assets/photos" not in t["save_path"]
                assert t["anti_reuse_warning"] == HARD_ANTI_REUSE_WARNING

            starter = out["lego_recipe"]["starter_html"]
            assert "assets/photos" not in starter, "starter_html must NEVER reference assets/photos!"
            clean_hits = check_r_sim_clean.scan_text(starter, f"{ep_id}_starter.html", is_markup=True)
            assert clean_hits == [], f"starter_html for {ep_id} failed check_r_sim_clean: {clean_hits}"
            sim_results.append(out)

        # Verify all 6 aesthetic genres and Mainland-China avatar ratios across 45 simulated avatar slots!
        assert len(sampled_genres_all) == 6, f"Expected all 6 genres across 15 episodes, got {sampled_genres_all}"
        sim_total = len(sampled_avatar_cats_all)
        sim_front_ratio = sum(1 for c in sampled_avatar_cats_all if c == "staff_avatar") / sim_total
        sim_gray_ratio = sum(1 for c in sampled_avatar_cats_all if c == "wechat_default_gray") / sim_total
        sim_core6_ratio = sum(1 for c in sampled_avatar_cats_all if c in CORE6_AVATAR_CATEGORIES) / sim_total
        assert sim_front_ratio <= 0.04, f"Simulated front-face share {sim_front_ratio:.3f} exceeded 4%!"
        assert 0.12 <= sim_gray_ratio <= 0.15, f"Simulated wechat_default_gray share {sim_gray_ratio:.3f} outside 12%-15%!"
        assert sim_core6_ratio >= 0.82, f"Simulated Core 6 share {sim_core6_ratio:.3f} below 82%!"

        # Verify ZERO adjacent collisions & strict 5-episode window on palette/skin/personas
        for idx, cur in enumerate(sim_results):
            rec = cur["lego_recipe"]
            cur_personas = {t["persona_id"] for t in cur["fresh_photo_generation_tasks"]}
            if idx >= 1:
                prev = sim_results[idx - 1]
                prec = prev["lego_recipe"]
                prev_personas = {t["persona_id"] for t in prev["fresh_photo_generation_tasks"]}
                for axis in ("genre", "palette_id", "skin", "header", "nav", "body", "dock", "radius"):
                    assert rec[axis] != prec[axis], (
                        f"Adjacent {axis} collision between {prev['episode']} and {cur['episode']}: {rec[axis]}"
                    )
                for cv_axis in ("imgPos", "ctaStyle", "statusOS"):
                    assert rec["cardVariant"][cv_axis] != prec["cardVariant"][cv_axis], (
                        f"Adjacent cardVariant.{cv_axis} collision between {prev['episode']} and {cur['episode']}"
                    )
                assert cur_personas.isdisjoint(prev_personas), "Adjacent persona collision!"

            for back in range(1, min(5, idx) + 1):
                older = sim_results[idx - back]
                orec = older["lego_recipe"]
                older_personas = {t["persona_id"] for t in older["fresh_photo_generation_tasks"]}
                assert rec["palette_id"] != orec["palette_id"], "Palette collision within 5 episodes!"
                assert rec["skin"] != orec["skin"], "Skin collision within 5 episodes!"
                assert cur_personas.isdisjoint(older_personas), "Persona collision within 5 episodes!"

    print(
        f"PASS: compose_ui_recipe v2.1 self-check "
        f"(combinatorial_space={COMBINATORIAL_SPACE_SIZE:,} [64 palettes={DISCRETE_COMPATIBLE_SPACE_SIZE:,}], "
        f"palettes=64x5 WCAG-verified, wechat_avatars={len(WECHAT_AVATAR_BANK)} across 9 categories "
        f"[front_badge={front_pool_share:.1%}<=4%, default_gray={gray_wx_share:.1%} in 12%-15%, core6={core6_wx_share:.1%}>=82%], "
        f"15-ep sim [front={sim_front_ratio:.1%}, gray={sim_gray_ratio:.1%}, core6={sim_core6_ratio:.1%}, 0 collisions])"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("positional_query", nargs="?", default="", help="Optional positional query keywords.")
    parser.add_argument("--episode", default="E01", help="Episode ID (e.g., E04, EP12).")
    parser.add_argument("--query", default="", help='Business/scene keywords (e.g., "宠物洗澡 预约").')
    parser.add_argument("--seed", default=None, help="Optional deterministic seed.")
    parser.add_argument(
        "--history-file",
        type=Path,
        default=DEFAULT_HISTORY_PATH,
        help="Path to local untracked recipe history JSON (default: jobs/.ui_recipe_history.json).",
    )
    parser.add_argument("--no-save-history", action="store_true", help="Do not persist episode to history file.")
    parser.add_argument("--self-check", action="store_true", help="Run built-in multi-million space & 15-episode check.")
    args = parser.parse_args()

    effective_query = args.query.strip() or args.positional_query.strip()
    if args.self_check or not effective_query:
        self_check()
        if not effective_query:
            return

    recipe = compose_recipe(
        episode=args.episode,
        query=effective_query,
        seed=args.seed,
        history_path=args.history_file,
        persist_history=not args.no_save_history,
    )
    print(json.dumps(recipe, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
