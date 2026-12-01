#!/usr/bin/env python3
"""Generate ZeroOne OS 17 60fps Dynamic Monet Bootanimation (AMOLED Dark + Pure White).

Matches zeroone-bootanim-prototype.html (Default style: Fluid Capsule — Dynamic Island 2.0 DNA):
  - part0 (100f @ 60fps): Elastic obsidian pill with Monet gradient rim & dual dots stretches and
                          splits into sculpted '01.' monogram + expressive 'ZeroOne / OS 17'
                          wordmark + Fluid Pill shimmer bar.
  - part1 ( 96f @ 60fps): Seamless orbiting Monet glow around '0' + diagonal specular shimmer +
                          rhythmic Monet dot pulse + continuous Fluid Pill shimmer glide.
  - part2 ( 36f @ 60fps): Clean scale-up & dissolve handoff into the lockscreen.

Outputs exact Android BootAnimation Dynamic Monet RGBA channel masks matching BootAnimationShaders.h:
  - R channel = color0 (Monet primary accent, start #6C8CFF)
  - G channel = color1 (Monet secondary accent, start #C084FC)
  - B, A      = neutral luminance when all 4 channels >= 0.05 (useWhiteMask=1)
"""

import io
import math
import os
import sys
import zipfile
from multiprocessing import Pool, cpu_count

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 2160
FPS = 60

N_PART0 = 100
N_PART1 = 96
N_PART2 = 36

# ZeroOne Signature Indigo / Violet before wallpaper Monet colors fade in
START_C0_HEX = "#6C8CFF"
START_C1_HEX = "#C084FC"
START_C2_HEX = "#000000"
START_C3_HEX = "#000000"

# Active central region covering monogram, scallop/ribbons, wordmark, and pill bar
ROI_X0, ROI_X1 = 100, 980
ROI_Y0, ROI_Y1 = 500, 1580
RW = ROI_X1 - ROI_X0
RH = ROI_Y1 - ROI_Y0

_GX, _GY = np.meshgrid(
    np.arange(ROI_X0, ROI_X1, dtype=np.float32),
    np.arange(ROI_Y0, ROI_Y1, dtype=np.float32),
)

# Shared sculpted "01." monogram geometry (centered around CX=540, CY=980)
CX = 540.0
CY = 980.0
ZERO_X = 462.0
ZERO_HW = 78.0
ZERO_HH = 126.0
STROKE_H = 17.25  # 34.5px crisp bold expressive stroke (matches HTML 11.5px @ 3x)
ONE_X = 636.0
DOT_X = 690.0
DOT_Y = CY + ZERO_HH - 19.5
DOT_R = 19.5

TAU = 2.0 * math.pi


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_cubic(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t):
    t = clamp(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_quint(t):
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 5


def spring_out(t, omega=9.5, zeta=0.64):
    t = clamp(t)
    if t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    wd = omega * math.sqrt(max(1e-6, 1.0 - zeta * zeta))
    val = 1.0 - math.exp(-zeta * omega * t) * (
        math.cos(wd * t) + (zeta * omega / wd) * math.sin(wd * t)
    )
    end_val = 1.0 - math.exp(-zeta * omega) * (
        math.cos(wd) + (zeta * omega / wd) * math.sin(wd)
    )
    return val / end_val


def sd_circle(px, py, cx, cy, r):
    return np.hypot(px - cx, py - cy) - r


def sd_segment(px, py, ax, ay, bx, by):
    pax = px - ax
    pay = py - ay
    bax = bx - ax
    bay = by - ay
    h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-9), 0.0, 1.0)
    return np.hypot(pax - bax * h, pay - bay * h)


def sd_stadium(px, py, cx, cy, half_w, half_h):
    """Vertical or horizontal capsule (stadium) SDF centered at (cx, cy)."""
    if half_h >= half_w:
        r = half_w
        seg_half = max(0.0, half_h - r)
        dx = px - cx
        dy = np.clip(py - cy, -seg_half, seg_half)
        return np.hypot(dx, (py - cy) - dy) - r
    r = half_h
    seg_half = max(0.0, half_w - r)
    dx = np.clip(px - cx, -seg_half, seg_half)
    dy = py - cy
    return np.hypot((px - cx) - dx, dy) - r


def stadium_angle_norm(px, py, cx, cy):
    """Normalized clockwise angle in [0, 1) starting from top (12 o'clock)."""
    ang = np.arctan2(px - cx, -(py - cy))
    return np.mod(ang / TAU, 1.0)


def sd_box(px, py, cx, cy, hw, hh, r=0.0):
    qx = np.abs(px - cx) - (hw - r)
    qy = np.abs(py - cy) - (hh - r)
    outside = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return outside + inside - r


def aa_fill(sd, feather=1.4):
    return np.clip(0.5 - sd / feather, 0.0, 1.0)


def aa_stroke(sd, half_thickness, feather=1.4):
    return aa_fill(np.abs(sd) - half_thickness, feather)


def glow(px, py, cx, cy, sigma, amount):
    return np.exp(-((px - cx) ** 2 + (py - cy) ** 2) / (sigma * sigma)) * amount


def _load_font(size_px, weight=700):
    candidates = [
        os.environ.get("ZEROONE_FONT_PATH", ""),
        os.path.expanduser("~/zeroone-os-17/external/google-fonts/google-sans-flex/GoogleSansFlex-Regular.ttf"),
        "/serverhive5/fxrds15/zeroone-os-17/external/google-fonts/google-sans-flex/GoogleSansFlex-Regular.ttf",
        os.path.expanduser("~/zeroone-os-17/external/roboto-flex-fonts/RobotoFlex-Regular.ttf"),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            try:
                font = ImageFont.truetype(path, size_px)
                try:
                    axes = font.get_variation_axes()
                    vals = []
                    for ax in axes:
                        name = ax.get("name", b"").decode("utf-8", "ignore").lower()
                        if "weight" in name or name == "wght":
                            vals.append(max(ax["minimum"], min(ax["maximum"], weight)))
                        else:
                            vals.append(ax["default"])
                    if vals:
                        font.set_variation_by_axes(vals)
                except Exception:
                    pass
                return font
            except Exception:
                continue
    return ImageFont.load_default()


def _render_text_mask(text, size_px, weight=700, tracking_px=0.0):
    """Render crisp 2x supersampled grayscale mask [0..1] for centered text."""
    scale = 2
    font = _load_font(int(size_px * scale), weight=weight)
    dummy = Image.new("L", (16, 16), 0)
    d = ImageDraw.Draw(dummy)
    chars = list(text)
    advances = []
    max_h = 0
    for ch in chars:
        bb = d.textbbox((0, 0), ch, font=font)
        w_c = max(1, int(round(d.textlength(ch, font=font))))
        advances.append((ch, w_c, bb))
        max_h = max(max_h, bb[3] - bb[1])

    pad = 24
    track_s = tracking_px * scale
    total_w = int(round(sum(a[1] for a in advances) + track_s * max(0, len(chars) - 1))) + pad * 2
    total_h = int(size_px * scale * 1.6) + pad * 2
    img = Image.new("L", (total_w, total_h), 0)
    draw = ImageDraw.Draw(img)
    x = float(pad)
    y = float(pad)
    for ch, w_c, _ in advances:
        draw.text((x, y), ch, fill=255, font=font)
        x += w_c + track_s

    bbox = img.getbbox()
    if not bbox:
        return np.zeros((1, 1), dtype=np.float32)
    cropped = img.crop((max(0, bbox[0] - 4), max(0, bbox[1] - 4), min(total_w, bbox[2] + 4), min(total_h, bbox[3] + 4)))
    out_w = max(1, cropped.width // scale)
    out_h = max(1, cropped.height // scale)
    resized = cropped.resize((out_w, out_h), Image.Resampling.LANCZOS)
    return (np.asarray(resized, dtype=np.float32) / 255.0)


# Pre-rendered expressive "ZeroOne" + "OS 17" masks
_TITLE_MASK = _render_text_mask("ZeroOne", size_px=64, weight=700, tracking_px=-0.5)
_SUBTITLE_MASK = _render_text_mask("OS 17", size_px=27, weight=600, tracking_px=4.5)


def blit_centered(target, mask, cx, cy, gain=1.0):
    if gain <= 0.004:
        return
    mh, mw = mask.shape
    x0 = int(round(cx - mw * 0.5)) - ROI_X0
    y0 = int(round(cy - mh * 0.5)) - ROI_Y0
    x1 = x0 + mw
    y1 = y0 + mh
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    sx1 = mw - max(0, x1 - RW)
    sy1 = mh - max(0, y1 - RH)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    dx1 = min(RW, x1)
    dy1 = min(RH, y1)
    if dx1 > dx0 and dy1 > dy0:
        region = target[dy0:dy1, dx0:dx1]
        np.maximum(region, mask[sy0:sy1, sx0:sx1] * gain, out=region)


def scaled_grid(scale, cx=CX, cy=CY):
    if abs(scale - 1.0) < 1e-4:
        return _GX, _GY
    return cx + (_GX - cx) / scale, cy + (_GY - cy) / scale


def draw_monogram(
    neutral,
    c0,
    c1,
    glow0=None,
    glow1=None,
    scale=1.0,
    alpha=1.0,
    zero_progress=1.0,
    one_progress=1.0,
    dot_progress=1.0,
    dot_scale=1.0,
    split_x=1.0,
    glow_strength=0.22,
    shimmer_pos=-1.0,
):
    """Draw the redesigned sculpted ZeroOne '01.' monogram matching zeroone-bootanim-prototype.html."""
    if glow0 is None:
        glow0 = np.zeros_like(c0)
    if glow1 is None:
        glow1 = np.zeros_like(c1)
    if alpha <= 0.004:
        return neutral, c0, c1, glow0, glow1

    px, py = scaled_grid(scale)

    # Soft Monet ambient halo behind monogram (OLED dark mode only; kept separate so white mode stays razor-sharp)
    if glow_strength > 0.005:
        h0 = glow(px, py, CX - 28.0, CY - 22.0, 220.0, glow_strength * alpha)
        h1 = glow(px, py, CX + 40.0, CY + 22.0, 210.0, glow_strength * 0.72 * alpha)
        glow0 = np.maximum(glow0, h0)
        glow1 = np.maximum(glow1, h1)

    zero_x = lerp(CX, ZERO_X, split_x)
    one_x = lerp(CX, ONE_X, split_x)
    dot_x = lerp(CX, DOT_X, split_x)

    # 1. Sculpted '0' stadium capsule
    zero_mask = None
    if zero_progress > 0.01:
        d_zero = sd_stadium(px, py, zero_x, CY, ZERO_HW, ZERO_HH)
        ring = aa_stroke(d_zero, STROKE_H, 1.45 * max(0.7, scale))
        if zero_progress < 0.995:
            ang = stadium_angle_norm(px, py, zero_x, CY)
            ring = ring * np.clip((zero_progress - ang) / 0.025, 0.0, 1.0)
        zero_mask = ring * alpha
        neutral = np.maximum(neutral, zero_mask)

    # 2. Crisp geometric '1' stem + angled top spur
    one_mask = None
    if one_progress > 0.01:
        top_y = CY - ZERO_HH + STROKE_H
        bot_y = CY + ZERO_HH - STROKE_H
        cur_bot = lerp(top_y, bot_y, ease_out_cubic(one_progress))
        d_stem = sd_segment(px, py, one_x, top_y, one_x, cur_bot)
        spur_t = ease_out_cubic(clamp((one_progress - 0.10) / 0.60))
        if spur_t > 0.01:
            d_spur = sd_segment(px, py, one_x, top_y, one_x - 45.0 * spur_t, top_y + 36.0 * spur_t)
            d_one = np.minimum(d_stem, d_spur)
        else:
            d_one = d_stem
        one_mask = aa_fill(d_one - STROKE_H, 1.45 * max(0.7, scale)) * alpha * clamp(one_progress * 1.4)
        neutral = np.maximum(neutral, one_mask)

    # Optional diagonal prism specular sweep across '01'
    if 0.0 <= shimmer_pos <= 1.0:
        sx = lerp(CX - 270.0, CX + 270.0, shimmer_pos)
        diag = (px - sx) * 0.85 + (py - CY) * 0.52
        band = np.exp(-((diag / 52.0) ** 2))
        if zero_mask is not None:
            c0 = np.maximum(c0, zero_mask * band * 0.95)
            c1 = np.maximum(c1, zero_mask * band * 0.35)
        if one_mask is not None:
            c1 = np.maximum(c1, one_mask * band * 0.95)
            c0 = np.maximum(c0, one_mask * band * 0.35)

    # 3. Signature Monet orb dot beside foot of '1'
    if dot_progress > 0.01 and dot_scale > 0.01:
        r = DOT_R * dot_scale * clamp(dot_progress)
        d_dot = sd_circle(px, py, dot_x, DOT_Y, r)
        dot_mask = aa_fill(d_dot, 1.35) * alpha
        # Dual-tone Monet gradient across the orb (c0 top-left -> c1 bottom-right)
        grad_t = np.clip(((px - dot_x) + (py - DOT_Y)) / (3.2 * max(r, 1.0)) + 0.5, 0.0, 1.0)
        c0 = np.maximum(c0, dot_mask * (1.0 - grad_t * 0.68))
        c1 = np.maximum(c1, dot_mask * (0.32 + grad_t * 0.68))
        # Soft luminous bloom around orb (AMOLED dark mode only)
        glow1 = np.maximum(glow1, glow(px, py, dot_x, DOT_Y, r * 2.6, 0.52 * alpha * clamp(dot_progress)))
        glow0 = np.maximum(glow0, glow(px, py, dot_x, DOT_Y, r * 2.2, 0.24 * alpha * clamp(dot_progress)))

    return neutral, c0, c1, glow0, glow1


def draw_wordmark_and_pill(neutral, c0, c1, t_reveal, alpha, loop_phase, y_base=1256.0):
    """Draw expressive 'ZeroOne' + 'OS 17' + sleek Fluid Pill shimmer bar underneath."""
    if t_reveal <= 0.01 or alpha <= 0.01:
        return neutral, c0, c1

    ease = ease_out_cubic(t_reveal)
    eff_alpha = ease * alpha
    dy = (1.0 - ease) * 34.0

    # 'ZeroOne' title + 'OS 17' tag
    blit_centered(neutral, _TITLE_MASK, CX, y_base + dy, gain=0.95 * eff_alpha)
    blit_centered(neutral, _SUBTITLE_MASK, CX, y_base + 58.0 + dy, gain=0.52 * eff_alpha)

    # Fluid Pill shimmer track (216px wide x 10px high, echoes Dynamic Island pill DNA)
    bar_hw = 108.0
    bar_hh = 5.0
    bar_y = y_base + 108.0 + dy
    d_track = sd_box(_GX, _GY, CX, bar_y, bar_hw, bar_hh, bar_hh)
    track_mask = aa_fill(d_track, 1.25)
    neutral = np.maximum(neutral, track_mask * 0.16 * eff_alpha)

    # Gliding Monet capsule highlight inside track
    travel = ease_in_out_cubic(loop_phase % 1.0)
    pill_hw = 44.0
    pill_cx = lerp(CX - bar_hw - pill_hw * 0.8, CX + bar_hw + pill_hw * 0.8, travel)
    d_pill = sd_box(_GX, _GY, pill_cx, bar_y, pill_hw, bar_hh, bar_hh)
    pill_mask = aa_fill(d_pill, 1.25) * track_mask * eff_alpha
    bx = np.clip((_GX - (pill_cx - pill_hw)) / (2.0 * pill_hw + 1e-6), 0.0, 1.0)
    c0 = np.maximum(c0, pill_mask * (1.0 - bx * 0.72) * 0.96)
    c1 = np.maximum(c1, pill_mask * (0.28 + bx * 0.72) * 0.96)

    return neutral, c0, c1


def compose_monet_rgba(neutral, c0, c1, glow0=None, glow1=None, light=False):
    """Encode neutral [0..1] + crisp Monet c0/c1 + OLED glow0/glow1 into BootAnimationShaders.h RGBA."""
    neutral = np.clip(neutral, 0.0, 1.0)
    if not light:
        if glow0 is not None:
            c0 = np.maximum(c0, glow0)
        if glow1 is not None:
            c1 = np.maximum(c1, glow1)
        c0 = np.clip(c0, 0.0, 1.0)
        c1 = np.clip(c1, 0.0, 1.0)
        c_strength = np.maximum(c0, c1)
        # Pure AMOLED Black (#000000) background: (0,0,0,0).
        w = np.where(neutral >= 0.055, neutral, 0.0)
        use_color = (w == 0.0) | (c_strength > w * 0.58)
        r = np.where(use_color, c0, w)
        g = np.where(use_color, c1, w)
        b = np.where(use_color, 0.0, w)
        a = np.where(use_color, 0.0, w)
    else:
        # Pure Studio White (#FFFFFF) background: omit soft Gaussian OLED glow so the shader's
        # useWhiteMask threshold never clips soft halos into hard-edged circles.
        c0 = np.clip(c0, 0.0, 1.0)
        c1 = np.clip(c1, 0.0, 1.0)
        c_strength = np.maximum(c0, c1)
        ink = 1.0 - 0.92 * neutral
        use_color = c_strength > 0.34
        c_norm = np.maximum(c_strength, 1e-6)
        r = np.where(use_color, np.clip(c0 / np.maximum(c_norm, 0.62), 0.0, 1.0), ink)
        g = np.where(use_color, np.clip(c1 / np.maximum(c_norm, 0.62), 0.0, 1.0), ink)
        b = np.where(use_color, 0.0, ink)
        a = np.where(use_color, 0.0, ink)

    rgba = np.empty((RH, RW, 4), dtype=np.uint8)
    rgba[:, :, 0] = np.clip(r * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[:, :, 1] = np.clip(g * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(b * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return rgba


def embed_roi(roi_rgba, light=False):
    fill_val = 255 if light else 0
    full = np.full((H, W, 4), fill_val, dtype=np.uint8)
    full[ROI_Y0:ROI_Y1, ROI_X0:ROI_X1, :] = roi_rgba
    return full


def render_scene(part, idx):
    """Default Style: Fluid Capsule (Dynamic Island 2.0 DNA)."""
    px, py = _GX, _GY
    neutral = np.zeros((RH, RW), dtype=np.float32)
    c0 = np.zeros((RH, RW), dtype=np.float32)
    c1 = np.zeros((RH, RW), dtype=np.float32)
    glow0 = np.zeros((RH, RW), dtype=np.float32)
    glow1 = np.zeros((RH, RW), dtype=np.float32)

    if part == 0:
        p = clamp(idx / float(N_PART0 - 1))

        # Phase A: Dynamic Island horizontal pill pops in with Monet gradient rim & dual dots
        pill_appear = spring_out(clamp(p / 0.24), omega=10.5, zeta=0.62)
        pill_morph = ease_in_out_cubic(clamp((p - 0.24) / 0.28))

        if pill_morph < 0.98:
            pw = lerp(28.0, 186.0, pill_appear) * (1.0 - pill_morph * 0.35)
            ph = lerp(28.0, 54.0, pill_appear) + pill_morph * 72.0
            p_alpha = 1.0 - pill_morph
            d_pill = sd_stadium(px, py, CX, CY, pw, ph)
            rim = aa_stroke(d_pill, 4.2, 1.4) * p_alpha
            gx = np.clip((px - (CX - pw)) / (2.0 * max(pw, 1.0)), 0.0, 1.0)
            c0 = np.maximum(c0, rim * (1.0 - gx * 0.72))
            c1 = np.maximum(c1, rim * (0.28 + gx * 0.72))

            # Dual glowing dots inside the pill before split
            dr = max(1.0, 12.0 * pill_appear)
            d_left = aa_fill(sd_circle(px, py, CX - pw * 0.46, CY, dr), 1.35) * p_alpha
            d_right = aa_fill(sd_circle(px, py, CX + pw * 0.46, CY, dr), 1.35) * p_alpha
            c0 = np.maximum(c0, d_left)
            c1 = np.maximum(c1, d_right)

        # Phase B: Elastic shockwave capsule ring on split
        if 0.30 < p < 0.75:
            rt = clamp((p - 0.30) / 0.45)
            sw_hw = 162.0 + rt * 210.0
            sw_hh = 126.0 + rt * 156.0
            d_sw = sd_stadium(px, py, CX, CY, sw_hw, sw_hh)
            sw_ring = aa_stroke(d_sw, max(0.8, 3.2 * (1.0 - rt)), 1.4) * ((1.0 - rt) ** 1.5) * 0.72
            c0 = np.maximum(c0, sw_ring)

        # Phase C: Liquid split births sculpted '01.'
        split_t = spring_out(clamp((p - 0.30) / 0.44), omega=9.0, zeta=0.68)
        logo_alpha = ease_out_cubic(clamp((p - 0.26) / 0.22))
        zero_t = ease_out_cubic(clamp((p - 0.26) / 0.34))
        one_t = ease_out_cubic(clamp((p - 0.38) / 0.32))
        dot_t = spring_out(clamp((p - 0.56) / 0.24), omega=11.0, zeta=0.56)

        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=lerp(0.86, 1.0, split_t),
            alpha=logo_alpha,
            zero_progress=zero_t,
            one_progress=one_t,
            dot_progress=dot_t,
            split_x=split_t,
            glow_strength=0.22 * logo_alpha,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(
            neutral, c0, c1, clamp((p - 0.62) / 0.32), 1.0, p * 0.5
        )

    elif part == 1:
        lp = idx / float(N_PART1)
        breath = math.sin(lp * TAU)
        shimmer = lp / 0.55 if lp < 0.55 else -1.0

        # Subtle orbiting Monet energy glow around '0' (OLED dark mode only)
        ang = lp * TAU - math.pi * 0.5
        orb_x = ZERO_X + math.cos(ang) * 102.0
        orb_y = CY + math.sin(ang) * 150.0
        glow0 = np.maximum(glow0, glow(px, py, orb_x, orb_y, 76.0, 0.46))

        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=1.0 + breath * 0.012,
            alpha=1.0,
            dot_scale=1.0 + max(0.0, breath) * 0.22,
            glow_strength=0.24 + breath * 0.06,
            shimmer_pos=shimmer,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, 1.0, lp)

    else:
        ep = clamp(idx / float(N_PART2 - 1))
        fade = 1.0 - ease_in_out_cubic(ep)
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=1.0 + ep * 0.14,
            alpha=fade,
            glow_strength=0.34 * fade,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, fade, 0.8 + ep * 0.25)

    return neutral, c0, c1, glow0, glow1


def simulate_shader(rgba_bytes, c0_rgb, c1_rgb):
    """Simulate exact Android BootAnimationShaders.h dynamic color GLSL output for preview."""
    arr = np.array(Image.open(io.BytesIO(rgba_bytes)).convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    use_white = (r >= 0.05) & (g >= 0.05) & (b >= 0.05) & (a >= 0.05)
    c0 = np.array(c0_rgb, dtype=np.float32) / 255.0
    c1 = np.array(c1_rgb, dtype=np.float32) / 255.0
    col = r[:, :, None] * c0 + g[:, :, None] * c1
    w = ((r + g + b + a) * 0.25)[:, :, None]
    out = np.where(use_white[:, :, None], w, col)
    return Image.fromarray(np.clip(out * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")


def _render_job(args):
    part, idx = args
    neutral, c0, c1, glow0, glow1 = render_scene(part, idx)
    dark_full = embed_roi(compose_monet_rgba(neutral, c0, c1, glow0, glow1, light=False), light=False)
    light_full = embed_roi(compose_monet_rgba(neutral, c0, c1, glow0, glow1, light=True), light=True)

    buf_d = io.BytesIO()
    Image.fromarray(dark_full, "RGBA").save(buf_d, format="PNG", optimize=True, compress_level=6)
    buf_l = io.BytesIO()
    Image.fromarray(light_full, "RGBA").save(buf_l, format="PNG", optimize=True, compress_level=6)

    return part, idx, f"part{part}/zeroone_{idx:03d}.png", buf_d.getvalue(), buf_l.getvalue()


def write_bootanim_zips(out_dir, dark_name, light_name, results, n_part0):
    desc_dark = (
        f"{W} {H} {FPS}\n"
        f"dynamic_colors part0 {START_C0_HEX} {START_C1_HEX} {START_C2_HEX} {START_C3_HEX} 0 {n_part0 - 1}\n"
        f"c 1 0 part0 #000000\n"
        f"c 0 0 part1 #000000\n"
        f"c 1 0 part2 #000000\n"
    )
    desc_light = (
        f"{W} {H} {FPS}\n"
        f"dynamic_colors part0 {START_C0_HEX} {START_C1_HEX} {START_C2_HEX} {START_C3_HEX} 0 {n_part0 - 1}\n"
        f"c 1 0 part0 #FFFFFF\n"
        f"c 0 0 part1 #FFFFFF\n"
        f"c 1 0 part2 #FFFFFF\n"
    )
    dark_zip = os.path.join(out_dir, dark_name)
    light_zip = os.path.join(out_dir, light_name)
    with zipfile.ZipFile(dark_zip, "w") as zd, zipfile.ZipFile(light_zip, "w") as zl:
        zd.writestr("desc.txt", desc_dark.encode("utf-8"), compress_type=zipfile.ZIP_STORED)
        zl.writestr("desc.txt", desc_light.encode("utf-8"), compress_type=zipfile.ZIP_STORED)
        for _, _, fname, bd, bl in results:
            zd.writestr(fname, bd, compress_type=zipfile.ZIP_STORED)
            zl.writestr(fname, bl, compress_type=zipfile.ZIP_STORED)
    print(f"Wrote {dark_zip} ({os.path.getsize(dark_zip) / 1e6:.2f} MB)", flush=True)
    print(f"Wrote {light_zip} ({os.path.getsize(light_zip) / 1e6:.2f} MB)", flush=True)


def write_contact_sheet(out_path, results, picks):
    by_key = {(p, i): (bd, bl) for p, i, _, bd, bl in results}
    tw, th = 270, 540
    sheet = Image.new("RGB", (tw * len(picks), th * 2), (18, 18, 22))
    palettes = [
        ("dark", (108, 140, 255), (192, 132, 252)),
        ("light", (92, 124, 240), (168, 98, 238)),
    ]
    for row, (mode, c0, c1) in enumerate(palettes):
        for col, key in enumerate(picks):
            raw = by_key[key][0] if mode == "dark" else by_key[key][1]
            img = simulate_shader(raw, c0, c1).resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(img, (col * tw, row * th))
    sheet.save(out_path, optimize=True)
    print(f"Wrote preview: {out_path}", flush=True)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/zeroone_bootanim"
    os.makedirs(out_dir, exist_ok=True)
    jobs = (
        [(0, i) for i in range(N_PART0)]
        + [(1, i) for i in range(N_PART1)]
        + [(2, i) for i in range(N_PART2)]
    )
    workers = min(cpu_count(), 32)
    print(f"Rendering Fluid Capsule ({len(jobs)} frames x2) across {workers} workers...", flush=True)
    with Pool(workers) as pool:
        results = pool.map(_render_job, jobs, chunksize=4)
    results.sort(key=lambda x: (x[0], x[1]))
    write_bootanim_zips(out_dir, "bootanimation-dark.zip", "bootanimation.zip", results, N_PART0)
    write_contact_sheet(
        os.path.join(out_dir, "preview_capsule.png"),
        results,
        [(0, 14), (0, 34), (0, 58), (0, 88), (1, 24), (1, 64)],
    )


if __name__ == "__main__":
    main()
