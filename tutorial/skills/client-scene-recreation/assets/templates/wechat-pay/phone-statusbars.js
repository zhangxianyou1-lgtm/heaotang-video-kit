/**
 * Authentic Mobile OS Status Bars & WeChat Mini-Program Capsule Bar (1080x1920 9:16 Reference Scale)
 *
 * Exposes window.PhoneBars:
 * - PhoneBars.renderAndroidBar({ time: '09:41', battery: 81, theme: 'light'|'dark', bg, layout: 'reference'|'full' })
 *   Faithfully scales the verified Android dual-SIM geometry (blurred notification avatar circle + clock +
 *   WiFi with up/down arrows + dual-SIM 4G / 4G R signal bars + bordered numeric 81 battery).
 * - PhoneBars.renderIOSBar({ time: '09:41', theme: 'light'|'dark', bg, textColor, battery: 84 })
 *   Crisp SF tabular clock + 4 rounded signal bars + 3-arc WiFi + pill battery with cap.
 * - PhoneBars.renderWeChatCapsule({ title, bg, textColor, theme: 'light'|'dark', showBack: true, borderBottom: true })
 *   Authentic 104px WeChat Mini-Program navigation bar with centered title and 174x64 (••• | ⊙) capsule.
 */
(function (global) {
  'use strict';

  let uidCounter = 0;

  function renderAndroidBar(opts = {}) {
    const time = opts.time || '09:41';
    const batteryRaw = opts.battery !== undefined ? opts.battery : 81;
    const batteryStr = String(batteryRaw);
    const isDark = opts.theme === 'dark';
    const bg = opts.bg || 'transparent';
    const fg = opts.color || opts.textColor || (isDark ? 'rgba(255,255,255,0.90)' : '#666666');
    const layout = opts.layout || 'reference';
    const showAvatar = opts.showAvatar !== false;
    const showRoaming = opts.roaming !== false;

    const uid = ++uidCounter;
    const clipId = `pb-notif-clip-${uid}`;
    const blurId = `pb-notif-blur-${uid}`;

    // Exact 1080x1920 scaling of verified reference geometry:
    // top 1.6% (31px), height 3.2% (61px), left 33% (356px), right 6.5% (70px)
    const padStyle = layout === 'full'
      ? 'padding:24px 56px 8px 56px;'
      : 'padding:27px 70px 8px 356px;';

    const avatarSvg = showAvatar ? `
      <svg width="68" height="68" viewBox="0 0 36 36" style="display:block;flex-shrink:0;" aria-hidden="true">
        <defs>
          <clipPath id="${clipId}"><rect x="7" y="7" width="22" height="22" rx="4"/></clipPath>
          <filter id="${blurId}"><feGaussianBlur stdDeviation="0.55"/></filter>
        </defs>
        <circle cx="18" cy="18" r="18" fill="#6b6e6d"/>
        <g clip-path="url(#${clipId})" filter="url(#${blurId})">
          <path fill="#40aeb3" d="M7 7h22v22H7z"/>
          <path fill="#77c2bb" d="M7 7h7v6H7zm14 1h8v5h-8zM7 19h6v10H7zm16 4h6v6h-6z"/>
          <path fill="#328d94" d="M13 7h8v5h-8zM7 13h7v6H7zm15 0h7v10h-7zM13 24h10v5H13z"/>
          <path fill="#39676b" d="M14 12h8v7h-8zm-1 9h10v4H13z"/>
          <path fill="#254b4e" d="M16 16h6v8h-6z"/>
          <path fill="#a3c4bb" d="M8 8h4v3H8zm16 9h5v3h-5z"/>
        </g>
      </svg>` : '';

    const battTextAttrs = batteryStr.length >= 3
      ? 'x="91.2" y="15.8" font-size="11.2" textLength="22.5"'
      : batteryStr.length === 1
        ? 'x="98.8" y="16.1" font-size="12.8"'
        : 'x="93.5" y="16.1" font-size="12.8" textLength="18.5" lengthAdjust="spacingAndGlyphs"';

    const roamingMark = showRoaming
      ? '<text x="64.6" y="5.5" font-family="Arial,sans-serif" font-weight="700" font-size="5.5">R</text>'
      : '';

    return `
      <div class="pb-android-statusbar" style="width:100%;height:96px;${padStyle}background:${bg};color:${fg};display:flex;align-items:center;justify-content:space-between;box-sizing:border-box;flex-shrink:0;user-select:none;" aria-label="状态栏">
        <span style="display:flex;align-items:center;gap:24px;white-space:nowrap;font:400 33.5px/1 Arial,'Helvetica Neue',sans-serif;font-variant-numeric:tabular-nums;letter-spacing:0.2px;">
          ${avatarSvg}<span>${time}</span>
        </span>
        <svg width="222" height="41" viewBox="0 0 120 22" style="overflow:visible;flex-shrink:0;display:block;" aria-hidden="true">
          <g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">
            <path d="M1 6q8-7 16 0M4 9q5-4.5 10 0M7 12q2-2 4 0"/>
            <circle cx="9" cy="15.3" r="0.65" fill="currentColor" stroke-width="1.4"/>
            <rect x="89" y="4" width="27" height="14.8" rx="2.4"/>
            <path d="M118.5 7.9v7" stroke-width="2"/>
          </g>
          <g fill="currentColor">
            <path d="m14.1 14.8 2.2-3 2.2 3h-1.4v4h-1.6v-4zm4.8.1h1.3v-4h1.6v4h1.4l-2.2 3zM33 15h2.1v4.5H33zm3.3-3h2.1v7.5h-2.1zm3.3-3h2.1v10.5h-2.1zm3.3-3H45v13.5h-2.1zm3.3-3h2.1v16.5h-2.1zM65 15h2.1v4.5H65zm3.3-3h2.1v7.5h-2.1zm3.3-3h2.1v10.5h-2.1zm3.3-3H77v13.5h-2.1zm3.3-3h2.1v16.5h-2.1z"/>
            <text x="23" y="7.8" font-family="Arial Narrow,Arial,sans-serif" font-weight="700" font-size="8" textLength="9" lengthAdjust="spacingAndGlyphs">4G</text>
            <text x="55" y="7.8" font-family="Arial Narrow,Arial,sans-serif" font-weight="700" font-size="8" textLength="9" lengthAdjust="spacingAndGlyphs">4G</text>
            ${roamingMark}
            <text ${battTextAttrs} font-family="Arial,sans-serif">${batteryStr}</text>
          </g>
        </svg>
      </div>`;
  }

  function renderIOSBar(opts = {}) {
    const time = opts.time || '09:41';
    const isDark = opts.theme === 'dark';
    const bg = opts.bg || 'transparent';
    const fg = opts.textColor || (isDark ? '#ffffff' : '#111111');
    const pct = Math.max(10, Math.min(100, Number(opts.battery !== undefined ? opts.battery : 84)));
    const fillW = Math.round((36 * pct) / 100 * 10) / 10;

    return `
      <div class="pb-ios-statusbar" style="width:100%;height:88px;padding:10px 56px 0;background:${bg};color:${fg};display:flex;align-items:center;justify-content:space-between;box-sizing:border-box;flex-shrink:0;user-select:none;" aria-label="状态栏">
        <span style="font:600 32px/1 -apple-system,BlinkMacSystemFont,'SF Pro Text','PingFang SC','Segoe UI',sans-serif;font-variant-numeric:tabular-nums;letter-spacing:-0.6px;">${time}</span>
        <div style="display:flex;align-items:center;gap:15px;" aria-hidden="true">
          <svg width="36" height="24" viewBox="0 0 36 24" style="display:block;">
            <rect x="1" y="15" width="5.6" height="8" rx="1.8" fill="currentColor"/>
            <rect x="9.8" y="11" width="5.6" height="12" rx="1.8" fill="currentColor"/>
            <rect x="18.6" y="6.5" width="5.6" height="16.5" rx="1.8" fill="currentColor"/>
            <rect x="27.4" y="2" width="5.6" height="21" rx="1.8" fill="currentColor"/>
          </svg>
          <svg width="33" height="24" viewBox="0 0 33 24" style="display:block;">
            <path d="M2.6 7.4a20.2 20.2 0 0 1 27.8 0M7.6 12.8a13.1 13.1 0 0 1 17.8 0" fill="none" stroke="currentColor" stroke-width="2.75" stroke-linecap="round"/>
            <circle cx="16.5" cy="19.2" r="2.55" fill="currentColor"/>
          </svg>
          <svg width="52" height="24" viewBox="0 0 52 24" style="display:block;">
            <rect x="1.5" y="2.5" width="43" height="19" rx="5.6" fill="none" stroke="currentColor" stroke-width="2.1" opacity="0.38"/>
            <rect x="5" y="6" width="${fillW}" height="12" rx="3" fill="currentColor"/>
            <path d="M47 8.4v7.2a3.6 3.6 0 0 0 0-7.2Z" fill="currentColor" opacity="0.42"/>
          </svg>
        </div>
      </div>`;
  }

  function renderWeChatCapsule(opts = {}) {
    const title = opts.title !== undefined ? opts.title : '门店服务';
    const isDark = opts.theme === 'dark';
    const bg = opts.bg || (isDark ? '#191919' : '#ffffff');
    const fg = opts.textColor || (isDark ? '#ffffff' : '#111111');
    const showBack = opts.showBack !== false;
    const borderBottom = opts.borderBottom !== false
      ? `border-bottom:1px solid ${isDark ? 'rgba(255,255,255,0.09)' : '#ebedf0'};`
      : '';

    const capBg = isDark ? 'rgba(0,0,0,0.26)' : 'rgba(255,255,255,0.88)';
    const capBorder = isDark ? 'rgba(255,255,255,0.24)' : 'rgba(0,0,0,0.11)';
    const capDivider = isDark ? 'rgba(255,255,255,0.20)' : 'rgba(0,0,0,0.10)';
    const capFg = isDark ? '#ffffff' : '#111111';

    return `
      <header class="pb-wx-capsule-bar" style="width:100%;height:104px;padding:0 36px;background:${bg};color:${fg};${borderBottom}display:flex;align-items:center;justify-content:space-between;position:relative;box-sizing:border-box;flex-shrink:0;user-select:none;">
        <div style="min-width:174px;display:flex;align-items:center;">
          ${showBack ? `
            <button type="button" data-action="nav-back" aria-label="返回" style="width:64px;height:64px;margin-left:-14px;border:0;background:transparent;color:${fg};display:grid;place-items:center;padding:0;cursor:none;">
              <svg width="38" height="38" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="m15 18-6-6 6-6"/>
              </svg>
            </button>` : ''}
        </div>
        <div style="position:absolute;left:50%;transform:translateX(-50%);max-width:560px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:35px;font-weight:600;letter-spacing:0.3px;">${title}</div>
        <div style="width:174px;height:64px;border-radius:32px;border:1.8px solid ${capBorder};background:${capBg};display:flex;align-items:center;box-sizing:border-box;flex-shrink:0;" aria-hidden="true">
          <div style="flex:1;height:36px;display:flex;align-items:center;justify-content:center;">
            <svg width="36" height="12" viewBox="0 0 36 12">
              <circle cx="8" cy="6" r="3.1" fill="${capFg}"/>
              <circle cx="18" cy="6" r="4.4" fill="${capFg}"/>
              <circle cx="28" cy="6" r="3.1" fill="${capFg}"/>
            </svg>
          </div>
          <div style="flex:1;height:36px;border-left:1.8px solid ${capDivider};display:flex;align-items:center;justify-content:center;">
            <svg width="30" height="30" viewBox="0 0 24 24">
              <circle cx="12" cy="12" r="8" fill="none" stroke="${capFg}" stroke-width="2.2"/>
              <circle cx="12" cy="12" r="3.2" fill="${capFg}"/>
            </svg>
          </div>
        </div>
      </header>`;
  }

  global.PhoneBars = {
    renderAndroidBar,
    renderIOSBar,
    renderWeChatCapsule
  };
})(typeof window !== 'undefined' ? window : globalThis);
