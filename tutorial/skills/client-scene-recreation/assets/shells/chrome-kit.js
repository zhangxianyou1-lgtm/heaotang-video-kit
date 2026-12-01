/**
 * HeAotang Hyper-Realism Shell, 36-Icon & Post-Production Pixel Mosaic Kit (chrome-kit.js v3.0)
 *
 * Core Realism Doctrine:
 * 1. ONE Software = ONE Consistent Host Form (NEVER render [电脑 | 手机] switcher bars or cross-store tabs!):
 *    - Desktop Workbench / Sheet / ERP (`data-device="desktop-crop"`): 1400x1920 high-DPI desktop layout,
 *      fixed-cropped to [0..1080, 0..1920] so far-right columns & bottom rows naturally bleed off-frame.
 *    - WeChat Push / Group Notification (`data-device="wechat-push"`): authentic #EDEDED WeChat chat card.
 *    - Mini-Program (`data-device="wechat-pc"` OR `data-device="mobile"`): pick ONE host for the whole app.
 * 2. Post-Production Square Pixel Mosaic (`ShellKit.enablePrivacyMosaic`):
 *    - Masks ONLY proprietary brand prefixes ("[██]咖啡", "[██]便利·[██]街店"), staff given names ("王[█]"),
 *      and mid-phone digits ("138[████]6920") with crisp 7-9px Jianying/Premiere-style square pixel blocks,
 *      keeping category suffixes ("咖啡", "便利"), spoken aliases ("老李"), SKUs, and ALL numbers 100% sharp!
 */
(function (global) {
  'use strict';

  const ICONS = {
    'search': '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.8-3.8"/>',
    'store': '<path d="m3 9 2.4-5h13.2L21 9v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0V9Z"/><path d="M5 14v6h14v-6"/>',
    'bulb': '<path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7c.7.6 1 1.4 1 2.3h6c0-.9.3-1.7 1-2.3A7 7 0 0 0 12 2Z"/>',
    'tag': '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8Z"/><circle cx="7" cy="7" r="1.5"/>',
    'plus-circle': '<circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/>',
    'bag': '<path d="M6 7h12l1 13H5L6 7Z"/><path d="M9 7V5a3 3 0 0 1 6 0v2"/>',
    'location': '<path d="M12 21s-7-5.6-7-11a7 7 0 1 1 14 0c0 5.4-7 11-7 11Z"/><circle cx="12" cy="10" r="2.5"/>',
    'calendar': '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>',
    'scissors': '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
    'user-check': '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2M16 11l2 2 4-4"/>',
    'sparkles': '<path d="m12 3 1.8 4.6L18.5 9l-4.7 1.8L12 15.5l-1.8-4.7L5.5 9l4.7-1.4L12 3ZM19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"/>',
    'check-circle': '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.2 2.4 2.4 4.8-4.8"/>',
    'coffee': '<path d="M17 8h1a4 4 0 1 1 0 8h-1M3 8h14v7a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V8ZM6 2v3M10 2v3M14 2v3"/>',
    'flame': '<path d="M12 2c1.5 3.5 5 5.5 5 10a5 5 0 1 1-10 0c0-2.6 1.5-4.8 3-6.5.3 1.8 1.2 2.8 2 3 0-2.5-.5-4.5 0-6.5Z"/>',
    'shopping-cart': '<circle cx="9" cy="20" r="1.6"/><circle cx="18" cy="20" r="1.6"/><path d="M2 3h3l2.4 11.4a2 2 0 0 0 2 1.6h8.8a2 2 0 0 0 2-1.6L22 7H6"/>',
    'check': '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    'ruler': '<path d="M21.3 8.7 8.7 21.3a1 1 0 0 1-1.4 0l-4.6-4.6a1 1 0 0 1 0-1.4L15.3 2.7a1 1 0 0 1 1.4 0l4.6 4.6a1 1 0 0 1 0 1.4ZM14.5 6.5l3 3M11.5 9.5l2 2M8.5 12.5l3 3"/>',
    'alert-triangle': '<path d="m10.3 3.9-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.7-3.1l-8-14a2 2 0 0 0-3.4 0ZM12 9v4M12 17h.01"/>',
    'zap': '<path d="M13 2 4 14h7l-1 8 9-12h-7l1-8Z"/>',
    'phone': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2Z"/>',
    'mic': '<rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v4M8 21h8"/>',
    'scale': '<path d="M12 3v18M5 7h14M3 14l3-7 3 7a3.5 3.5 0 0 1-6 0ZM15 14l3-7 3 7a3.5 3.5 0 0 1-6 0Z"/>',
    'package': '<path d="m12 2 8 4.5v11L12 22l-8-4.5v-11L12 2ZM12 12l8-4.5M12 12v10M12 12 4 7.5"/>',
    'file-text': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
    'users': '<circle cx="9" cy="7" r="4"/><path d="M2 21v-2a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v2M16 3.1a4 4 0 0 1 0 7.8M22 21v-2a4 4 0 0 0-3-3.9"/>',
    'camera': '<path d="M4 7h3l2-2h6l2 2h3a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Z"/><circle cx="12" cy="13" r="3.5"/>',
    'scan': '<path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2M4 12h16"/>',
    'edit-3': '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5Z"/>',
    'send': '<path d="m22 2-7 20-4-9-9-4 20-7ZM22 2 11 13"/>',
    'barcode': '<path d="M3 5v14M7 5v14M10 5v14M14 5v14M17 5v14M21 5v14"/>',
    'printer': '<path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="7"/>',
    'table': '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18"/>',
    'award': '<circle cx="12" cy="8" r="6"/><path d="m15.5 13.5 1.5 8.5-5-3-5 3 1.5-8.5"/>',
    'star': '<path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21 7 14.2 2 9.3l6.9-1L12 2Z"/>',
    'message-square': '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10Z"/>',
    'filter': '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    'download': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    'bell': '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
    'sliders': '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>'
  };

  function icon(name, size = 34, color = 'currentColor', strokeWidth = 2.1) {
    const body = ICONS[name] || ICONS['sparkles'];
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="${strokeWidth}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;
  }

  function renderWeChatHeader(opts = {}) {
    const title = opts.title || '门店服务';
    const bg = opts.bg || '#ffffff';
    const fg = opts.textColor || '#111111';
    const time = opts.time || '09:41';
    const isDark = opts.capsuleTheme === 'dark';
    const capBg = isDark ? 'rgba(0,0,0,0.26)' : 'rgba(255,255,255,0.88)';
    const capBorder = isDark ? 'rgba(255,255,255,0.25)' : 'rgba(0,0,0,0.12)';
    const capFg = isDark ? '#ffffff' : '#111111';

    const statusBarHtml = opts.showStatusBar === false ? '' : `
        <div style="height:78px;padding:0 52px;display:flex;align-items:center;justify-content:space-between;font:600 28px/1 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-0.3px;">
          <span>${time}</span>
          <div style="display:flex;align-items:center;gap:13px;opacity:0.92;">
            <svg width="31" height="20" viewBox="0 0 20 13"><rect x="0.5" y="8.5" width="3.2" height="4" rx="1" fill="currentColor"/><rect x="5.6" y="6.2" width="3.2" height="6.3" rx="1" fill="currentColor"/><rect x="10.7" y="3.5" width="3.2" height="9" rx="1" fill="currentColor"/><rect x="15.8" y="0.8" width="3.2" height="11.7" rx="1" fill="currentColor"/></svg>
            <svg width="28" height="20" viewBox="0 0 20 14"><path d="M1.8 4.4a13 13 0 0 1 16.4 0M5 7.9a8.4 8.4 0 0 1 10 0M8.4 11.3a2.4 2.4 0 0 1 3.2 0" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>
            <svg width="42" height="20" viewBox="0 0 31 14"><rect x="0.8" y="1.2" width="25.4" height="11.6" rx="3.4" fill="none" stroke="currentColor" stroke-width="1.5" opacity="0.45"/><rect x="2.8" y="3.1" width="19.5" height="7.8" rx="1.8" fill="currentColor"/><path d="M28 4.8v4.4a2.2 2.2 0 0 0 0-4.4Z" fill="currentColor" opacity="0.45"/></svg>
          </div>
        </div>`;

    return `
      <div style="background:${bg};color:${fg};">
        ${statusBarHtml}
        <header style="height:102px;padding:0 36px;display:flex;align-items:center;justify-content:space-between;position:relative;">
          <div style="min-width:120px;display:flex;align-items:center;">
            ${opts.showBack !== false ? `<svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="${fg}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>` : ''}
          </div>
          <div style="position:absolute;left:50%;transform:translateX(-50%);font-size:35px;font-weight:600;white-space:nowrap;">${title}</div>
          <div style="width:172px;height:62px;border-radius:31px;border:1.8px solid ${capBorder};background:${capBg};display:flex;align-items:center;">
            <div style="flex:1;height:34px;display:flex;align-items:center;justify-content:center;">
              <svg width="34" height="12" viewBox="0 0 36 12"><circle cx="8" cy="6" r="3" fill="${capFg}"/><circle cx="18" cy="6" r="4.1" fill="${capFg}"/><circle cx="28" cy="6" r="3" fill="${capFg}"/></svg>
            </div>
            <div style="flex:1;height:34px;border-left:1.8px solid ${capBorder};display:flex;align-items:center;justify-content:center;">
              <svg width="28" height="28" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7.8" fill="none" stroke="${capFg}" stroke-width="2.1"/><circle cx="12" cy="12" r="3.1" fill="${capFg}"/></svg>
            </div>
          </div>
        </header>
      </div>`;
  }

  function renderWeChatPCHeader(opts = {}) {
    const title = opts.title || '门店经营簿';
    const isDark = opts.theme === 'dark';
    const bg = opts.bg || (isDark ? '#1f2933' : '#f7f7f7');
    const fg = opts.textColor || (isDark ? '#f3f5f7' : '#191919');
    const muted = isDark ? 'rgba(255,255,255,0.68)' : '#555555';
    const divider = isDark ? 'rgba(255,255,255,0.14)' : 'rgba(0,0,0,0.10)';
    const borderBottom = isDark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)';
    const badgeBg = opts.badgeBg || '#07c160';
    const badgeFg = opts.badgeColor || '#ffffff';
    const badgeIcon = opts.badgeIcon || 'store';

    return `
      <header class="wxpc-titlebar" style="height:82px;background:${bg};color:${fg};border-bottom:1px solid ${borderBottom};padding:0 6px 0 24px;display:flex;align-items:center;justify-content:space-between;user-select:none;">
        <div style="display:flex;align-items:center;gap:14px;min-width:0;">
          ${opts.showBack ? `<span style="display:grid;place-items:center;width:44px;height:44px;border-radius:8px;color:${muted};"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m15 18-6-6 6-6"/></svg></span>` : ''}
          <span style="width:40px;height:40px;border-radius:50%;background:${badgeBg};color:${badgeFg};display:grid;place-items:center;flex:none;box-shadow:inset 0 0 0 1px rgba(0,0,0,0.08);">
            ${icon(badgeIcon, 23, badgeFg, 2.1)}
          </span>
          <span style="font-size:27px;font-weight:600;letter-spacing:0.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${title}</span>
        </div>
        <div style="display:flex;align-items:center;height:100%;color:${muted};">
          <div style="display:flex;align-items:center;gap:4px;padding-right:14px;">
            <span style="width:54px;height:54px;display:grid;place-items:center;border-radius:8px;">
              <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.6-6.4L21 8"/><path d="M21 3v5h-5"/></svg>
            </span>
            <span style="width:54px;height:54px;display:grid;place-items:center;border-radius:8px;">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor"><circle cx="6" cy="12" r="1.9"/><circle cx="12" cy="12" r="1.9"/><circle cx="18" cy="12" r="1.9"/></svg>
            </span>
            <span style="width:54px;height:54px;display:grid;place-items:center;border-radius:8px;">
              <svg width="25" height="25" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.8" fill="currentColor" stroke="none"/></svg>
            </span>
          </div>
          <span style="width:1px;height:30px;background:${divider};"></span>
          <div style="display:flex;align-items:center;padding-left:6px;">
            <span style="width:62px;height:62px;display:grid;place-items:center;">
              <svg width="22" height="22" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.3"><path d="M3 8h10"/></svg>
            </span>
            <span style="width:62px;height:62px;display:grid;place-items:center;opacity:${opts.resizable ? '1' : '0.34'};">
              <svg width="21" height="21" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.3"><rect x="3.2" y="3.2" width="9.6" height="9.6" rx="1"/></svg>
            </span>
            <span style="width:62px;height:62px;display:grid;place-items:center;">
              <svg width="22" height="22" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.35"><path d="m3.5 3.5 9 9M12.5 3.5l-9 9"/></svg>
            </span>
          </div>
        </div>
      </header>`;
  }

  function mountWeChatPCDesktopBackdrop(opts = {}) {
    if (document.getElementById('wxpc-desktop-bg')) return;
    const chatTitle = opts.chatTitle || '门店运营对接 (6)';
    const bg = document.createElement('div');
    bg.id = 'wxpc-desktop-bg';
    bg.setAttribute('aria-hidden', 'true');
    bg.style.cssText = 'position:fixed;inset:0;z-index:0;overflow:hidden;background:linear-gradient(145deg,#dce4ee 0%,#cbd5e1 52%,#d6dde6 100%);pointer-events:none;';
    bg.innerHTML = `
      <div style="position:absolute;inset:22px 18px 82px 18px;border-radius:14px;background:#f5f5f5;box-shadow:0 12px 40px rgba(15,23,42,0.14);display:flex;overflow:hidden;filter:blur(2.6px);opacity:0.88;">
        <div style="width:74px;background:#2e2e2e;display:flex;flex-direction:column;align-items:center;padding-top:34px;gap:34px;">
          <div style="width:42px;height:42px;border-radius:8px;background:#5c6b7a;"></div>
          <div style="width:30px;height:30px;border-radius:50%;background:#07c160;"></div>
          <div style="width:28px;height:28px;border-radius:6px;background:rgba(255,255,255,0.22);"></div>
          <div style="width:28px;height:28px;border-radius:6px;background:rgba(255,255,255,0.22);"></div>
        </div>
        <div style="width:250px;background:#e6e5e5;border-right:1px solid #d6d6d6;padding:24px 16px;display:flex;flex-direction:column;gap:18px;">
          <div style="height:36px;border-radius:6px;background:#dad9d9;"></div>
          <div style="height:78px;border-radius:8px;background:#c9c8c6;"></div>
          <div style="height:78px;border-radius:8px;background:rgba(255,255,255,0.45);"></div>
        </div>
        <div style="flex:1;background:#f5f5f5;"><div style="height:68px;border-bottom:1px solid #e4e4e4;padding:0 28px;display:flex;align-items:center;font-size:24px;color:#333;font-weight:600;">${chatTitle}</div></div>
      </div>
      <div style="position:absolute;left:0;right:0;bottom:0;height:62px;background:rgba(243,246,250,0.86);border-top:1px solid rgba(0,0,0,0.08);display:flex;align-items:center;justify-content:space-between;padding:0 32px;color:#334155;font-size:21px;">
        <div style="display:flex;align-items:center;gap:20px;">
          <span style="width:26px;height:26px;border-radius:5px;background:#0078d4;display:inline-block;"></span>
          <span style="width:26px;height:26px;border-radius:6px;background:#07c160;display:inline-block;"></span>
          <span style="width:26px;height:26px;border-radius:5px;background:#f59e0b;display:inline-block;"></span>
        </div>
        <span>21:15 &nbsp; 2026/11/17</span>
      </div>`;
    document.body.insertBefore(bg, document.body.firstChild);
  }

  function renderTabBar(tabs, activeColor = '#07c160', opts = {}) {
    const isPC = opts.mode === 'wechat-pc' || document.documentElement.dataset.device === 'wechat-pc';
    const items = tabs.map(t => {
      const color = t.active ? activeColor : '#7d7e80';
      const weight = t.active ? 600 : 400;
      return `<div style="display:flex;flex-direction:column;align-items:center;gap:8px;font-size:25px;color:${color};font-weight:${weight};">
        ${icon(t.icon, 40, color)}
        <span>${t.label}</span>
      </div>`;
    }).join('');
    const height = isPC ? 132 : 166;
    const padBottom = isPC ? 0 : 34;
    const homeBar = isPC ? '' : `<div style="position:fixed;bottom:14px;left:50%;transform:translateX(-50%);width:280px;height:10px;border-radius:6px;background:#1f2329;z-index:51;"></div>`;
    return `
      <nav style="position:fixed;left:0;right:0;bottom:0;height:${height}px;padding-bottom:${padBottom}px;background:#ffffff;border-top:1px solid #ebedf0;display:flex;align-items:center;justify-content:space-around;z-index:50;">
        ${items}
      </nav>
      ${homeBar}`;
  }

  /**
   * Post-Production Square Pixel Mosaic Engine (剪映/PR 6-8px 方形像素格马赛克)
   * Masks <span data-mosaic>...</span> AND configured brand/road/phone prefixes dynamically!
   */
  function parseCssRgb(str) {
    if (!str) return null;
    const m = str.match(/rgba?\(\s*([\d.]+)\s*[, ]\s*([\d.]+)\s*[, ]\s*([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)/i);
    if (m) return { r: +m[1], g: +m[2], b: +m[3], a: m[4] !== undefined ? +m[4] : 1 };
    const hex = str.trim().replace(/^#/, '');
    if (hex.length === 3) {
      return {
        r: parseInt(hex[0] + hex[0], 16),
        g: parseInt(hex[1] + hex[1], 16),
        b: parseInt(hex[2] + hex[2], 16),
        a: 1
      };
    }
    if (hex.length === 6) {
      return {
        r: parseInt(hex.slice(0, 2), 16),
        g: parseInt(hex.slice(2, 4), 16),
        b: parseInt(hex.slice(4, 6), 16),
        a: 1
      };
    }
    return null;
  }

  function relLuminance(rgb) {
    if (!rgb) return 0;
    const lin = (c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * lin(rgb.r) + 0.7152 * lin(rgb.g) + 0.0722 * lin(rgb.b);
  }

  function resolveBgColor(el) {
    const elFg = getComputedStyle(el).color;
    const parentFg = el.parentElement ? getComputedStyle(el.parentElement).color : elFg;
    const fgLum = Math.max(relLuminance(parseCssRgb(elFg)), relLuminance(parseCssRgb(parentFg)));
    const isLightFg = fgLum > 0.7;

    let cur = el.parentElement;
    while (cur && cur !== document.documentElement) {
      const cs = getComputedStyle(cur);
      const bgImg = cs.backgroundImage;
      if (bgImg && bgImg !== 'none' && (isLightFg || bgImg.includes('url('))) {
        return '#2a231f';
      }
      const bg = cs.backgroundColor;
      if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') {
        const bgRgb = parseCssRgb(bg);
        if (!bgRgb || bgRgb.a >= 0.15) {
          const bgLum = relLuminance(bgRgb);
          if (isLightFg && bgLum > 0.75) {
            return '#2a231f';
          }
          return bg;
        }
      }
      cur = cur.parentElement;
    }
    return isLightFg ? '#2a231f' : '#ffffff';
  }

  function paintPixelMosaic(el, cellPx = 6.5) {
    if (!el.isConnected) return;
    const style = getComputedStyle(el.parentElement || el);
    const fontSize = parseFloat(style.fontSize) || 26;
    const raw = el.dataset.mosaicRaw || el.textContent || '禾巷';
    el.dataset.mosaicRaw = raw;
    const w = Math.max(18, Math.ceil(el.offsetWidth || (raw.length * fontSize * 1.04)));
    const h = Math.max(20, Math.ceil(el.offsetHeight || (fontSize * 1.28)));
    const bg = resolveBgColor(el);
    const fg = style.color || '#1f2937';

    // Step 1: Rasterize the REAL underlying characters onto high-res canvas so glyph widths & inter-character gaps stay natural
    const hi = document.createElement('canvas');
    hi.width = w;
    hi.height = h;
    const hctx = hi.getContext('2d', { willReadFrequently: true });
    hctx.font = `${style.fontWeight || 600} ${fontSize}px ${style.fontFamily || 'sans-serif'}`;
    hctx.fillStyle = '#000000';
    hctx.textBaseline = 'middle';
    hctx.fillText(raw, 1, h / 2 + fontSize * 0.04);

    // Step 2: Downsample real strokes into coarse cells & mix horizontal neighbors for soft, light "淡马赛克" (max alpha ~0.52)
    const block = Math.max(5.5, Math.min(8.5, fontSize * 0.25 || cellPx));
    const cols = Math.max(4, Math.ceil(w / block));
    const rows = Math.max(3, Math.ceil(h / block));
    const mid = document.createElement('canvas');
    mid.width = cols;
    mid.height = rows;
    const mctx = mid.getContext('2d', { willReadFrequently: true });
    mctx.drawImage(hi, 0, 0, cols, rows);
    const px = mctx.getImageData(0, 0, cols, rows).data;

    const lo = document.createElement('canvas');
    lo.width = cols;
    lo.height = rows;
    const lctx = lo.getContext('2d');
    lctx.fillStyle = bg;
    lctx.fillRect(0, 0, cols, rows);
    lctx.fillStyle = fg;

    for (let y = 0; y < rows; y++) {
      for (let x = 0; x < cols; x++) {
        let sum = 0, cnt = 0;
        for (let dy = -1; dy <= 1; dy++) {
          for (let dx = -1; dx <= 1; dx++) {
            const nx = x + dx, ny = y + dy;
            if (nx >= 0 && nx < cols && ny >= 0 && ny < rows) {
              sum += px[(ny * cols + nx) * 4 + 3];
              cnt++;
            }
          }
        }
        const strokeDensity = sum / (cnt * 255);
        const jitter = 0.78 + (((x * 19 + y * 37 + raw.charCodeAt(0)) % 11) / 28);
        // Subtle "淡马赛克": cap max opacity at 0.50 so even bold black titles look light, airy & non-intrusive!
        const alpha = Math.min(0.50, strokeDensity * jitter * 0.92);
        if (alpha > 0.03) {
          lctx.globalAlpha = alpha;
          lctx.fillRect(x, y, 1, 1);
        }
      }
    }
    lctx.globalAlpha = 1;
    el.style.cssText += `;display:inline-block !important;vertical-align:baseline;color:transparent !important;-webkit-text-fill-color:transparent !important;text-shadow:none !important;user-select:none;padding:0 1px;border-radius:2px;background-image:url("${lo.toDataURL()}");background-size:100% 100%;background-repeat:no-repeat;image-rendering:pixelated;`;
  }

  function enablePrivacyMosaic(opts = {}) {
    const prefixes = (opts.prefixes || []).filter(Boolean);
    const cellPx = opts.cellPx || 7.5;
    const phoneRe = /(\b1[3-9]\d)(\d{4})(\d{4}\b)/g;
    const escaped = prefixes.map(s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    const prefixRe = escaped.length ? new RegExp(`(${escaped.join('|')})`, 'g') : null;
    const skipSel = 'script,style,noscript,textarea,input,select,option,svg,[data-mosaic],[data-mosaic-ignore]';

    function scanAndMask(rootEl) {
      if (!rootEl || !rootEl.isConnected) return;
      if (prefixRe || opts.maskPhones !== false) {
        const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT);
        const textNodes = [];
        while (walker.nextNode()) textNodes.push(walker.currentNode);
        for (const node of textNodes) {
          const p = node.parentElement;
          if (!p || p.closest(skipSel)) continue;
          let txt = node.nodeValue;
          if (!txt || !txt.trim()) continue;
          let replaced = txt;
          if (opts.maskPhones !== false) replaced = replaced.replace(phoneRe, '$1\u0001$2\u0002$3');
          if (prefixRe) replaced = replaced.replace(prefixRe, '\u0001$1\u0002');
          if (replaced !== txt) {
            const frag = document.createDocumentFragment();
            const parts = replaced.split(/(\u0001.*?\u0002)/g);
            for (const part of parts) {
              if (part.startsWith('\u0001') && part.endsWith('\u0002')) {
                const span = document.createElement('span');
                span.setAttribute('data-mosaic', '');
                span.textContent = part.slice(1, -1);
                frag.appendChild(span);
              } else if (part) {
                frag.appendChild(document.createTextNode(part));
              }
            }
            node.replaceWith(frag);
          }
        }
      }
      const masks = rootEl.querySelectorAll ? rootEl.querySelectorAll('[data-mosaic],.privacy-mask') : [];
      masks.forEach(m => paintPixelMosaic(m, cellPx));
    }

    let pending = false;
    const obs = new MutationObserver(() => {
      if (pending) return;
      pending = true;
      requestAnimationFrame(() => {
        obs.disconnect();
        try { scanAndMask(document.body); } finally {
          pending = false;
          obs.observe(document.body, { subtree: true, childList: true, characterData: true });
        }
      });
    });

    const run = () => {
      scanAndMask(document.body);
      obs.observe(document.body, { subtree: true, childList: true, characterData: true });
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run, { once: true });
    else run();
    global.refreshMosaic = () => scanAndMask(document.body);
  }

  function showToast(text, durationMs = 1800) {
    let t = document.getElementById('shell-toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'shell-toast';
      t.style.cssText = 'position:fixed;top:36px;left:50%;transform:translateX(-50%);background:#111827;color:#f9fafb;padding:14px 28px;border-radius:10px;font-size:23px;font-weight:600;box-shadow:0 12px 32px rgba(0,0,0,0.22);display:flex;align-items:center;gap:12px;z-index:998;opacity:0;transition:opacity 0.16s ease;pointer-events:none;';
      document.body.appendChild(t);
    }
    t.innerHTML = `${icon('check-circle', 26, '#22c55e')}<span>${text}</span>`;
    t.style.opacity = '1';
    clearTimeout(t._timer);
    t._timer = setTimeout(() => { t.style.opacity = '0'; }, durationMs);
  }

  function enableTouchRipple(tint = 'rgba(20, 24, 36, 0.24)') {
    document.documentElement.style.cursor = 'none';
    document.body.style.cursor = 'none';
    let dot = document.getElementById('shell-touch-dot');
    if (!dot) {
      dot = document.createElement('div');
      dot.id = 'shell-touch-dot';
      dot.style.cssText = `position:fixed;width:78px;height:78px;margin:-39px 0 0 -39px;border-radius:50%;background:${tint};border:3px solid rgba(255,255,255,0.9);box-shadow:0 4px 18px rgba(0,0,0,0.2);pointer-events:none;transform:scale(0);opacity:0;z-index:999;transition:transform 0.2s ease-out,opacity 0.2s ease-out;`;
      document.body.appendChild(dot);
    }
    global.touchTap = async function (selector) {
      const el = typeof selector === 'string' ? document.querySelector(selector) : selector;
      if (!el) return;
      const r = el.getBoundingClientRect();
      dot.style.left = (r.left + r.width / 2) + 'px';
      dot.style.top = (r.top + r.height / 2) + 'px';
      dot.style.transform = 'scale(1)';
      dot.style.opacity = '1';
      el.style.transition = 'transform 0.14s ease';
      el.style.transform = 'scale(0.97)';
      await new Promise(res => setTimeout(res, 180));
      el.click();
      el.style.transform = '';
      dot.style.transform = 'scale(1.28)';
      dot.style.opacity = '0';
    };
  }

  function enableDesktopCursor() {
    let ptr = document.getElementById('shell-pc-cursor');
    if (!ptr) {
      ptr = document.createElement('div');
      ptr.id = 'shell-pc-cursor';
      ptr.style.cssText = 'position:fixed;left:540px;top:760px;width:42px;height:42px;pointer-events:none;z-index:1000;transition:left 0.26s cubic-bezier(.22,1,.36,1),top 0.26s cubic-bezier(.22,1,.36,1),transform 0.1s ease;filter:drop-shadow(0 3px 6px rgba(0,0,0,0.28));';
      ptr.innerHTML = `<svg width="40" height="40" viewBox="0 0 28 28"><path d="M5 3v19.2l4.8-4.6 3.3 7.1 2.9-1.3-3.3-7.1h6.7L5 3Z" fill="#ffffff" stroke="#18181b" stroke-width="1.8" stroke-linejoin="round"/></svg>`;
      document.body.appendChild(ptr);
    }
    global.pcClick = async function (selector) {
      const el = typeof selector === 'string' ? document.querySelector(selector) : selector;
      if (!el) return;
      const r = el.getBoundingClientRect();
      ptr.style.left = (r.left + Math.min(r.width * 0.55, r.width - 18)) + 'px';
      ptr.style.top = (r.top + Math.min(r.height * 0.55, r.height - 14)) + 'px';
      await new Promise(res => setTimeout(res, 260));
      ptr.style.transform = 'scale(0.88)';
      await new Promise(res => setTimeout(res, 100));
      el.click();
      ptr.style.transform = 'scale(1)';
    };
  }

  global.ShellKit = {
    icon,
    renderWeChatHeader,
    renderWeChatPCHeader,
    mountWeChatPCDesktopBackdrop,
    renderTabBar,
    enablePrivacyMosaic,
    showToast,
    enableTouchRipple,
    enableDesktopCursor,
    ICONS
  };
})(window);
