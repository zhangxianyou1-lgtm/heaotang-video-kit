/**
 * Big-Tech Atomic UI Combinatorial Lego Engine (bigtech-lego.js v2.0)
 * 1080x1920 (9:16 Retina Vertical, 375pt x 2.88 Authentic Mobile Scale)
 *
 * Multi-Million Combinatorial Space (2,500,000+ Commercial Mini-Program UIs):
 *   - customTokens: { primary, primarySoft, accent, bg, cardBg, ink, muted, border }
 *   - 8 Classic Named Skins (SKINS) + 64+ Parametric Palettes
 *   - 6 Aesthetic Genres (GENRES): commercial | brutalist-pop | editorial-minimal |
 *                                  pastel-cream | industrial-dense | dark-lounge
 *   - 3 Geometry Radii (RADII): sharp | soft | pill
 *   - 5 Headers x 5 Navs x 6 Bodies x 4 Docks
 *   - Card Micro-Variants (cardVariant):
 *       imgPos: left | right | top | circle | compact-none
 *       ctaStyle: plus-circle | pill-text | stepper | outline-btn
 *       statusOS: ios | android | cropped
 */
(function (global) {
  'use strict';

  const SKINS = [
    'luckin-cobalt',
    'meituan-amber',
    'heytea-obsidian',
    'vant-crimson',
    'tdesign-blue',
    'wechat-emerald',
    'boka-teal',
    'bakery-espresso'
  ];

  const GENRES = [
    'commercial',
    'brutalist-pop',
    'editorial-minimal',
    'pastel-cream',
    'industrial-dense',
    'dark-lounge'
  ];

  const RADII = ['sharp', 'soft', 'pill'];

  const HEADERS = [
    'hero-banner-float',
    'compact-fulfillment-switch',
    'immersive-search-header',
    'community-service-card',
    'manager-kpi-strip'
  ];

  const NAVS = [
    'left-sidebar-rail',
    'capsule-scroll-pills',
    'indicator-bold-tabs',
    'segmented-control',
    'kingkong-5grid'
  ];

  const BODIES = [
    'sku-list-stepper',
    'sku-2col-grid',
    'booking-slot-matrix',
    'workorder-capacity-feed',
    'ledger-timeline-rows',
    'package-tier-cards'
  ];

  const DOCKS = [
    'floating-dark-pill-cart',
    'vant-submit-bar',
    'tabbar-4items',
    'action-dual-buttons'
  ];

  const CARD_IMG_POS = ['left', 'right', 'top', 'circle', 'compact-none'];
  const CARD_CTA_STYLES = ['plus-circle', 'pill-text', 'stepper', 'outline-btn'];
  const STATUS_OS_MODES = ['ios', 'android', 'cropped'];

  const EXTRA_ICONS = {
    'paw': '<circle cx="6.5" cy="8.5" r="2.1"/><circle cx="10.2" cy="5.5" r="2.1"/><circle cx="14.5" cy="5.8" r="2.1"/><circle cx="17.8" cy="9" r="2.1"/><path d="M12 11.2c-3.2 0-5.8 2.4-5.8 5.2 0 1.8 1.3 3.1 3.2 3.1 1.1 0 1.8-.4 2.6-.4s1.5.4 2.6.4c1.9 0 3.2-1.3 3.2-3.1 0-2.8-2.6-5.2-5.8-5.2Z"/>',
    'flower': '<circle cx="12" cy="11" r="2.8"/><path d="M12 4a3 3 0 0 1 2.6 4.5A3 3 0 0 1 18 13a3 3 0 0 1-3.8 2.9A3 3 0 0 1 9.8 16 3 3 0 0 1 6 13a3 3 0 0 1 3.4-4.5A3 3 0 0 1 12 4ZM12 16.5V22M9 19.5c1.5 0 3-1 3-2.5M15 19.5c-1.5 0-3-1-3-2.5"/>',
    'car': '<path d="M5 11 7.2 6h9.6L19 11M3.5 11h17a1.5 1.5 0 0 1 1.5 1.5V17h-2v2h-2.5v-2h-11v2H4v-2H2v-4.5A1.5 1.5 0 0 1 3.5 11Z"/><circle cx="6.8" cy="14" r="1.3"/><circle cx="17.2" cy="14" r="1.3"/>',
    'shield': '<path d="M12 2.5 19 5.5v5.8c0 4.8-3 8.6-7 10.2-4-1.6-7-5.4-7-10.2V5.5l7-3Z"/><path d="m9 12 2.1 2.1 4.2-4.2"/>',
    'droplet': '<path d="M12 2.8S6 9.6 6 14.2a6 6 0 0 0 12 0C18 9.6 12 2.8 12 2.8Z"/><path d="M9.5 15.2a2.8 2.8 0 0 0 2.5 2.3"/>',
    'gift': '<rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13M5 12v8a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-8M7.5 8a2.5 2.5 0 1 1 0-5C10 3 12 8 12 8s2-5 4.5-5a2.5 2.5 0 1 1 0 5"/>',
    'megaphone': '<path d="m3 11 14-5v12L3 13v-2ZM17 8.5a4 4 0 0 1 0 7M6 14l1.4 5h2.8L9 14.5"/>',
    'crown': '<path d="m3 7 4.5 4L12 5l4.5 6L21 7l-2 12H5L3 7Z"/><path d="M5 21h14"/>',
    'flame': '<path d="M12 2c1.5 3.5 5 5.5 5 10a5 5 0 1 1-10 0c0-2.6 1.5-4.8 3-6.5.3 1.8 1.2 2.8 2 3 0-2.5-.5-4.5 0-6.5Z"/>',
    'zap': '<path d="M13 2 4 14h7l-1 8 9-12h-7l1-8Z"/>',
    'wrench': '<path d="M14.7 6.3a4.5 4.5 0 0 0-5.9 5.9L3.5 17.5a2.1 2.1 0 0 0 3 3l5.3-5.3a4.5 4.5 0 0 0 5.9-5.9l-2.6 2.6-2.8-2.8 2.4-2.8Z"/>',
    'heart': '<path d="M12 20.5s-7.5-4.7-7.5-10.2a4.3 4.3 0 0 1 7.5-2.8 4.3 4.3 0 0 1 7.5 2.8c0 5.5-7.5 10.2-7.5 10.2Z"/>',
    'home': '<path d="m3 10.5 9-7.5 9 7.5V20a1 1 0 0 1-1 1h-5.5v-6h-5v6H4a1 1 0 0 1-1-1v-9.5Z"/>',
    'user': '<circle cx="12" cy="8" r="4.2"/><path d="M4.5 20.5a7.5 7.5 0 0 1 15 0"/>',
    'headset': '<path d="M4 13a8 8 0 0 1 16 0v5a2 2 0 0 1-2 2h-2v-6h4M4 14h4v6H6a2 2 0 0 1-2-2v-4Z"/>',
    'navigation': '<polygon points="3 11 21 3 13 21 11 13 3 11"/>',
    'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/>',
    'store': '<path d="m3 9 2.4-5h13.2L21 9v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0V9Z"/><path d="M5 14v6h14v-6"/>',
    'bag': '<path d="M6 7h12l1 13H5L6 7Z"/><path d="M9 7V5a3 3 0 0 1 6 0v2"/>',
    'phone': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2Z"/>',
    'calendar': '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',
    'check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.2 2.4 2.4 4.8-4.8"/>',
    'sparkles': '<path d="m12 3 1.8 4.6L18.5 9l-4.7 1.8L12 15.5l-1.8-4.7L5.5 9l4.7-1.4L12 3ZM19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
    'tag': '<path d="M20.6 13.4 20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8Z"/><circle cx="7" cy="7" r="1.5"/>',
    'star': '<path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2Z"/>',
    'file-text': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
    'scan': '<path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2M4 12h16"/>'
  };

  const KK_GRADIENTS = [
    'linear-gradient(135deg, #FF7A45 0%, #F53F3F 100%)',
    'linear-gradient(135deg, #22C55E 0%, #0D9488 100%)',
    'linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%)',
    'linear-gradient(135deg, #F59E0B 0%, #D97706 100%)',
    'linear-gradient(135deg, #EC4899 0%, #DB2777 100%)'
  ];

  function icon(name, size = 32, color = 'currentColor', strokeWidth = 2.1) {
    if (EXTRA_ICONS[name]) {
      return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${strokeWidth}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${EXTRA_ICONS[name]}</svg>`;
    }
    if (global.ShellKit && typeof global.ShellKit.icon === 'function') {
      return global.ShellKit.icon(name, size, color, strokeWidth);
    }
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${strokeWidth}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${EXTRA_ICONS.sparkles}</svg>`;
  }

  function starSolid(size = 24, color = '#FF8A00') {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="${color}" aria-hidden="true"><path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2Z"/></svg>`;
  }

  /* ==========================================================================
     WCAG Color Luminance & Parametric Token Engine (--bt-*)
     ========================================================================== */
  function parseColorRgb(str) {
    if (!str || typeof str !== 'string') return null;
    const s = str.trim();
    const hex3 = s.match(/^#([0-9a-f]{3})$/i);
    if (hex3) {
      const h = hex3[1];
      return [parseInt(h[0] + h[0], 16), parseInt(h[1] + h[1], 16), parseInt(h[2] + h[2], 16)];
    }
    const hex6 = s.match(/^#([0-9a-f]{6})$/i);
    if (hex6) {
      const h = hex6[1];
      return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
    }
    const rgb = s.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/i);
    if (rgb) return [Number(rgb[1]), Number(rgb[2]), Number(rgb[3])];
    return null;
  }

  function relLuminance(rgb) {
    if (!rgb) return 0.2;
    const lin = rgb.map(v => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function contrastInk(colorStr) {
    const rgb = parseColorRgb(colorStr);
    if (!rgb) return '#FFFFFF';
    return relLuminance(rgb) > 0.44 ? '#141414' : '#FFFFFF';
  }

  function applyTokens(tokens = {}, targetEl) {
    if (!tokens || typeof tokens !== 'object') return;
    const el = targetEl || document.documentElement;
    const st = el.style;

    if (tokens.primary) {
      st.setProperty('--bt-primary', tokens.primary);
      st.setProperty('--bt-primary-deep', tokens.primaryDeep || tokens.primary);
      const fg = tokens.primaryFg || contrastInk(tokens.primary);
      st.setProperty('--bt-primary-fg', fg);
      st.setProperty('--bt-cta-bg', tokens.ctaBg || tokens.primary);
      st.setProperty('--bt-cta-fg', tokens.ctaFg || fg);
      st.setProperty('--bt-price', tokens.price || tokens.primary);
      st.setProperty('--bt-tag-fg', tokens.tagFg || tokens.primary);
    }
    if (tokens.primarySoft) {
      st.setProperty('--bt-primary-soft', tokens.primarySoft);
      st.setProperty('--bt-tag-bg', tokens.primarySoft);
    }
    if (tokens.accent) {
      st.setProperty('--bt-accent', tokens.accent);
      st.setProperty('--bt-badge-bg', tokens.badgeBg || tokens.accent);
      st.setProperty('--bt-badge-fg', tokens.badgeFg || contrastInk(tokens.accent));
    }
    if (tokens.bg) st.setProperty('--bt-bg', tokens.bg);
    if (tokens.cardBg) st.setProperty('--bt-card-bg', tokens.cardBg);
    if (tokens.ink) st.setProperty('--bt-ink', tokens.ink);
    if (tokens.muted) st.setProperty('--bt-muted', tokens.muted);
    if (tokens.border) {
      st.setProperty('--bt-border', tokens.border);
      st.setProperty('--bt-tag-border', tokens.tagBorder || tokens.border);
    }
  }

  function setSkin(skin, radius, genre, customTokens) {
    const root = document.documentElement;
    if (!root.dataset.device) root.dataset.device = 'mobile';
    if (skin) root.dataset.skin = skin;
    if (radius) root.dataset.radius = radius;
    if (genre) root.dataset.genre = genre;
    if (customTokens) applyTokens(customTokens, root);
  }

  function studioPlaceholderSvg(label, idx = 0) {
    const palettes = [
      ['#FFF1F2', '#FFE4E6', '#E11D48'],
      ['#EFF6FF', '#DBEAFE', '#1D4ED8'],
      ['#ECFDF5', '#D1FAE5', '#059669'],
      ['#FEF3C7', '#FDE68A', '#B45309'],
      ['#F3F4F6', '#E5E7EB', '#18181B']
    ];
    const p = palettes[idx % palettes.length];
    const safeTitle = String(label || '甄选项目').slice(0, 6);
    return `<svg viewBox="0 0 240 240" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <defs>
        <linearGradient id="lg-st-${idx}" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="${p[0]}"/>
          <stop offset="100%" stop-color="${p[1]}"/>
        </linearGradient>
      </defs>
      <rect width="240" height="240" fill="url(#lg-st-${idx})"/>
      <circle cx="120" cy="104" r="56" fill="#FFFFFF" opacity="0.88"/>
      <circle cx="120" cy="104" r="34" fill="${p[2]}" opacity="0.16"/>
      <text x="120" y="196" text-anchor="middle" fill="${p[2]}" font-size="24" font-weight="700" font-family="PingFang SC,Microsoft YaHei,sans-serif">${safeTitle}</text>
    </svg>`;
  }

  function renderMedia(item, idx = 0) {
    if (!item) return studioPlaceholderSvg('门店实拍', idx);
    if (typeof item === 'string') return `<img src="${item}" alt="">`;
    const svg = item.thumbSvg || item.svg;
    if (svg) return svg;
    const src = item.image || item.photo || item.banner || item.avatar || item.img;
    if (src) return `<img src="${src}" alt="${item.alt || item.title || item.name || ''}">`;
    return studioPlaceholderSvg(item.title || item.name || '甄选项目', idx);
  }

  function formatMoney(n) {
    if (typeof n === 'string') {
      const cleaned = n.replace(/[¥￥,\s]/g, '');
      if (cleaned && !isNaN(Number(cleaned))) return Number(cleaned).toFixed(2);
      return cleaned || '0.00';
    }
    return Number(n || 0).toFixed(2);
  }

  function priceDisplay(n) {
    const val = Number(n || 0);
    if (Math.abs(val - Math.round(val)) < 0.001) return String(Math.round(val));
    return val.toFixed(1).replace(/\.0$/, '');
  }

  /* ==========================================================================
     Top Chrome: iOS / Android / Cropped + Dark/Immersive Awareness
     ========================================================================== */
  function renderChrome(opts = {}) {
    const title = opts.navTitle || opts.title || '门店预约与点单';
    const time = opts.statusTime || opts.time || '10:24';
    const os = opts.statusOS || opts.os || 'ios';
    const skin = opts.skin || document.documentElement.dataset.skin || 'tdesign-blue';
    const genre = opts.genre || document.documentElement.dataset.genre || 'commercial';
    const isImmersive = opts.immersive === true || opts.headerType === 'immersive-search-header';
    const isDarkGenre = genre === 'dark-lounge' || (opts.customTokens && opts.customTokens.bg && relLuminance(parseColorRgb(opts.customTokens.bg)) < 0.18);

    let bg = opts.bg || (isDarkGenre ? (opts.customTokens && opts.customTokens.bg) || '#121418' : '#FFFFFF');
    let fg = opts.textColor || (isDarkGenre ? '#F4F6F9' : '#111111');
    let capTheme = opts.capsuleTheme || (isDarkGenre ? 'dark' : 'light');
    let borderBottom = opts.borderBottom !== undefined ? opts.borderBottom : !isImmersive;

    if (isImmersive && !opts.bg) {
      bg = 'var(--lego-primary)';
      const pFg = (opts.customTokens && tokensPrimaryFg(opts.customTokens)) || (skin === 'meituan-amber' ? '#18181B' : '#FFFFFF');
      fg = pFg;
      capTheme = pFg === '#FFFFFF' ? 'dark' : 'light';
    }

    if (global.PhoneBars) {
      let barHtml = '';
      if (os === 'cropped') {
        barHtml = '';
      } else if (os === 'android') {
        barHtml = global.PhoneBars.renderAndroidBar({
          time,
          theme: capTheme,
          bg,
          color: fg,
          battery: opts.battery || 86,
          layout: opts.androidLayout || 'full',
          showAvatar: false
        });
      } else {
        barHtml = global.PhoneBars.renderIOSBar({
          time,
          theme: capTheme,
          bg,
          textColor: fg,
          battery: opts.battery || 88
        });
      }
      const capHtml = global.PhoneBars.renderWeChatCapsule({
        title,
        bg,
        textColor: fg,
        theme: capTheme,
        showBack: opts.showBack !== false,
        borderBottom
      });
      return `<div class="lego-chrome">${barHtml}${capHtml}</div>`;
    }

    if (global.ShellKit && typeof global.ShellKit.renderWeChatHeader === 'function') {
      return `<div class="lego-chrome">${global.ShellKit.renderWeChatHeader({
        title,
        bg,
        textColor: fg,
        time,
        capsuleTheme: capTheme,
        showStatusBar: os !== 'cropped',
        showBack: opts.showBack !== false
      })}</div>`;
    }

    return `<div class="lego-chrome" style="background:${bg};color:${fg};padding:28px 36px;font-size:34px;font-weight:700;">${title}</div>`;
  }

  function tokensPrimaryFg(tokens) {
    if (!tokens || !tokens.primary) return null;
    return tokens.primaryFg || contrastInk(tokens.primary);
  }

  /* ==========================================================================
     AXIS 3: 5 Pluggable Header Renderers
     ========================================================================== */
  function renderHeader(type, rawData = {}) {
    const d = rawData || {};
    const storeName = d.storeHtml || d.storeName || d.title || '<span data-mosaic>云栖</span>邻里生活馆';

    switch (type) {
      case 'hero-banner-float': {
        const liveText = d.liveBadge || d.liveText || '营业中 · 现做直发';
        const albumText = d.albumText || '实拍 1/6';
        const rating = d.rating || '4.9';
        const reviews = d.reviews || '680+条评价';
        const promoTag = d.promoTag || d.badge || '同城品质甄选';
        const hours = d.hours || '09:00-21:30';
        const distance = d.distance || '距您 360m';
        const bannerMedia = renderMedia({ image: d.banner || d.bannerUrl || d.image || d.photo, thumbSvg: d.bannerSvg, title: '门店实景' }, 0);

        return `
          <section class="lego-hdr-hero" data-lego-header="hero-banner-float">
            <div class="lego-hdr-hero__media">
              ${bannerMedia}
              <div class="lego-hdr-hero__live">
                <span class="lego-live-dot"></span>
                <span>${liveText}</span>
              </div>
              <div class="lego-hdr-hero__album">
                ${icon('camera', 22, '#FFFFFF', 2)}
                <span>${albumText}</span>
              </div>
            </div>
            <div class="lego-hdr-hero__card">
              <div class="lego-hdr-hero__info">
                <h1 class="lego-store-title">${storeName}</h1>
                <div class="lego-hdr-hero__rating-row">
                  <span class="lego-stars-badge">${starSolid(24)}<span class="lego-num">${rating}</span></span>
                  <span class="lego-meta-text">${reviews}</span>
                  <span class="lego-promo-chip">${promoTag}</span>
                </div>
                <div class="lego-hdr-hero__hours">
                  <span class="lego-open-pill">${d.openLabel || '营业中'}</span>
                  <span>${hours} · ${distance}</span>
                </div>
              </div>
              <div class="lego-hdr-hero__actions">
                <button type="button" class="lego-circle-action" data-lego-toast="正在呼叫门店前台电话">
                  ${icon('phone', 28, 'currentColor', 2.1)}
                  <span>电话</span>
                </button>
                <button type="button" class="lego-circle-action" data-lego-toast="已打开门店导航路线">
                  ${icon('navigation', 26, 'currentColor', 2.1)}
                  <span>导航</span>
                </button>
              </div>
            </div>
          </section>`;
      }

      case 'compact-fulfillment-switch': {
        const modes = Array.isArray(d.modes) && d.modes.length >= 2 ? d.modes : ['到店自取', '同城配送'];
        const activeMode = d.activeMode || 0;
        const distance = d.distance || '距您 420m · 到店免排队';
        const notice = d.notice || d.announcement || '今日预约通道已开启 · 错峰下单立享会员减免';
        const noticeRight = d.noticeTag || '领券立减';
        const emblemIcon = d.emblemIcon || 'store';

        return `
          <section class="lego-hdr-fulfill" data-lego-header="compact-fulfillment-switch">
            <div class="lego-hdr-fulfill__top">
              <div class="lego-hdr-fulfill__left">
                <div class="lego-brand-emblem">${icon(emblemIcon, 36, 'currentColor', 2.2)}</div>
                <div style="min-width:0;">
                  <h1 class="lego-store-title">${storeName}</h1>
                  <div class="lego-hdr-fulfill__sub">
                    <span class="lego-open-pill">${d.openLabel || '营业中'}</span>
                    <span>${distance}</span>
                  </div>
                </div>
              </div>
              <div class="lego-fulfill-toggle" role="tablist">
                ${modes.map((m, idx) => `
                  <button type="button" class="lego-fulfill-opt ${idx === activeMode ? 'is-active' : ''}" data-lego-fulfill="${idx}">${m}</button>
                `).join('')}
              </div>
            </div>
            <div class="lego-hdr-fulfill__notice">
              <span style="display:inline-flex;align-items:center;gap:10px;min-width:0;">
                ${icon('megaphone', 24, 'currentColor', 2.2)}
                <span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${notice}</span>
              </span>
              <span style="flex-shrink:0;">${noticeRight} &gt;</span>
            </div>
          </section>`;
      }

      case 'immersive-search-header': {
        const distLine = d.subtitle || d.distance || '营业中 08:30-21:30 · 距您 280m · 30分钟送达';
        const placeholder = d.placeholder || '搜店内热销款 / 套餐规格';
        const hotWords = Array.isArray(d.hotKeywords) && d.hotKeywords.length ? d.hotKeywords : ['店长招牌', '双人套餐', '当日现做', '会员特惠'];
        const rightBadge = d.rightBadge || '收藏领券';

        return `
          <section class="lego-hdr-search" data-lego-header="immersive-search-header">
            <div class="lego-hdr-search__store">
              <div class="lego-hdr-search__store-main">
                <div style="width:68px;height:68px;border-radius:16px;background:rgba(255,255,255,0.20);display:grid;place-items:center;flex-shrink:0;">
                  ${icon(d.emblemIcon || 'store', 34, 'currentColor', 2.2)}
                </div>
                <div style="min-width:0;">
                  <h1 class="lego-hdr-search__title">${storeName}</h1>
                  <div class="lego-hdr-search__dist">${distLine}</div>
                </div>
              </div>
              <button type="button" class="lego-hot-chip" style="padding:8px 20px;font-weight:700;" data-lego-toast="已领取门店专享优惠券">${rightBadge}</button>
            </div>
            <div class="lego-hdr-search__bar">
              ${icon('search', 28, '#9CA3AF', 2.2)}
              <input type="text" placeholder="${placeholder}" aria-label="店内搜索">
              <button type="button" class="lego-hdr-search__btn" data-lego-toast="正在筛选店内现货">搜索</button>
            </div>
            <div class="lego-hdr-search__hot">
              <span style="font-size:22px;opacity:0.90;font-weight:600;flex-shrink:0;">热搜：</span>
              ${hotWords.map(w => `<button type="button" class="lego-hot-chip" data-lego-toast="已筛选：${w}">${w}</button>`).join('')}
            </div>
          </section>`;
      }

      case 'community-service-card': {
        const hours = d.hours || '营业中 09:30-21:00 · 距您 310m';
        const vipBadge = d.vipBadge || d.badge || '认证品牌店';
        const subNote = d.subNote || '支持到店核销 · 全程透明服务';
        const trust = Array.isArray(d.trustBadges) && d.trustBadges.length === 3
          ? d.trustBadges
          : ['明码标价', '到店免等', '售后质保'];
        const avatarHtml = (d.avatar || d.avatarUrl || d.image)
          ? `<img src="${d.avatar || d.avatarUrl || d.image}" alt="">`
          : icon(d.emblemIcon || 'paw', 46, 'var(--lego-primary)', 2.2);

        return `
          <section class="lego-hdr-community" data-lego-header="community-service-card">
            <div class="lego-hdr-community__main">
              <div class="lego-hdr-community__avatar">${avatarHtml}</div>
              <div class="lego-hdr-community__body">
                <div class="lego-hdr-community__title-row">
                  <h1 class="lego-store-title">${storeName}</h1>
                  <span class="lego-vip-badge">${vipBadge}</span>
                </div>
                <div class="lego-hdr-community__hours">
                  <span class="lego-live-dot"></span>
                  <span>${hours}</span>
                </div>
                <div style="margin-top:6px;font-size:22px;color:var(--lego-text-muted);">${subNote}</div>
              </div>
            </div>
            <div class="lego-hdr-community__trust">
              ${trust.map(t => `
                <div class="lego-trust-item">
                  ${icon('shield', 23, 'var(--lego-primary)', 2.2)}
                  <span>${t}</span>
                </div>
              `).join('')}
            </div>
          </section>`;
      }

      case 'manager-kpi-strip': {
        const shiftText = d.shiftText || '店长值班 · 实时同步';
        const kpis = Array.isArray(d.kpis) && d.kpis.length
          ? d.kpis
          : [
              { label: '今日实收 (元)', value: '¥4,860.00' },
              { label: '今日已接单', value: '38 单' },
              { label: '工位负荷率', value: '82%' }
            ];

        return `
          <section class="lego-hdr-kpi" data-lego-header="manager-kpi-strip">
            <div class="lego-hdr-kpi__top">
              <div class="lego-hdr-kpi__store">
                ${icon(d.emblemIcon || 'store', 32, 'currentColor', 2.2)}
                <span>${storeName}</span>
              </div>
              <span class="lego-hdr-kpi__shift">
                <span class="lego-live-dot"></span>
                <span>${shiftText}</span>
              </span>
            </div>
            <div class="lego-hdr-kpi__grid">
              ${kpis.slice(0, 3).map(k => `
                <div class="lego-kpi-cell">
                  <div class="lego-kpi-label">${k.label}</div>
                  <div class="lego-kpi-val">${k.value}</div>
                </div>
              `).join('')}
            </div>
          </section>`;
      }

      default:
        return renderHeader('compact-fulfillment-switch', d);
    }
  }

  /* ==========================================================================
     AXIS 4: 5 Pluggable Navigation / Filter Renderers
     ========================================================================== */
  function normalizeNavItems(rawItems, fallbackList) {
    const src = Array.isArray(rawItems) && rawItems.length ? rawItems : fallbackList;
    const hasActive = src.some(it => typeof it === 'object' && it && it.active);
    return src.map((it, idx) => {
      if (typeof it === 'string') {
        return { id: `cat-${idx}`, label: it, active: !hasActive && idx === 0 };
      }
      return {
        id: it.id || it.cat || `cat-${idx}`,
        label: it.label || it.title || it.name || `分类${idx + 1}`,
        icon: it.icon || 'sparkles',
        badge: it.badge || '',
        bg: it.bg || KK_GRADIENTS[idx % KK_GRADIENTS.length],
        active: it.active !== undefined ? Boolean(it.active) : (!hasActive && idx === 0)
      };
    });
  }

  function renderNav(type, rawItems, opts = {}) {
    switch (type) {
      case 'left-sidebar-rail': {
        const items = normalizeNavItems(rawItems, ['店长推荐', '人气热销', '超值套餐', '单品加购', '当季新品', '会员专享']);
        return `
          <aside class="lego-nav-sidebar" data-lego-nav="left-sidebar-rail">
            ${items.map(it => `
              <button type="button" class="lego-sidebar-item ${it.active ? 'is-active' : ''}" data-lego-cat="${it.id}" data-lego-label="${it.label}">
                <span class="lego-sidebar-bar"></span>
                <span>${it.label}</span>
                ${it.badge ? `<span class="lego-sidebar-badge">${it.badge}</span>` : ''}
              </button>
            `).join('')}
          </aside>`;
      }

      case 'capsule-scroll-pills': {
        const items = normalizeNavItems(rawItems, ['招牌必点', '当日鲜做', '双人欢享', '礼盒定制', '同城闪送']);
        return `
          <nav class="lego-nav-pills" data-lego-nav="capsule-scroll-pills">
            ${items.map(it => `
              <button type="button" class="lego-pill-btn ${it.active ? 'is-active' : ''}" data-lego-cat="${it.id}" data-lego-label="${it.label}">
                <span>${it.label}</span>
                ${it.badge ? `<span>(${it.badge})</span>` : ''}
              </button>
            `).join('')}
          </nav>`;
      }

      case 'indicator-bold-tabs': {
        const items = normalizeNavItems(rawItems, ['精选服务', '人气套餐', '顾客晒单', '门店档案']);
        return `
          <nav class="lego-nav-tabs" data-lego-nav="indicator-bold-tabs">
            ${items.map(it => `
              <button type="button" class="lego-tab-btn ${it.active ? 'is-active' : ''}" data-lego-cat="${it.id}" data-lego-label="${it.label}">
                <span>${it.label}</span>
                ${it.badge ? `<span class="lego-mini-tag">${it.badge}</span>` : ''}
              </button>
            `).join('')}
          </nav>`;
      }

      case 'segmented-control': {
        const items = normalizeNavItems(rawItems, ['分时预约', '超值套餐', '技师排班']).slice(0, 4);
        return `
          <div class="lego-nav-segmented-wrap" data-lego-nav="segmented-control">
            <div class="lego-nav-segmented" role="tablist">
              ${items.map(it => `
                <button type="button" class="lego-seg-btn ${it.active ? 'is-active' : ''}" data-lego-cat="${it.id}" data-lego-label="${it.label}">
                  <span>${it.label}</span>
                </button>
              `).join('')}
            </div>
          </div>`;
      }

      case 'kingkong-5grid': {
        const items = normalizeNavItems(rawItems, [
          { label: '招牌精选', icon: 'sparkles', badge: '热销' },
          { label: '全套护理', icon: 'droplet' },
          { label: '造型定制', icon: 'scissors' },
          { label: '会员次卡', icon: 'crown', badge: '立减' },
          { label: '同城急送', icon: 'bag' }
        ]).slice(0, 5);
        const cols = Math.max(4, Math.min(5, items.length));
        return `
          <nav class="lego-nav-kingkong" style="--kk-cols:${cols};" data-lego-nav="kingkong-5grid">
            ${items.map((it, idx) => `
              <button type="button" class="lego-kk-item ${it.active ? 'is-active' : ''}" data-lego-cat="${it.id}" data-lego-label="${it.label}">
                ${it.badge ? `<span class="lego-kk-badge">${it.badge}</span>` : ''}
                <span class="lego-kk-icon-box" style="background:${it.bg || KK_GRADIENTS[idx % KK_GRADIENTS.length]};">
                  ${icon(it.icon || 'sparkles', 44, '#FFFFFF', 2.2)}
                </span>
                <span class="lego-kk-label">${it.label}</span>
              </button>
            `).join('')}
          </nav>`;
      }

      default:
        return renderNav('capsule-scroll-pills', rawItems, opts);
    }
  }

  /* ==========================================================================
     AXIS 5: 6 Core Business Body Renderers + Card Micro-Variants
     ========================================================================== */
  function renderSkuActionHtml(item, ctaStyle = 'stepper') {
    if (item.soldOut) {
      return `<span class="lego-soldout-pill">今日已售罄</span>`;
    }
    const qty = Number(item.qty || 0);
    const id = item.id || item.title;
    const label = item.ctaText || '选规格';

    if (ctaStyle === 'pill-text') {
      return `
        <div class="lego-stepper" data-sku-id="${id}">
          ${qty > 0 ? `<button type="button" class="lego-step-btn lego-step-btn--minus lego-step-btn--circle" data-step-delta="-1" data-sku-id="${id}" aria-label="减少">−</button>` : ''}
          <button type="button" class="lego-cta-pill" data-step-delta="1" data-sku-id="${id}">
            <span>${qty > 0 ? '已选' : label}</span>
            ${qty > 0 ? `<span class="lego-cta-pill__badge">${qty}</span>` : ''}
          </button>
        </div>`;
    }

    if (ctaStyle === 'outline-btn') {
      return `
        <div class="lego-stepper" data-sku-id="${id}">
          ${qty > 0 ? `<button type="button" class="lego-step-btn lego-step-btn--minus" data-step-delta="-1" data-sku-id="${id}" aria-label="减少">−</button>` : ''}
          <button type="button" class="lego-cta-outline" data-step-delta="1" data-sku-id="${id}">
            <span>${qty > 0 ? `已加 ×${qty}` : '+ 加购'}</span>
          </button>
        </div>`;
    }

    const circleCls = ctaStyle === 'plus-circle' ? 'lego-step-btn--circle' : '';
    if (qty > 0) {
      return `
        <div class="lego-stepper" data-sku-id="${id}">
          <button type="button" class="lego-step-btn lego-step-btn--minus ${circleCls}" data-step-delta="-1" data-sku-id="${id}" aria-label="减少">−</button>
          <span class="lego-step-qty">${qty}</span>
          <button type="button" class="lego-step-btn lego-step-btn--plus ${circleCls}" data-step-delta="1" data-sku-id="${id}" aria-label="增加">+</button>
        </div>`;
    }
    return `
      <div class="lego-stepper" data-sku-id="${id}">
        <button type="button" class="lego-step-btn lego-step-btn--plus ${circleCls}" data-step-delta="1" data-sku-id="${id}" aria-label="加入">+</button>
      </div>`;
  }

  function renderBody(type, rawData = {}) {
    const d = Array.isArray(rawData) ? { items: rawData } : (rawData || {});
    const cv = d.cardVariant || {};
    const imgPos = cv.imgPos || d.imgPos || 'left';
    const ctaStyle = cv.ctaStyle || d.ctaStyle || 'stepper';

    switch (type) {
      case 'sku-list-stepper': {
        const items = Array.isArray(d.items) && d.items.length ? d.items : [];
        const secTitle = d.sectionTitle || `门店招牌热销 (${items.length})`;
        const secHint = d.sectionHint || '品质保障 · 现点现配';
        const posClass = imgPos === 'right'
          ? 'lego-sku-row--img-right'
          : imgPos === 'top'
            ? 'lego-sku-row--img-top'
            : imgPos === 'circle'
              ? 'lego-sku-row--img-circle'
              : '';
        const hideImg = imgPos === 'compact-none';

        return `
          <div data-lego-body="sku-list-stepper" data-cta-style="${ctaStyle}">
            <div class="lego-sec-bar">
              <div class="lego-sec-title">${icon('tag', 25, 'var(--lego-primary)', 2.2)}<span>${secTitle}</span></div>
              <span class="lego-sec-hint">${secHint}</span>
            </div>
            <div class="lego-sku-list">
              ${items.map((it, idx) => {
                const tags = Array.isArray(it.tags) ? it.tags : (it.tag ? [it.tag] : []);
                return `
                  <article class="lego-sku-row ${posClass}" data-item-cat="${it.cat || 'all'}" data-sku-card="${it.id || idx}" data-price="${it.price || 0}" data-qty="${it.qty || 0}" data-cta-text="${it.ctaText || '选规格'}">
                    ${hideImg ? '' : `
                      <div class="lego-sku-thumb">
                        ${it.ribbon ? `<span class="lego-corner-ribbon">${it.ribbon}</span>` : ''}
                        ${renderMedia(it, idx)}
                        ${it.soldOut ? `<div class="lego-soldout-mask">今日已售罄</div>` : ''}
                      </div>`}
                    <div class="lego-sku-main">
                      <div>
                        <h3 class="lego-sku-name">${it.title || it.name}</h3>
                        ${it.desc ? `<div class="lego-sku-desc">${it.desc}</div>` : ''}
                        <div class="lego-sku-tags">
                          ${tags.map(t => `<span class="lego-mini-tag">${t}</span>`).join('')}
                          ${it.sales ? `<span class="lego-sales-text">${it.sales}</span>` : ''}
                        </div>
                      </div>
                      <div class="lego-sku-foot">
                        <div class="lego-price-box">
                          <span class="lego-price-yen">¥</span>
                          <span class="lego-price-num">${priceDisplay(it.price)}</span>
                          ${it.unit ? `<span class="lego-price-unit">/${it.unit}</span>` : ''}
                          ${it.origPrice ? `<span class="lego-price-orig">¥${priceDisplay(it.origPrice)}</span>` : ''}
                        </div>
                        <div class="lego-stepper-slot" data-stepper-for="${it.id || idx}">
                          ${renderSkuActionHtml({ ...it, id: it.id || idx }, ctaStyle)}
                        </div>
                      </div>
                    </div>
                  </article>`;
              }).join('')}
            </div>
          </div>`;
      }

      case 'sku-2col-grid': {
        const items = Array.isArray(d.items) && d.items.length ? d.items : [];
        const secTitle = d.sectionTitle || `主理人甄选项目 (${items.length})`;
        const secHint = d.sectionHint || '明码标价 · 严选耗材';
        const gridCta = cv.ctaStyle || d.ctaStyle || 'stepper';

        return `
          <div data-lego-body="sku-2col-grid" data-cta-style="${gridCta}">
            <div class="lego-sec-bar">
              <div class="lego-sec-title">${icon('sparkles', 25, 'var(--lego-primary)', 2.2)}<span>${secTitle}</span></div>
              <span class="lego-sec-hint">${secHint}</span>
            </div>
            <div class="lego-sku-grid">
              ${items.map((it, idx) => {
                const tags = Array.isArray(it.tags) ? it.tags : (it.tag ? [it.tag] : []);
                return `
                  <article class="lego-grid-card" data-item-cat="${it.cat || 'all'}" data-sku-card="${it.id || idx}" data-price="${it.price || 0}" data-qty="${it.qty || 0}" data-cta-text="${it.ctaText || '选规格'}">
                    <div class="lego-grid-card__photo">
                      ${it.ribbon ? `<span class="lego-corner-ribbon">${it.ribbon}</span>` : ''}
                      ${renderMedia(it, idx)}
                      ${it.sales ? `<span class="lego-grid-card__sales">${it.sales}</span>` : ''}
                    </div>
                    <div class="lego-grid-card__body">
                      <div>
                        <h3 class="lego-grid-card__title">${it.title || it.name}</h3>
                        ${it.desc ? `<div class="lego-grid-card__sub">${it.desc}</div>` : ''}
                        <div class="lego-grid-card__tags">
                          ${tags.map(t => `<span class="lego-mini-tag">${t}</span>`).join('')}
                        </div>
                      </div>
                      <div class="lego-grid-card__foot">
                        <div class="lego-price-box">
                          <span class="lego-price-yen">¥</span>
                          <span class="lego-price-num">${priceDisplay(it.price)}</span>
                          ${it.origPrice ? `<span class="lego-price-orig">¥${priceDisplay(it.origPrice)}</span>` : ''}
                        </div>
                        <div class="lego-stepper-slot" data-stepper-for="${it.id || idx}">
                          ${renderSkuActionHtml({ ...it, id: it.id || idx }, gridCta)}
                        </div>
                      </div>
                    </div>
                  </article>`;
              }).join('')}
            </div>
          </div>`;
      }

      case 'booking-slot-matrix': {
        const staffTitle = d.staffTitle || '选择主理技师与包厢工位';
        const staffPromo = d.staffPromo || '闲时锁位立减 ¥15';
        const slotTitle = d.slotTitle || '选择到店时段';
        const slotHint = d.slotHint || '可约 · 闲时优惠 · 已约满';
        const fullLabel = d.fullLabel || '已约满';
        const staff = Array.isArray(d.staff) && d.staff.length ? d.staff : [];
        const days = Array.isArray(d.days) && d.days.length ? d.days : [
          { wk: '今天', dt: '11/18', tag: '闲时惠', active: true },
          { wk: '明天', dt: '11/19', tag: '闲时惠' },
          { wk: '周四', dt: '11/20', tag: '可约' },
          { wk: '周五', dt: '11/21', tag: '余4位' },
          { wk: '周六', dt: '11/22', tag: '紧张' },
          { wk: '周日', dt: '11/23', tag: '紧张' },
          { wk: '周一', dt: '11/24', tag: '可约' }
        ];
        const slots = Array.isArray(d.slots) && d.slots.length ? d.slots : [
          { time: '09:30', status: 'full', label: fullLabel },
          { time: '10:30', status: 'open', label: '可约' },
          { time: '11:30', status: 'full', label: fullLabel },
          { time: '13:30', status: 'open', label: '已选时段', promo: '闲时优惠', active: true },
          { time: '14:30', status: 'open', label: '可约', promo: '闲时优惠' },
          { time: '15:30', status: 'open', label: '可约', promo: '闲时优惠' },
          { time: '16:30', status: 'open', label: '余2位' },
          { time: '17:30', status: 'open', label: '余1位' },
          { time: '18:30', status: 'full', label: fullLabel },
          { time: '19:30', status: 'full', label: fullLabel },
          { time: '20:00', status: 'open', label: '可约' },
          { time: '20:30', status: 'open', label: '可约' }
        ];

        return `
          <div class="lego-booking-wrap" data-lego-body="booking-slot-matrix" data-promo-deduct="${d.promoDeduct !== undefined ? d.promoDeduct : 15}">
            <section class="lego-panel-card">
              <div class="lego-panel-head">
                <div class="lego-sec-title">${icon(d.staffIcon || 'user', 25, 'var(--lego-primary)', 2.2)}<span>${staffTitle}</span></div>
                <span class="lego-promo-chip">${staffPromo}</span>
              </div>
              <div class="lego-staff-grid">
                ${staff.map((st, idx) => `
                  <button type="button" class="lego-staff-card ${st.active || idx === 0 ? 'is-active' : ''}" data-lego-staff="${st.name}" data-staff-price="${st.price || 68}">
                    <div class="lego-staff-avatar">${renderMedia(st, idx)}</div>
                    <div style="min-width:0;">
                      <div class="lego-staff-name">
                        <span>${st.name}</span>
                        ${st.role ? `<span class="lego-staff-role">${st.role}</span>` : ''}
                      </div>
                      <div class="lego-staff-meta">${st.service || '标准精护'} ¥${priceDisplay(st.price || 68)}${st.unit ? `/${st.unit}` : ''}</div>
                      <div class="lego-staff-quota">${st.quota || '今日余 3 位'}</div>
                    </div>
                  </button>
                `).join('')}
              </div>
            </section>

            <section class="lego-panel-card">
              <div class="lego-panel-head">
                <div class="lego-sec-title">${icon('clock', 25, 'var(--lego-primary)', 2.2)}<span>${slotTitle}</span></div>
                <span class="lego-sec-hint">${slotHint}</span>
              </div>
              <div class="lego-day-strip">
                ${days.map((dy, idx) => `
                  <button type="button" class="lego-day-item ${dy.active || idx === 0 ? 'is-active' : ''}" data-lego-day="${dy.dt}">
                    <span class="lego-day-wk">${dy.wk}</span>
                    <span class="lego-day-dt">${dy.dt}</span>
                    <span class="lego-day-tag">${dy.tag}</span>
                  </button>
                `).join('')}
              </div>
              <div class="lego-slot-grid">
                ${slots.slice(0, 12).map(sl => {
                  const isFull = sl.status === 'full';
                  return `
                    <button type="button" class="lego-slot-cell ${isFull ? 'is-full' : ''} ${sl.active ? 'is-active' : ''}" ${isFull ? 'disabled' : ''} data-lego-slot="${sl.time}" data-slot-promo="${sl.promo ? '1' : '0'}">
                      ${sl.promo ? `<span class="lego-slot-corner">${sl.promo}</span>` : ''}
                      <span class="lego-slot-time">${sl.time}</span>
                      <span class="lego-slot-state">${isFull ? (sl.label || fullLabel) : (sl.active ? '已选时段' : (sl.label || '可约'))}</span>
                    </button>`;
                }).join('')}
              </div>
            </section>
          </div>`;
      }

      case 'workorder-capacity-feed': {
        const cap = d.capacity || {
          title: '今日工位排单负荷 85%（已排 11 单 / 上限 13 单）',
          sub: '主理周师傅 · 标准精护工位 · 剩余可接 2 单',
          filled: 10
        };
        const tickets = Array.isArray(d.tickets || d.records || d.items) ? (d.tickets || d.records || d.items) : [];
        const totalSegs = 12;
        const filledSegs = Math.min(totalSegs, Number(cap.filled || 10));

        return `
          <div class="lego-wo-wrap" data-lego-body="workorder-capacity-feed">
            <section class="lego-cap-card">
              <div class="lego-cap-top">
                <div>
                  <div style="font-size:27px;font-weight:800;color:var(--lego-text);">${cap.title}</div>
                  <div style="margin-top:6px;font-size:22px;color:var(--lego-text-sub);">${cap.sub}</div>
                </div>
                <span class="lego-promo-chip">余量 ${Math.max(1, totalSegs - filledSegs)} 单</span>
              </div>
              <div class="lego-cap-segments">
                ${Array.from({ length: totalSegs }).map((_, i) => `
                  <span class="lego-cap-seg ${i < filledSegs ? (i >= filledSegs - 2 ? 'is-warn' : 'is-filled') : ''}"></span>
                `).join('')}
              </div>
            </section>
            ${tickets.map((tk, idx) => `
              <article class="lego-ticket-card">
                <div class="lego-ticket-stub">
                  <span style="font-size:20px;opacity:0.88;">工单号</span>
                  <span class="lego-ticket-no">${tk.code || `#A0${38 + idx}`}</span>
                  <span class="lego-ticket-bay">${tk.bay || `${idx + 1}号工位`}</span>
                </div>
                <div class="lego-ticket-body">
                  <div class="lego-ticket-cust">
                    <span class="lego-mini-tag">${tk.status || '作业中'}</span>
                    <span>${tk.customer || (tk.user ? `${tk.user} ${tk.phone || ''}` : '王女士 139****4821')}</span>
                  </div>
                  <div class="lego-ticket-item">${tk.title || tk.name}</div>
                  <div class="lego-ticket-eta">${tk.eta || tk.desc || tk.time || '预计 18:00 完工可取'}</div>
                </div>
                <div class="lego-ticket-side">
                  <span class="lego-price-num" style="font-size:30px;">¥${formatMoney(tk.price !== undefined ? tk.price : (tk.amount || 88)).replace(/\.00$/, '')}</span>
                  <button type="button" class="lego-ticket-btn" data-lego-toast="已发送微信服务通知提醒顾客">${tk.actionLabel || '通知取件'}</button>
                </div>
              </article>
            `).join('')}
          </div>`;
      }

      case 'ledger-timeline-rows': {
        const rows = Array.isArray(d.rows || d.records || d.items) ? (d.rows || d.records || d.items) : [];
        const secTitle = d.sectionTitle || `今日实时过磅与收银台账 (${rows.length})`;
        const secHint = d.sectionHint || '语音记账已开启';

        return `
          <div data-lego-body="ledger-timeline-rows">
            <div class="lego-sec-bar">
              <div class="lego-sec-title">${icon('file-text', 25, 'var(--lego-primary)', 2.2)}<span>${secTitle}</span></div>
              <span class="lego-sec-hint">${secHint}</span>
            </div>
            <div class="lego-ledger-wrap">
              ${rows.map((r, idx) => {
                const isDone = r.status ? (r.status === '已完成' || r.status === '已结清') : (r.settled !== false);
                return `
                  <article class="lego-ledger-row">
                    <div class="lego-ledger-avatar">${renderMedia(r, idx)}</div>
                    <div class="lego-ledger-main">
                      <div class="lego-ledger-person">
                        <span>${r.name || r.user || '周建国'}</span>
                        ${r.tag ? `<span class="lego-mini-tag">${r.tag}</span>` : ''}
                      </div>
                      <div class="lego-ledger-formula">${r.formula || r.detail || r.title || r.desc || '门店实收流水'}</div>
                      <div class="lego-ledger-note">${r.note || (r.phone ? `${r.time || '10:12'} · ${r.phone}` : (r.time || '刚刚入账'))}</div>
                    </div>
                    <div class="lego-ledger-right">
                      <div class="lego-ledger-amt">¥${formatMoney(r.amount !== undefined ? r.amount : r.price)}</div>
                      <button type="button" class="lego-status-pill ${isDone ? 'lego-status-pill--done' : 'lego-status-pill--pending'}" data-lego-settle="${idx}">
                        ${isDone ? '已结清' : '待打款'}
                      </button>
                    </div>
                  </article>`;
              }).join('')}
            </div>
          </div>`;
      }

      case 'package-tier-cards': {
        const pkgs = Array.isArray(d.packages || d.items) ? (d.packages || d.items) : [];
        const secTitle = d.sectionTitle || `门店高人气组合套餐 (${pkgs.length})`;
        const secHint = d.sectionHint || '随时退 · 过期自动退';

        return `
          <div data-lego-body="package-tier-cards">
            <div class="lego-sec-bar">
              <div class="lego-sec-title">${icon('crown', 25, 'var(--lego-primary)', 2.2)}<span>${secTitle}</span></div>
              <span class="lego-sec-hint">${secHint}</span>
            </div>
            <div class="lego-pkg-wrap">
              ${pkgs.map(pk => {
                const perks = Array.isArray(pk.perks) ? pk.perks : [];
                return `
                  <article class="lego-pkg-card">
                    <div class="lego-pkg-top">
                      <div>
                        <span class="lego-promo-chip">${pk.badge || '店长力荐套餐'}</span>
                        <h3 class="lego-pkg-title">${pk.title}</h3>
                      </div>
                      <span class="lego-sales-text">${pk.sales || '已售 520+'}</span>
                    </div>
                    <div class="lego-pkg-perks">
                      ${perks.map(p => `<span class="lego-pkg-perk">${p}</span>`).join('')}
                    </div>
                    <div class="lego-pkg-foot">
                      <div class="lego-price-box">
                        <span class="lego-price-yen">¥</span>
                        <span class="lego-price-num" style="font-size:40px;">${priceDisplay(pk.price)}</span>
                        ${pk.origPrice ? `<span class="lego-price-orig">门市价 ¥${priceDisplay(pk.origPrice)}</span>` : ''}
                      </div>
                      <button type="button" class="lego-pkg-btn" data-lego-toast="已锁定套餐名额：${pk.title}">${pk.cta || '立即抢购'}</button>
                    </div>
                  </article>`;
              }).join('')}
            </div>
          </div>`;
      }

      default:
        return renderBody('sku-list-stepper', d);
    }
  }

  /* ==========================================================================
     AXIS 6: 4 Pluggable Bottom Dock Renderers
     ========================================================================== */
  function renderDock(type, rawData = {}) {
    const d = rawData || {};

    switch (type) {
      case 'floating-dark-pill-cart': {
        const count = d.count !== undefined ? d.count : 2;
        const total = d.total !== undefined ? formatMoney(d.total) : '196.00';
        const sub = d.subtitle || `已选 ${count} 件 · 免配送费 · 预计40分钟送达`;
        const cta = d.cta || '去结算';

        return `
          <div data-lego-dock="floating-dark-pill-cart">
            <div class="lego-dock-pill-backdrop"></div>
            <div class="lego-dock-pill">
              <div class="lego-dock-pill__left">
                <div class="lego-cart-bag">
                  ${icon('bag', 36, 'currentColor', 2.2)}
                  <span class="lego-cart-badge" data-dock-count>${count}</span>
                </div>
                <div>
                  <div class="lego-dock-pill__total">¥<span data-dock-total>${total}</span></div>
                  <div class="lego-dock-pill__sub" data-dock-sub>${sub}</div>
                </div>
              </div>
              <button type="button" class="lego-dock-pill__cta" data-lego-toast="正在拉起微信收银台结算">${cta}</button>
            </div>
            <div class="lego-ios-homebar"></div>
          </div>`;
      }

      case 'vant-submit-bar': {
        const count = d.count !== undefined ? d.count : 2;
        const total = d.total !== undefined ? formatMoney(d.total) : '186.00';
        const discount = d.discountText || '会员专享已减 ¥20';
        const cta = d.cta || `立即结算 (${count})`;
        const leftLabel = d.leftLabel || '顾问';

        return `
          <div data-lego-dock="vant-submit-bar">
            <div class="lego-dock-submit">
              <button type="button" class="lego-dock-submit__icon" data-lego-toast="已连接门店专属客服顾问">
                ${icon('headset', 34, 'currentColor', 2.1)}
                <span>${leftLabel}</span>
              </button>
              <div class="lego-dock-submit__summary">
                <div class="lego-dock-submit__line">
                  <span class="lego-dock-submit__lbl">合计：</span>
                  <span class="lego-price-yen" style="font-size:26px;">¥</span>
                  <span class="lego-dock-submit__price" data-dock-total>${total}</span>
                </div>
                <div class="lego-dock-submit__disc" data-dock-sub>${discount}</div>
              </div>
              <button type="button" class="lego-dock-submit__cta" data-dock-cta data-lego-toast="订单已生成，正在跳转收银台">${cta}</button>
            </div>
            <div class="lego-ios-homebar"></div>
          </div>`;
      }

      case 'tabbar-4items': {
        const tabs = Array.isArray(d.tabs || d.items) && (d.tabs || d.items).length === 4
          ? (d.tabs || d.items)
          : [
              { icon: 'home', label: '门店首页', active: true },
              { icon: 'sparkles', label: '全部项目' },
              { icon: 'calendar', label: '我的订单' },
              { icon: 'user', label: '会员中心' }
            ];

        return `
          <div data-lego-dock="tabbar-4items">
            <nav class="lego-dock-tabbar">
              ${tabs.map((t, idx) => `
                <button type="button" class="lego-tabbar-item ${t.active || idx === 0 ? 'is-active' : ''}" data-lego-tabbar="${idx}">
                  ${icon(t.icon || 'store', 38, 'currentColor', t.active || idx === 0 ? 2.4 : 2)}
                  <span>${t.label}</span>
                </button>
              `).join('')}
            </nav>
            <div class="lego-ios-homebar"></div>
          </div>`;
      }

      case 'action-dual-buttons': {
        const secLabel = d.secondaryLabel || '电话问工位';
        const secIcon = d.secondaryIcon || 'phone';
        const priLabel = d.primaryLabel || '确认锁位 · 到店付 ¥68';

        return `
          <div data-lego-dock="action-dual-buttons">
            <div class="lego-dock-dual">
              <button type="button" class="lego-dock-dual__sec" data-lego-toast="正在执行门店快捷服务">
                ${icon(secIcon, 28, 'currentColor', 2.2)}
                <span>${secLabel}</span>
              </button>
              <button type="button" class="lego-dock-dual__pri" data-dock-cta data-lego-toast="已成功锁定预约时段，凭码到店免排队">
                <span>${priLabel}</span>
              </button>
            </div>
            <div class="lego-ios-homebar"></div>
          </div>`;
      }

      default:
        return renderDock('vant-submit-bar', d);
    }
  }

  /* ==========================================================================
     Live Interactive State & Event Delegation
     ========================================================================== */
  function toast(msg) {
    if (global.ShellKit && typeof global.ShellKit.showToast === 'function') {
      global.ShellKit.showToast(msg);
    }
  }

  function syncCartTotals(root) {
    const skuCards = root.querySelectorAll('[data-sku-card]');
    if (!skuCards.length) return;
    let count = 0;
    let sum = 0;
    skuCards.forEach(card => {
      const q = Number(card.dataset.qty || 0);
      const p = Number(card.dataset.price || 0);
      if (q > 0) {
        count += q;
        sum += q * p;
      }
    });
    const totalEl = root.querySelector('[data-dock-total]');
    const countEl = root.querySelector('[data-dock-count]');
    const ctaEl = root.querySelector('[data-dock-cta]');
    if (totalEl) totalEl.textContent = formatMoney(sum);
    if (countEl) countEl.textContent = String(count);
    if (ctaEl && ctaEl.textContent.includes('(')) {
      ctaEl.textContent = ctaEl.textContent.replace(/\(\d+\)/, `(${count})`);
    }
  }

  function bindInteractions(rootEl, opts = {}) {
    const root = typeof rootEl === 'string' ? document.querySelector(rootEl) : (rootEl || document.body);
    if (!root || root._legoBound) return;
    root._legoBound = true;

    syncCartTotals(root);

    root.addEventListener('click', function (ev) {
      const fulfillBtn = ev.target.closest('[data-lego-fulfill]');
      if (fulfillBtn) {
        const wrap = fulfillBtn.closest('.lego-fulfill-toggle');
        if (wrap) wrap.querySelectorAll('.lego-fulfill-opt').forEach(b => b.classList.remove('is-active'));
        fulfillBtn.classList.add('is-active');
        toast(`已切换为：${fulfillBtn.textContent.trim()}`);
        return;
      }

      const navBtn = ev.target.closest('[data-lego-cat]');
      if (navBtn) {
        const navWrap = navBtn.closest('[data-lego-nav]');
        if (navWrap) navWrap.querySelectorAll('[data-lego-cat]').forEach(b => b.classList.remove('is-active'));
        navBtn.classList.add('is-active');
        toast(`已切换分类：${navBtn.dataset.legoLabel || navBtn.textContent.trim()}`);
        return;
      }

      const stepBtn = ev.target.closest('[data-step-delta]');
      if (stepBtn) {
        const id = stepBtn.dataset.skuId;
        const delta = Number(stepBtn.dataset.stepDelta || 0);
        const card = root.querySelector(`[data-sku-card="${id}"]`);
        if (card) {
          const nextQty = Math.max(0, Number(card.dataset.qty || 0) + delta);
          card.dataset.qty = String(nextQty);
          const bodyWrap = card.closest('[data-cta-style]');
          const ctaStyle = bodyWrap ? bodyWrap.dataset.ctaStyle : 'stepper';
          const slot = card.querySelector('.lego-stepper-slot');
          if (slot) {
            slot.innerHTML = renderSkuActionHtml({
              id,
              qty: nextQty,
              ctaText: card.dataset.ctaText || '选规格'
            }, ctaStyle);
          }
          syncCartTotals(root);
          toast(delta > 0 ? '已加入选购清单' : '已更新选购数量');
        }
        return;
      }

      const staffCard = ev.target.closest('[data-lego-staff]');
      if (staffCard) {
        root.querySelectorAll('[data-lego-staff]').forEach(c => c.classList.remove('is-active'));
        staffCard.classList.add('is-active');
        updateBookingDock(root);
        toast(`已选择：${staffCard.dataset.legoStaff}`);
        return;
      }

      const dayBtn = ev.target.closest('[data-lego-day]');
      if (dayBtn) {
        root.querySelectorAll('[data-lego-day]').forEach(d => d.classList.remove('is-active'));
        dayBtn.classList.add('is-active');
        updateBookingDock(root);
        return;
      }

      const slotBtn = ev.target.closest('[data-lego-slot]');
      if (slotBtn && !slotBtn.disabled && !slotBtn.classList.contains('is-full')) {
        root.querySelectorAll('[data-lego-slot]').forEach(s => {
          s.classList.remove('is-active');
          if (!s.classList.contains('is-full')) {
            const st = s.querySelector('.lego-slot-state');
            if (st && st.textContent === '已选时段') st.textContent = '可约';
          }
        });
        slotBtn.classList.add('is-active');
        const st = slotBtn.querySelector('.lego-slot-state');
        if (st) st.textContent = '已选时段';
        updateBookingDock(root);
        toast(`已选时段：${slotBtn.dataset.legoSlot}`);
        return;
      }

      const settleBtn = ev.target.closest('[data-lego-settle]');
      if (settleBtn && settleBtn.classList.contains('lego-status-pill--pending')) {
        settleBtn.classList.remove('lego-status-pill--pending');
        settleBtn.classList.add('lego-status-pill--done');
        settleBtn.textContent = '已结清';
        toast('已完成打款结算');
        return;
      }

      const tabbarBtn = ev.target.closest('[data-lego-tabbar]');
      if (tabbarBtn) {
        root.querySelectorAll('[data-lego-tabbar]').forEach(t => t.classList.remove('is-active'));
        tabbarBtn.classList.add('is-active');
        return;
      }

      const toastBtn = ev.target.closest('[data-lego-toast]');
      if (toastBtn) {
        toast(toastBtn.dataset.legoToast);
      }
    });

    if (global.ShellKit) {
      if (typeof global.ShellKit.enableTouchRipple === 'function') {
        global.ShellKit.enableTouchRipple();
      }
      if (typeof global.ShellKit.enablePrivacyMosaic === 'function') {
        global.ShellKit.enablePrivacyMosaic({ prefixes: opts.mosaicPrefixes || opts.prefixes || [] });
      }
    }
  }

  function updateBookingDock(root) {
    const activeStaff = root.querySelector('[data-lego-staff].is-active');
    const activeSlot = root.querySelector('[data-lego-slot].is-active');
    const wrap = root.querySelector('[data-lego-body="booking-slot-matrix"]');
    const cta = root.querySelector('[data-dock-cta]');
    if (!cta || !activeStaff) return;
    const base = Number(activeStaff.dataset.staffPrice || 68);
    const deduct = wrap ? Number(wrap.dataset.promoDeduct || 15) : 15;
    const hasPromo = activeSlot && activeSlot.dataset.slotPromo === '1';
    const finalPrice = Math.max(9.9, hasPromo ? base - deduct : base);
    const timeStr = activeSlot ? activeSlot.dataset.legoSlot : '13:30';
    cta.innerHTML = `<span>立即锁位 (${timeStr}) · ¥${priceDisplay(finalPrice)}</span>`;
  }

  /* ==========================================================================
     One-Call Declarative Mount (BigTechLego.mount)
     ========================================================================== */
  function unwrapBlock(spec, defaultType) {
    if (!spec) return { type: defaultType, data: {} };
    if (typeof spec === 'string') return { type: spec, data: {} };
    const type = spec.type || defaultType;
    const data = spec.data !== undefined ? spec.data : spec;
    return { type, data };
  }

  function mount(config = {}) {
    const skin = config.skin || 'tdesign-blue';
    const radius = config.radius || 'soft';
    const genre = config.genre || 'commercial';
    const customTokens = config.customTokens || config.tokens || null;
    setSkin(skin, radius, genre, customTokens);

    const target = typeof config.target === 'string'
      ? document.querySelector(config.target)
      : (config.target || document.getElementById('lego-app') || document.getElementById('app') || document.body);

    const hdr = unwrapBlock(config.header, 'compact-fulfillment-switch');
    const navType = typeof config.nav === 'string' ? config.nav : (config.nav && config.nav.type) || 'capsule-scroll-pills';
    const navItems = Array.isArray(config.navItems)
      ? config.navItems
      : (config.nav && (config.nav.items || config.nav.data)) || undefined;
    const bdy = unwrapBlock(config.body, 'sku-list-stepper');
    if (config.cardVariant && !bdy.data.cardVariant) {
      bdy.data = { ...bdy.data, cardVariant: config.cardVariant };
    }
    const dck = unwrapBlock(config.dock, 'vant-submit-bar');

    const statusOS = (config.cardVariant && config.cardVariant.statusOS) || config.statusOS || config.os || 'ios';

    const chromeHtml = renderChrome({
      navTitle: config.navTitle || config.title || '门店服务',
      statusTime: config.statusTime || config.time || '10:24',
      statusOS,
      skin,
      genre,
      customTokens,
      headerType: hdr.type,
      ...(config.chrome || {})
    });

    const headerHtml = renderHeader(hdr.type, hdr.data);
    const navHtml = renderNav(navType, navItems, config.nav || {});
    const bodyHtml = renderBody(bdy.type, bdy.data);
    const dockHtml = renderDock(dck.type, dck.data);

    const isSplit = navType === 'left-sidebar-rail';

    target.innerHTML = `
      <div class="lego-app">
        ${chromeHtml}
        <div class="lego-header-slot">${headerHtml}</div>
        ${isSplit ? '' : `<div class="lego-nav-top-slot">${navHtml}</div>`}
        <main class="lego-workspace ${isSplit ? 'lego-workspace--split' : ''}">
          ${isSplit ? navHtml : ''}
          <section class="lego-body-scroll">${bodyHtml}</section>
        </main>
        ${dockHtml}
      </div>`;

    bindInteractions(target, { mosaicPrefixes: config.mosaicPrefixes || config.prefixes || [] });
  }

  global.BigTechLego = {
    SKINS,
    GENRES,
    RADII,
    HEADERS,
    NAVS,
    BODIES,
    DOCKS,
    CARD_IMG_POS,
    CARD_CTA_STYLES,
    STATUS_OS_MODES,
    icon,
    applyTokens,
    setSkin,
    renderChrome,
    renderHeader,
    renderNav,
    renderBody,
    renderDock,
    bindInteractions,
    mount
  };
})(typeof window !== 'undefined' ? window : globalThis);
