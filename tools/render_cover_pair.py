"""Lay out one pair of native 3:4 and 4:3 covers using the approved R6.4 v8 compositor."""
import argparse
from collections import deque
from html import escape
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

SIZE_H = (1440, 1080)
SIZE_V = (1080, 1440)
RESAMPLE = Image.Resampling.LANCZOS
PLAY_COUNT_SAFE_X = 380


def find_browser():
    configured = os.environ.get("COVER_BROWSER")
    if configured:
        return str(Path(configured).resolve(strict=True))
    for home in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        for executable in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            path = Path(os.environ.get(home, ".")) / executable
            if path.is_file():
                return str(path)
    for name in ("google-chrome", "chromium", "microsoft-edge"):
        path = shutil.which(name)
        if path:
            return path
    raise FileNotFoundError("Set COVER_BROWSER to the Chrome or Edge executable.")


def ease(v: float) -> float:
    p = min(1.0, max(0.0, v))
    return p * p * (3.0 - 2.0 * p)


def fit(photo: Image.Image, size: tuple[int, int], focus=(0.5, 0.5)) -> Image.Image:
    return ImageOps.fit(photo, size, method=RESAMPLE, centering=focus)


def profile_mask(size: tuple[int, int], horizontal=None, vertical=None) -> Image.Image:
    w, h = size
    mask = Image.new("L", size, 255)
    if horizontal is not None:
        row = Image.new("L", (w, 1))
        row.putdata([round(255 * horizontal(x)) for x in range(w)])
        mask = row.resize(size, Image.Resampling.NEAREST)
    if vertical is not None:
        col = Image.new("L", (1, h))
        col.putdata([round(255 * vertical(y)) for y in range(h)])
        mask = ImageChops.multiply(mask, col.resize(size, Image.Resampling.NEAREST))
    return mask


def title_shade(bg: Image.Image, depth: float, strength: float):
    mask = profile_mask(bg.size, vertical=lambda y: strength * (1.0 - ease(y / depth)))
    bg.paste("#16110E", mask=mask)


def resize_premult(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    return im.convert("RGBa").resize(size, RESAMPLE).convert("RGBA")


def _exterior_bg_mask(alpha_u8: np.ndarray, thresh: int = 242) -> np.ndarray:
    h, w = alpha_u8.shape
    low = alpha_u8 < thresh
    ext = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if low[0, x]:
            ext[0, x] = True
            q.append((0, x))
        if low[h - 1, x] and not ext[h - 1, x]:
            ext[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if low[y, 0] and not ext[y, 0]:
            ext[y, 0] = True
            q.append((y, 0))
        if low[y, w - 1] and not ext[y, w - 1]:
            ext[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and low[ny, nx] and not ext[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))
    return ext


def decontaminate_cutout(cut_rgba: Image.Image, cid: str) -> Image.Image:
    """Dynamic hair_y_limit black-hair de-halo + outer 2px garment seam cleanup."""
    arr = np.asarray(cut_rgba, dtype=np.float32).copy()
    rgb = arr[..., :3]
    alpha = arr[..., 3]
    h, w = alpha.shape

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)

    if cid in ("F24", "F34"):
        yy_s, xx_s = np.mgrid[0:h, 0:w]
        if cid == "F24":
            slit_zone = (xx_s > int(w * 0.65)) & (yy_s > int(h * 0.58))
            grey_paper = slit_zone & (lum > 125.0) & ((g - r) < 20.0)
        else:
            slit_zone = (xx_s > int(w * 0.35)) & (xx_s < int(w * 0.46)) & (yy_s > int(h * 0.70))
            grey_paper = slit_zone & (lum > 160.0) & (sat < 22.0)
        if grey_paper.any():
            keep_mask = Image.fromarray(np.where(grey_paper, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0))
            alpha = alpha * (np.asarray(keep_mask, dtype=np.float32) / 255.0)
    elif cid == "F23":
        yy_s, xx_s = np.mgrid[0:h, 0:w]
        cyan_speck = (yy_s > int(h * 0.68)) & (xx_s > int(w * 0.65)) & (b > r + 8.0) & (lum < 175.0)
        alpha = np.where(cyan_speck, 0.0, alpha)

    ext_bg = _exterior_bg_mask(np.clip(alpha, 0, 255).astype(np.uint8), thresh=242)
    ext_im = Image.fromarray(np.where(ext_bg, 255, 0).astype(np.uint8))
    near_ext_12 = np.asarray(ext_im.filter(ImageFilter.MaxFilter(25))) > 0
    near_ext_04 = np.asarray(ext_im.filter(ImageFilter.MaxFilter(9))) > 0
    outer_hair_band = (alpha > 0.0) & near_ext_12
    outer_seam_band = (alpha > 0.0) & near_ext_04

    yy, xx = np.mgrid[0:h, 0:w]
    ys_fg = np.where(alpha.max(axis=1) > 8.0)[0]
    ymin_fg = int(ys_fg[0]) if len(ys_fg) else 0
    ymax_fg = int(ys_fg[-1]) if len(ys_fg) else h
    fg_h = ymax_fg - ymin_fg
    is_female = cid.startswith("F")
    if cid == "F24":
        hair_y_arr = np.full((h, w), int(ymin_fg + 0.36 * fg_h), dtype=np.int32)
    elif is_female:
        neck_col = (xx > int(w * 0.28)) & (xx < int(w * 0.74))
        hair_y_arr = np.where(neck_col, int(ymin_fg + 0.35 * fg_h), int(ymin_fg + 0.43 * fg_h))
    else:
        hair_y_arr = np.full((h, w), int(ymin_fg + 0.28 * fg_h), dtype=np.int32)

    # Knock out any residual #768CA6 slate-blue triangle wedged on EXTERIOR hair-shoulder junction (F40, F23)
    if is_female and cid in ("F40", "F23"):
        shoulder_blue_wedge = (
            outer_hair_band
            & (yy >= int(ymin_fg + 0.38 * fg_h))
            & (yy <= int(ymin_fg + 0.56 * fg_h))
            & (b > r + 6.0)
            & (b >= g + 1.0)
            & (lum < 168.0)
        )
        alpha = np.where(shoulder_blue_wedge, 0.0, alpha)

    is_skin = ((r - b) >= 13.0) & (r > 90.0)
    is_collar_zone = (yy > int(ymin_fg + 0.34 * fg_h)) & (xx > int(w * 0.28)) & (xx < int(w * 0.74))
    is_solid_white = is_collar_zone & (lum > 158.0)
    in_hair_zone = outer_hair_band & (yy < hair_y_arr) & (~is_skin) & (~is_solid_white)
    cool_or_grey_halo = in_hair_zone & (b >= r - 8.0) & (g <= r + 14.0) & (sat < 28.0) & (lum > 42.0)

    if cool_or_grey_halo.any():
        bg_est = np.where((b > r + 8.0) & (lum < 168.0), 144.0, 210.0)
        hair_lum = 22.0
        unmix_a = np.clip((bg_est - lum) / np.maximum(bg_est - hair_lum, 1.0), 0.0, 1.0) ** 1.45
        blend_w = np.clip((lum - 40.0) / 22.0, 0.0, 1.0)
        target_a = alpha * (1.0 - blend_w + blend_w * unmix_a)
        alpha = np.where(cool_or_grey_halo, target_a, alpha)
        for ch_idx, dark_v in enumerate((23.0, 21.0, 21.0)):
            rgb[..., ch_idx] = np.where(
                cool_or_grey_halo,
                rgb[..., ch_idx] * (1.0 - blend_w) + dark_v * blend_w,
                rgb[..., ch_idx],
            )

    if cid == "F24":
        f24_teeth = (
            outer_seam_band
            & (~is_skin)
            & (~is_solid_white)
            & (xx > int(w * 0.35))
            & (yy <= int(ymin_fg + 0.50 * fg_h))
            & (lum > 125.0)
            & ((g - r) < 18.0)
        )
        alpha = np.where(f24_teeth, 0.0, alpha)

    inner_rgb_blur = np.asarray(
        Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(6)),
        dtype=np.float32,
    )
    in_lum = 0.299 * inner_rgb_blur[..., 0] + 0.587 * inner_rgb_blur[..., 1] + 0.114 * inner_rgb_blur[..., 2]
    eroded_a = np.asarray(
        Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)),
        dtype=np.float32,
    )
    garment_pale_rim = outer_seam_band & (yy >= int(h * 0.42)) & (lum > 142.0) & (lum < 192.0) & (sat < 26.0) & (in_lum < 118.0)
    alpha = np.where(garment_pale_rim, np.minimum(alpha, eroded_a * 0.35), alpha)

    out = np.concatenate([np.clip(rgb, 0, 255), np.clip(alpha, 0, 255)[..., None]], axis=-1).round().astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def add_warm_rim_light(host_rgba: Image.Image, color=(255, 184, 92), strength=0.46, shift_px=5) -> Image.Image:
    alpha = np.asarray(host_rgba.getchannel("A"), dtype=np.float32) / 255.0
    a_clean = np.where(alpha > 0.35, alpha, 0.0)
    h, _ = alpha.shape
    shifted = np.zeros_like(a_clean)
    shifted[:, shift_px:] = a_clean[:, :-shift_px]
    rim_mask = np.clip(a_clean - shifted, 0.0, 1.0) * a_clean
    rim_im = Image.fromarray((rim_mask * 255.0).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    y_weight = np.clip((yy - 0.15) / 0.15, 0.0, 1.0)
    rim_arr = (np.asarray(rim_im, dtype=np.float32) / 255.0) * strength * y_weight

    rgb = np.asarray(host_rgba.convert("RGB"), dtype=np.float32)
    rim_color = np.array(color, dtype=np.float32)[None, None, :]
    lit = 255.0 - (255.0 - rgb) * (1.0 - rim_arr[..., None] * (rim_color / 255.0))
    out_im = Image.fromarray(np.clip(lit, 0, 255).round().astype(np.uint8), mode="RGB").convert("RGBA")
    out_im.putalpha(host_rgba.getchannel("A"))
    return out_im


def place_host_h(canvas: Image.Image, cut: Image.Image, mode: str, cid: str, split: int = 749,
                 rim_color=None, shift_px=5, offset=(0, 0), mobile_safe_layout=False):
    w, h = canvas.size
    bbox = cut.getchannel("A").getbbox()
    pad_box = (max(0, bbox[0] - 6), max(0, bbox[1] - 6), min(cut.width, bbox[2] + 6), bbox[3])
    padded = decontaminate_cutout(cut.crop(pad_box), cid)
    crop = padded.crop(padded.getchannel("A").getbbox())

    is_wide_g09 = cid in ("M29", "M39", "F29", "F39")
    target_h = 934 if is_wide_g09 else (940 if mode == "B" else 962)
    if mobile_safe_layout:
        target_h = 820
    sc = target_h / crop.height
    if mode == "C2":
        sc = min(sc, (w - split - 20) / crop.width)

    host = resize_premult(crop, (round(crop.width * sc), round(crop.height * sc)))
    if rim_color is not None:
        strength = 0.48 if mode == "B" else (0.38 if mode == "C1" else 0.28)
        host = add_warm_rim_light(host, color=rim_color, strength=strength, shift_px=shift_px)

    if mobile_safe_layout:
        hx = min(w - host.width - 14, round(1000 - host.width / 2))
    elif mode == "C2":
        center_x = split + (w - split) / 2
        hx = max(split + 8, min(w - host.width - 8, round(center_x - host.width / 2)))
    else:
        center_x = 1102 if mode == "A" else 1094
        hx = max(625, min(w - host.width - 14, round(center_x - host.width / 2)))

    sink = 12
    host_seated = host.crop((0, 0, host.width, host.height - sink)) if host.height > 600 else host
    canvas.alpha_composite(host_seated, (hx + offset[0], h - host_seated.height + offset[1]))


def place_host_v(canvas: Image.Image, cut: Image.Image, mode: str, cid: str, v_split: int = 691,
                 rim_color=None, shift_px=5, mobile_safe_layout=False):
    vw, vh = canvas.size
    bbox = cut.getchannel("A").getbbox()
    pad_box = (max(0, bbox[0] - 6), max(0, bbox[1] - 6), min(cut.width, bbox[2] + 6), bbox[3])
    padded = decontaminate_cutout(cut.crop(pad_box), cid)
    crop = padded.crop(padded.getchannel("A").getbbox())

    if mode == "C2":
        target_h = 716
        sc = min(target_h / crop.height, (vw * 0.72) / crop.width)
    elif mode == "C1":
        target_h = 855
        sc = min(target_h / crop.height, (vw * 0.74) / crop.width)
    else:
        target_h = 915
        sc = min(target_h / crop.height, (vw * 0.74) / crop.width)
    if mobile_safe_layout:
        sc = min(sc, (vw - PLAY_COUNT_SAFE_X - 12) / crop.width)

    host = resize_premult(crop, (round(crop.width * sc), round(crop.height * sc)))
    if rim_color is not None:
        strength = 0.48 if mode == "B" else (0.38 if mode == "C1" else 0.28)
        host = add_warm_rim_light(host, color=rim_color, strength=strength, shift_px=shift_px)

    sink = 12
    host_seated = host.crop((0, 0, host.width, host.height - sink)) if host.height > 550 else host
    if mobile_safe_layout:
        hx = vw - host_seated.width - 12
    elif mode == "C2":
        # Shift slightly right of center so bottom-left Douyin play-count zone (x=0..280) stays clear
        hx = max(220, min(vw - host_seated.width - 10, round((vw - host_seated.width) * 0.66)))
    elif cid == "M38" and mode == "A":
        # Shift M38 slightly right on 3:4 vertical so raised left-screen elbow leaves 100% of green badge visible
        hx = vw - host_seated.width + 24
    else:
        hx = max(250, vw - host_seated.width - 12)
    canvas.alpha_composite(host_seated, (hx, vh - host_seated.height))


def vis_width(text: str) -> float:
    return sum(0.6 if c.isascii() else 1.0 for c in "".join(text.split()))


def mean_luma(im: Image.Image) -> float:
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    return float((0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]).mean())


def adjust_bg_exposure(bg_rgba: Image.Image, gain: float) -> Image.Image:
    """Adjust background plate exposure in warm linear-ish space without touching alpha."""
    if abs(gain - 1.0) < 1e-3:
        return bg_rgba.copy()
    arr = np.asarray(bg_rgba, dtype=np.float32).copy()
    rgb = np.clip(arr[..., :3] / 255.0, 0.0, 1.0)
    if gain > 1.0:
        gamma = max(0.42, 1.0 / (1.0 + 0.72 * (gain - 1.0)))
        lift = min(0.18, 0.06 * (gain - 1.0))
        warm = np.array([1.03, 1.00, 0.96], dtype=np.float32)
        out_rgb = np.clip((rgb ** gamma) * (1.0 - lift) + lift * warm, 0.0, 1.0) * 255.0
    else:
        gamma = min(2.20, 1.0 / max(0.25, gain))
        out_rgb = np.clip((rgb ** gamma) * max(0.35, gain ** 0.35), 0.0, 1.0) * 255.0
    arr[..., :3] = out_rgb
    return Image.fromarray(np.clip(arr, 0, 255).round().astype(np.uint8), mode="RGBA")


def compose_with_luma_band(
    bg_plate: Image.Image,
    fg_layer: Image.Image,
    lo: float,
    hi: float,
    ideal: float,
) -> Image.Image:
    """Tune ONLY background plate exposure so final composited RGB mean_Y lands inside [lo, hi]."""
    probe = bg_plate.copy()
    probe.alpha_composite(fg_layer)
    cur = mean_luma(probe)
    if lo <= cur <= hi:
        return probe.convert("RGB")
    lo_g, hi_g = (1.0, 3.6) if cur < lo else (0.28, 1.0)
    best_im = probe.convert("RGB")
    best_err = abs(cur - ideal)
    for _ in range(10):
        mid = 0.5 * (lo_g + hi_g)
        cand = adjust_bg_exposure(bg_plate, mid)
        cand.alpha_composite(fg_layer)
        y = mean_luma(cand)
        err = abs(y - ideal)
        if err < best_err:
            best_err = err
            best_im = cand.convert("RGB")
        if lo <= y <= hi and err <= 2.5:
            return cand.convert("RGB")
        if y < ideal:
            lo_g = mid
        else:
            hi_g = mid
    return best_im


def render_overlay(html_body: str, out_png: Path, size: tuple[int, int], font_scale: float = 1.0,
                   hl_left_h: int = 328, mobile_safe_layout: bool = False) -> Image.Image:
    browser = find_browser()
    w, h = size
    vert = h > w
    safe_gutter = 0
    if mobile_safe_layout and not vert:
        safe_gutter = (w - h * 3 // 4) // 2 + 25
        hl_left_h = max(hl_left_h, safe_gutter)
    badge_right = 36 if vert else max(40, safe_gutter)
    split_headline_left = hl_left_h if safe_gutter else max(48, min(hl_left_h, 318))
    f1 = round((102 if vert else 84) * font_scale)
    f2 = round((104 if vert else 86) * font_scale)
    f1_c2 = round(82 * font_scale)
    f2_c2 = round(84 * font_scale)
    stroke_px = max(8, round((11 if vert else 9.5) * font_scale))
    safe_subhook_css = """
      .hl-sub { max-width:450px; white-space:normal; overflow-wrap:anywhere; }
      .hl.c2h .hl-sub { max-width:395px; }
    """ if mobile_safe_layout and not vert else ""
    html_file = out_png.with_suffix(".html")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      html,body {{ width:{w}px; height:{h}px; overflow:hidden; background:transparent; font-family:'Noto Sans SC','Microsoft YaHei UI',sans-serif; }}
      .canvas {{ position:relative; width:{w}px; height:{h}px; }}
      .tag-tr {{
        position:absolute; right:{badge_right}px; top:30px;
        height:{38 if vert else 36}px;
        background:rgba(18,16,15,0.82); backdrop-filter:blur(8px);
        border:1.5px solid rgba(255,255,255,0.20); color:#F8FAFC;
        font-size:{21 if vert else 20}px; font-weight:800; padding:0 15px; border-radius:999px;
        display:flex; align-items:center; gap:8px; white-space:nowrap; box-shadow:0 6px 18px rgba(0,0,0,0.36);
      }}
      .dot-probe {{ width:11px; height:11px; border-radius:999px; background:#FFB23E; display:inline-block; }}
      .dot-case {{ width:11px; height:11px; border-radius:999px; background:#FF5A36; display:inline-block; }}
      .dot-tech {{ width:11px; height:11px; border-radius:4px; background:#3B82F6; display:inline-block; }}
      .hl {{ position:absolute; left:{48 if vert else hl_left_h}px; top:{100 if vert else 118}px; display:flex; flex-direction:column; gap:12px; }}
      .hl.c2h {{ left:{split_headline_left}px; top:96px; }}
      .hl.c2v {{ left:48px; top:88px; }}
      .hl-line1 {{
        font-size:{f1}px; font-weight:900; line-height:1.08;
        color:#FFFFFF; letter-spacing:-2px; white-space:nowrap;
        -webkit-text-stroke:{stroke_px}px #16110E; paint-order:stroke fill;
        filter:drop-shadow(0 8px 16px rgba(0,0,0,0.72));
      }}
      .hl-line2 {{
        font-size:{f2}px; font-weight:900; line-height:1.08;
        color:#FFD633; letter-spacing:-2px; white-space:nowrap;
        -webkit-text-stroke:{stroke_px}px #1A120D; paint-order:stroke fill;
        filter:drop-shadow(0 8px 18px rgba(0,0,0,0.74));
      }}
      .hl.c2h .hl-line1 {{ font-size:{f1_c2}px; -webkit-text-stroke:{max(8, stroke_px - 1)}px #16110E; }}
      .hl.c2h .hl-line2 {{ font-size:{f2_c2}px; -webkit-text-stroke:{max(8, stroke_px - 1)}px #1A120D; }}
      .hl-em1 {{ color:#FFD633; }}
      .hl-em2 {{ color:#FFF7CC; }}
      .hl-sub {{
        margin-top:6px; width:fit-content;
        background:rgba(18,14,12,0.78); backdrop-filter:blur(8px);
        border:1.5px solid rgba(255,214,51,0.36); border-radius:999px;
        padding:{9 if vert else 8}px {22 if vert else 20}px;
        color:#F7F1E5; font-size:{31 if vert else 30}px; font-weight:700;
        letter-spacing:0.5px; white-space:nowrap;
        box-shadow:0 10px 24px rgba(0,0,0,0.46);
      }}
      {safe_subhook_css}
    </style></head><body><div class="canvas">{html_body}</div></body></html>"""
    html_file.write_text(doc, encoding="utf-8")
    subprocess.run([
        browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--user-data-dir={out_png.parent / 'profile'}", "--no-first-run",
        "--disable-background-networking", "--disable-component-update",
        "--default-background-color=00000000", f"--window-size={w},{h}",
        f"--screenshot={out_png}", html_file.as_uri(),
    ], check=True, timeout=60, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    im = Image.open(out_png).convert("RGBA")
    html_file.unlink(missing_ok=True)
    out_png.unlink(missing_ok=True)
    return im


def marked(line: str, highlight: str, line_idx: int = 0) -> str:
    if not highlight:
        return escape(line)
    if line.count(highlight) != 1:
        raise ValueError("Each highlight must occur once in its cover line")
    before, after = line.split(highlight)
    cls = "hl-em1" if line_idx == 0 else "hl-em2"
    return escape(before) + f'<span class="{cls}">' + escape(highlight) + "</span>" + escape(after)


def render_pair(recipe, recipe_dir, work, pack):
    covers = pack["covers"]
    mode = {"A_studio_card":"A", "B_story_dof":"B", "C_split_world":"C2",
            "C1_soft_cinema":"C1", "C2_hard_split":"C2"}.get(covers["cover_mode"])
    lines = covers["cover_text_lines"]
    highlights = recipe.get("highlights", ["", ""])
    if len(lines) != 2 or len(highlights) != 2:
        raise ValueError("Supply two cover lines and two optional highlights")
    l1_html = marked(lines[0], highlights[0], 0).strip()
    l2_html = marked(lines[1], highlights[1], 1).strip()
    max_vw = max(vis_width(lines[0]), vis_width(lines[1]))
    font_scale_v = min(1.0, 8.6 / max(max_vw, 1.0))
    mobile_safe_layout = pack["track"] == "story_host" and recipe.get("mobile_safe_layout") is True
    if mobile_safe_layout:
        max_vis_h = 4.6 if mode == "C2" else 5.4
        hl_left_h = 0
    else:
        max_vis_h = 5.2 if mode == "C2" else 8.8
        hl_left_h = int(recipe.get("hl_left_4x3", 58 if mode == "C2" else 326))
    font_scale_h = min(1.0, max_vis_h / max(max_vw, 1.0))
    subhook = str(recipe.get("subhook", "") or covers.get("subhook", "")).strip()
    sub_html = f'<div class="hl-sub">{escape(subhook)}</div>' if subhook else ""
    b_text = escape(recipe["badge"])
    dy_luma = tuple(recipe.get("douyin_luma_band", (64.0, 92.0, 80.0)))
    xhs_luma = tuple(recipe.get("xhs_luma_band", (88.0, 112.0, 98.0)))
    if pack["track"] == "mastermind_desk":
        if covers["cover_mode"] not in ("minimal_high_contrast_type", "whiteboard_logic_card", "zoomed_screen_capture", "mac_angle_photo"):
            raise ValueError("Unknown technical-track cover mode")
        out_map = {}
        for key, size, f_scale in (("4x3", SIZE_H, font_scale_h), ("3x4", SIZE_V, font_scale_v)):
            path = recipe.get("plate_" + key)
            if path:
                with Image.open(recipe_dir / path) as source:
                    if source.size != size:
                        raise ValueError(f"Technical-track base artwork requires {size}: {path}")
                    bg = source.convert("RGBA")
            elif covers["cover_mode"] == "minimal_high_contrast_type":
                bg = Image.new("RGBA", size, "#121418")
            else:
                raise ValueError(f"Supply plate_{key} for this cover mode")
            overlay = (f'<div class="tag-tr"><span class="dot-tech"></span>{b_text}</div>'
                       f'<div class="hl"><div class="hl-line1">{l1_html}</div><div class="hl-line2">{l2_html}</div>{sub_html}</div>')
            ov = render_overlay(overlay, work / f"overlay_{key}.png", size, font_scale=f_scale)
            merged = bg.copy()
            merged.alpha_composite(ov)
            out_map[key] = merged.convert("RGB")
            if key == "3x4":
                xhs_plate = recipe.get("plate_xhs_3x4")
                if xhs_plate:
                    with Image.open(recipe_dir / xhs_plate) as xsrc:
                        xbg = xsrc.convert("RGBA")
                    xbg.alpha_composite(ov)
                    out_map["xhs_3x4"] = xbg.convert("RGB")
                else:
                    out_map["xhs_3x4"] = compose_with_luma_band(bg, ov, *xhs_luma)
        return out_map["4x3"], out_map["3x4"], out_map["xhs_3x4"]
    if not mode or pack["track"] != "story_host":
        raise ValueError("Unknown host-track cover mode")
    dot_cls = {"probe":"dot-probe", "case":"dot-case"}[recipe["series"]]
    focus_h, focus_v = recipe.get("focus_4x3", (.5,.5)), recipe.get("focus_3x4", (.5,.5))
    rim_rgb = tuple(recipe.get("rim_rgb",(255,186,94)))
    offset_h = recipe.get("host_offset_4x3", (0, 0))
    host_path = (recipe_dir / recipe["host"]).resolve(strict=True)
    if host_path.stem != covers["host_cutout_id"]:
        raise ValueError(f"Host asset differs from publish pack: {host_path.name}")
    with Image.open(host_path) as asset:
        if asset.mode != "RGBA" or asset.getchannel("A").getextrema() != (0,255):
            raise ValueError("The selected host portrait must have a real transparent background")
        cut_im = asset.copy()
    cid=host_path.stem.split("_")[0]
    scene = Image.open(recipe_dir / recipe["scene"]).convert("RGB") if mode in ("B","C1","C2") else None
    shelf = Image.open(recipe_dir / recipe["studio"]).convert("RGB") if mode in ("A","C2") else None
    if shelf is not None and recipe.get("studio_crop"):
        shelf = shelf.crop(tuple(recipe["studio_crop"]))
    # --- 1) Horizontal 4:3 (1440x1080) ---
    w, h = SIZE_H
    split_h = round(w * 0.52)  # 749px
    rim_shift = {"A": 4, "B": 5, "C1": 5, "C2": 3}[mode]
    fg_h = Image.new("RGBA", SIZE_H, (0, 0, 0, 0))
    if mode == "A":
        bg_h = fit(shelf, SIZE_H, focus_h).filter(ImageFilter.GaussianBlur(3.2))
        bg_h = Image.blend(bg_h, Image.new("RGB", SIZE_H, (18, 15, 13)), 0.18).convert("RGBA")
        title_shade(bg_h, h * 0.44, 0.52)
        # CRITICAL: Composite UI card BEFORE presenter so open hand/fingers never get sliced by card!
        ui_h = Image.open(recipe_dir / recipe["ui_4x3"]).convert("RGBA")
        fg_h.alpha_composite(ui_h)
    elif mode == "B":
        bg_h = fit(scene, SIZE_H, focus_h).filter(ImageFilter.GaussianBlur(9.5))
        bg_h = Image.blend(bg_h, Image.new("RGB", SIZE_H, (20, 15, 12)), 0.24).convert("RGBA")
        title_shade(bg_h, h * 0.48, 0.64)
        right_sh = profile_mask(SIZE_H, horizontal=lambda px: 0.32 * ease((px / w - 0.44) / 0.56))
        bg_h.paste("#18120D", mask=right_sh)
    elif mode == "C1":
        base_c1 = Image.new("RGBA", SIZE_H, (28, 22, 18, 255))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dist2 = ((xx - w * 0.78) / (w * 0.30)) ** 2 + ((yy - h * 0.49) / (h * 0.46)) ** 2
        glow = np.exp(-dist2 * 1.20)[..., None]
        arr_c1 = np.clip(np.asarray(base_c1.convert("RGB"), dtype=np.float32) + glow * np.array((196, 118, 52), dtype=np.float32) * 0.52, 0, 255)
        bg_h = Image.fromarray(arr_c1.astype(np.uint8), mode="RGB").convert("RGBA")
        span = 960
        left_p = fit(scene, (span, h), focus_h).filter(ImageFilter.GaussianBlur(5.5))
        blend = profile_mask((span, h), horizontal=lambda px: 1.0 - ease((px - 620) / (span - 620)))
        bg_h.paste(left_p, (0, 0), blend)
        t_m = profile_mask(SIZE_H, horizontal=lambda x: 1.0 - ease((x / w - 0.48) / 0.30), vertical=lambda y: 0.66 * (1.0 - ease(y / (h * 0.45))))
        bg_h.paste("#18120E", mask=t_m)
    elif mode == "C2":
        left_im = fit(scene, (split_h, h), focus_h).convert("RGBA")
        title_shade(left_im, h * 0.46, 0.68)
        right_rgb = fit(shelf, (w - split_h, h), (0.55, 0.50)).filter(ImageFilter.GaussianBlur(2.8))
        right_rgb = Image.blend(right_rgb, Image.new("RGB", right_rgb.size, (18, 15, 14)), 0.16)
        bg_h = Image.new("RGBA", SIZE_H)
        bg_h.paste(left_im, (0, 0))
        bg_h.paste(right_rgb, (split_h, 0))

    place_host_h(fg_h, cut_im, mode, cid=cid, split=split_h, rim_color=rim_rgb, shift_px=rim_shift,
                 offset=offset_h, mobile_safe_layout=mobile_safe_layout)
    if mode == "C2":
        divider_layer = bg_h if mobile_safe_layout else fg_h
        ImageDraw.Draw(divider_layer).line((split_h, 0, split_h, h), fill="#F7F2EA", width=5)

    hl_cls_h = "hl c2h" if mode == "C2" else "hl"
    html_h = f"""
      <div class="tag-tr"><span class="{dot_cls}"></span>{b_text}</div>
      <div class="{hl_cls_h}"><div class="hl-line1">{l1_html}</div><div class="hl-line2">{l2_html}</div>{sub_html}</div>
    """
    ov_h = render_overlay(html_h, work / "overlay_h.png", SIZE_H, font_scale=font_scale_h,
                          hl_left_h=hl_left_h, mobile_safe_layout=mobile_safe_layout)
    fg_h.alpha_composite(ov_h)
    im_h = compose_with_luma_band(bg_h, fg_h, *dy_luma)

    # --- 2) Vertical 3:4 (1080x1440) for Douyin (60-95) & Xiaohongshu (85-115) ---
    vw, vh = SIZE_V
    v_split = round(vh * 0.48)  # 691px
    fg_v = Image.new("RGBA", SIZE_V, (0, 0, 0, 0))
    if mode == "A":
        bg_v = fit(shelf, SIZE_V, focus_v).filter(ImageFilter.GaussianBlur(3.4))
        bg_v = Image.blend(bg_v, Image.new("RGB", SIZE_V, (18, 15, 13)), 0.20).convert("RGBA")
        title_shade(bg_v, vh * 0.36, 0.56)
        # Composite UI card BEFORE presenter on 3:4 vertical as well!
        ui_v = Image.open(recipe_dir / recipe["ui_3x4"]).convert("RGBA")
        fg_v.alpha_composite(ui_v)
    elif mode == "B":
        bg_v = fit(scene, SIZE_V, focus_v).filter(ImageFilter.GaussianBlur(9.5))
        bg_v = Image.blend(bg_v, Image.new("RGB", SIZE_V, (20, 15, 12)), 0.26).convert("RGBA")
        title_shade(bg_v, vh * 0.38, 0.64)
    elif mode == "C1":
        base_v1 = Image.new("RGBA", SIZE_V, (28, 22, 18, 255))
        yy, xx = np.mgrid[0:vh, 0:vw].astype(np.float32)
        dist2 = ((xx - vw * 0.68) / (vw * 0.46)) ** 2 + ((yy - vh * 0.72) / (vh * 0.32)) ** 2
        glow = np.exp(-dist2 * 1.20)[..., None]
        arr_v1 = np.clip(np.asarray(base_v1.convert("RGB"), dtype=np.float32) + glow * np.array((196, 118, 52), dtype=np.float32) * 0.52, 0, 255)
        bg_v = Image.fromarray(arr_v1.astype(np.uint8), mode="RGB").convert("RGBA")
        span_y = 900
        top_st = fit(scene, (vw, span_y), focus_v).filter(ImageFilter.GaussianBlur(5.5))
        v_bl = profile_mask((vw, span_y), vertical=lambda py: 1.0 - ease((py - 560) / (span_y - 560)))
        bg_v.paste(top_st, (0, 0), v_bl)
        title_shade(bg_v, vh * 0.34, 0.66)
    elif mode == "C2":
        top_im = fit(scene, (vw, v_split), focus_v).convert("RGBA")
        title_shade(top_im, v_split * 0.68, 0.68)
        bot_im = fit(shelf, (vw, vh - v_split), (0.50, 0.50)).filter(ImageFilter.GaussianBlur(2.8))
        bot_im = Image.blend(bot_im, Image.new("RGB", bot_im.size, (18, 15, 14)), 0.16)
        bg_v = Image.new("RGBA", SIZE_V)
        bg_v.paste(top_im, (0, 0))
        bg_v.paste(bot_im, (0, v_split))

    place_host_v(fg_v, cut_im, mode, cid=cid, rim_color=rim_rgb, shift_px=rim_shift, mobile_safe_layout=mobile_safe_layout)
    if mode == "C2":
        ImageDraw.Draw(fg_v).line((0, v_split, vw, v_split), fill="#F7F2EA", width=5)

    hl_cls_v = "hl c2v" if mode == "C2" else "hl"
    html_v = f"""
      <div class="tag-tr"><span class="{dot_cls}"></span>{b_text}</div>
      <div class="{hl_cls_v}"><div class="hl-line1">{l1_html}</div><div class="hl-line2">{l2_html}</div>{sub_html}</div>
    """
    ov_v = render_overlay(html_v, work / "overlay_v.png", SIZE_V, font_scale=font_scale_v)
    fg_v.alpha_composite(ov_v)
    im_v = compose_with_luma_band(bg_v, fg_v, *dy_luma)
    im_xhs_v = compose_with_luma_band(bg_v, fg_v, *xhs_luma)

    return im_h, im_v, im_xhs_v


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True, help="Use an empty directory for new proofs.")
    args=parser.parse_args()
    recipe_path=args.recipe.resolve(strict=True)
    recipe=json.loads(recipe_path.read_text(encoding="utf-8-sig"))
    pack=json.loads((recipe_path.parent / recipe["publish_pack"]).read_text(encoding="utf-8-sig"))
    out=args.output_dir.resolve()
    out.mkdir(exist_ok=True, parents=True)
    if any(out.iterdir()):
        parser.error("--output-dir must be empty to preserve approved files")
    with TemporaryDirectory(dir=out) as tmp:
        horizontal, vertical, xhs_vertical = render_pair(recipe, recipe_path.parent, Path(tmp), pack)
        outputs = (("4x3.jpg", horizontal), ("3x4.jpg", vertical), ("xhs_3x4.jpg", xhs_vertical))
        for name, image in outputs:
            image.save(Path(tmp)/name, quality=96, subsampling=0, optimize=True)
        for name, _ in outputs:
            (Path(tmp)/name).rename(out/name)
    print(f"{out / '3x4.jpg'} (mean_Y={mean_luma(vertical):.1f})")
    print(f"{out / '4x3.jpg'} (mean_Y={mean_luma(horizontal):.1f})")
    print(f"{out / 'xhs_3x4.jpg'} (mean_Y={mean_luma(xhs_vertical):.1f})")


if __name__ == "__main__":
    main()
