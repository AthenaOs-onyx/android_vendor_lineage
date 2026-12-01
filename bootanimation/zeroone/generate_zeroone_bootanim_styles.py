#!/usr/bin/env python3
"""Generate the extra ZeroOne OS 17 boot animation styles (AMOLED Dark + Pure White, 60fps, Dynamic Monet).

Matches zeroone-bootanim-prototype.html companion styles:
  prism  Prism Ribbon — two overlapping Monet light ribbons sweep in & orbit softly while a
         diagonal prism specular sheen glides across the sculpted '01.' monogram.
  bloom  Expressive Bloom — ZeroOne's 10-lobe Material 3 Expressive scallop aura springs open
         and rotates seamlessly around the sculpted '01.' monogram.
  pulse  Obsidian Pulse — precision Monet ignition spark emits 3 concentric sonar ripples,
         settles into the dot of '01.', and beats with a clean lub-dub heartbeat ripple.

Usage: generate_zeroone_bootanim_styles.py OUT_DIR [STYLE ...]
Writes OUT_DIR/bootanimation-STYLE.zip, OUT_DIR/bootanimation-STYLE-dark.zip, and preview PNGs.
"""

import io
import math
import os
import sys
from multiprocessing import Pool, cpu_count

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_zeroone_bootanim import (  # noqa: E402
    CX, CY, DOT_R, DOT_X, DOT_Y, N_PART0, N_PART1, N_PART2, RH, RW, TAU,
    _GX, _GY, aa_fill, aa_stroke, clamp, compose_monet_rgba, draw_monogram,
    draw_wordmark_and_pill, ease_in_out_cubic, ease_out_cubic, ease_out_quint,
    embed_roi, glow, lerp, sd_circle, spring_out, write_bootanim_zips, write_contact_sheet,
)


def _blank():
    z = np.zeros((RH, RW), dtype=np.float32)
    return z, z.copy(), z.copy(), z.copy(), z.copy()


def _ring_wave(px, py, cx, cy, radius, half_thickness, alpha):
    return aa_stroke(sd_circle(px, py, cx, cy, radius), half_thickness, 1.35) * alpha


# ---------------------------------------------------------------------------------------------
# Style 1: Prism Ribbon
# ---------------------------------------------------------------------------------------------

def _draw_prism_ribbons(c0, c1, angle, radius_scale, alpha):
    if alpha <= 0.01:
        return c0, c1
    px, py = _GX - CX, _GY - CY
    rx = 222.0 * radius_scale
    ry = 108.0 * radius_scale
    for idx in (0, 1):
        a = angle + idx * math.pi + 0.45
        ca, sa = math.cos(-a), math.sin(-a)
        lx = px * ca - py * sa
        ly = px * sa + py * ca
        # Distance to ellipse (scaled circle approximation for crisp smooth ribbon stroke)
        nx = lx / max(rx, 1.0)
        ny = ly / max(ry, 1.0)
        norm = np.hypot(nx, ny)
        # Approximate Euclidean distance to ellipse perimeter
        dist = np.abs(norm - 1.0) * (rx * ry) / np.maximum(np.hypot(ry * nx, rx * ny), 1e-5)
        ang = np.arctan2(ny, nx)
        # Arc mask centered around ang = 0.25 with smooth tapered ends
        d_ang = np.mod(ang - 0.25 + math.pi, TAU) - math.pi
        arc_fade = np.clip(1.0 - (np.abs(d_ang) / 1.25) ** 2, 0.0, 1.0)
        ribbon = aa_fill(dist - 7.0, 1.8) * arc_fade * alpha * 0.88
        if idx == 0:
            c0 = np.maximum(c0, ribbon)
        else:
            c1 = np.maximum(c1, ribbon)
    return c0, c1


def render_prism(part, idx):
    neutral, c0, c1, glow0, glow1 = _blank()
    if part == 0:
        p = clamp(idx / float(N_PART0 - 1))
        ribbon_fade = clamp(p / 0.20) * (1.0 - clamp((p - 0.55) / 0.35))
        c0, c1 = _draw_prism_ribbons(c0, c1, p * math.pi * 2.6, lerp(1.35, 0.92, ease_out_cubic(p)), ribbon_fade)

        mark_t = spring_out(clamp((p - 0.25) / 0.48), omega=8.8, zeta=0.66)
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=lerp(0.82, 1.0, mark_t),
            alpha=ease_out_cubic(clamp((p - 0.24) / 0.26)),
            zero_progress=ease_out_cubic(clamp((p - 0.24) / 0.38)),
            one_progress=ease_out_cubic(clamp((p - 0.36) / 0.34)),
            dot_progress=spring_out(clamp((p - 0.54) / 0.26), omega=10.5, zeta=0.58),
            glow_strength=0.30 * mark_t,
            shimmer_pos=clamp((p - 0.45) / 0.50),
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, clamp((p - 0.60) / 0.34), 1.0, p * 0.6)
    elif part == 1:
        lp = idx / float(N_PART1)
        c0, c1 = _draw_prism_ribbons(c0, c1, lp * TAU, 1.05, 0.55)
        shimmer = (lp * 1.25) % 1.35
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=1.0,
            alpha=1.0,
            dot_scale=1.0 + math.sin(lp * TAU) * 0.16,
            glow_strength=0.28,
            shimmer_pos=shimmer if shimmer <= 1.0 else -1.0,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, 1.0, lp)
    else:
        ep = clamp(idx / float(N_PART2 - 1))
        fade = 1.0 - ease_in_out_cubic(ep)
        c0, c1 = _draw_prism_ribbons(c0, c1, ep * math.pi, 1.05 + ep * 0.45, fade * 0.60)
        neutral, c0, c1, glow0, glow1 = draw_monogram(neutral, c0, c1, glow0, glow1, scale=1.0 + ep * 0.12, alpha=fade, glow_strength=0.30 * fade)
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, fade, 0.9)
    return neutral, c0, c1, glow0, glow1


# ---------------------------------------------------------------------------------------------
# Style 2: Expressive Bloom (Material 3 Expressive 10-Lobe Scallop)
# ---------------------------------------------------------------------------------------------

def _draw_scallop_aura(c0, c1, glow0, glow1, rot, scale, alpha):
    if alpha <= 0.01 or scale <= 0.01:
        return c0, c1, glow0, glow1
    dx = _GX - CX
    dy = _GY - CY
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx) - rot
    target_r = (256.0 + 22.0 * np.sin(ang * 10.0)) * scale
    sd = r - target_r

    fill = aa_fill(sd, 2.0) * alpha
    stroke = aa_stroke(sd, 2.8, 1.6) * alpha
    grad_t = np.clip((dx + dy) / (540.0 * max(scale, 0.2)) + 0.5, 0.0, 1.0)

    glow0 = np.maximum(glow0, fill * (1.0 - grad_t * 0.72) * 0.22)
    glow1 = np.maximum(glow1, fill * (0.28 + grad_t * 0.72) * 0.22)
    c0 = np.maximum(c0, stroke * (1.0 - grad_t * 0.72) * 0.78)
    c1 = np.maximum(c1, stroke * (0.28 + grad_t * 0.72) * 0.78)
    return c0, c1, glow0, glow1


def render_bloom(part, idx):
    neutral, c0, c1, glow0, glow1 = _blank()
    # 10 lobes -> rotating by TAU / 10 per loop gives a 100% seamless loop!
    lobe_step = TAU / 10.0
    if part == 0:
        p = clamp(idx / float(N_PART0 - 1))
        bloom = spring_out(clamp(p / 0.42), omega=9.2, zeta=0.58)
        c0, c1, glow0, glow1 = _draw_scallop_aura(c0, c1, glow0, glow1, p * lobe_step, bloom, clamp(p / 0.18))

        mark_t = spring_out(clamp((p - 0.24) / 0.46), omega=9.5, zeta=0.65)
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=lerp(0.58, 0.88, mark_t),
            alpha=ease_out_cubic(clamp((p - 0.22) / 0.24)),
            zero_progress=ease_out_cubic(clamp((p - 0.22) / 0.34)),
            one_progress=ease_out_cubic(clamp((p - 0.34) / 0.30)),
            dot_progress=spring_out(clamp((p - 0.50) / 0.25), omega=11.0, zeta=0.55),
            glow_strength=0.16 * mark_t,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(
            neutral, c0, c1, clamp((p - 0.58) / 0.34), 1.0, p * 0.5, y_base=1312.0
        )
    elif part == 1:
        lp = idx / float(N_PART1)
        pulse = 1.0 + math.sin(lp * TAU) * 0.035
        c0, c1, glow0, glow1 = _draw_scallop_aura(c0, c1, glow0, glow1, lp * lobe_step, pulse, 1.0)
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral,
            c0,
            c1,
            glow0,
            glow1,
            scale=0.88,
            alpha=1.0,
            dot_scale=1.0 + max(0.0, math.sin(lp * TAU)) * 0.24,
            glow_strength=0.18,
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, 1.0, lp, y_base=1312.0)
    else:
        ep = clamp(idx / float(N_PART2 - 1))
        fade = 1.0 - ease_in_out_cubic(ep)
        c0, c1, glow0, glow1 = _draw_scallop_aura(c0, c1, glow0, glow1, ep * lobe_step, 1.0 + ep * 0.28, fade)
        neutral, c0, c1, glow0, glow1 = draw_monogram(neutral, c0, c1, glow0, glow1, scale=0.88 + ep * 0.14, alpha=fade, glow_strength=0.20 * fade)
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, fade, 0.9, y_base=1312.0)
    return neutral, c0, c1, glow0, glow1


# ---------------------------------------------------------------------------------------------
# Style 3: Obsidian Pulse
# ---------------------------------------------------------------------------------------------

def render_pulse(part, idx):
    px, py = _GX, _GY
    neutral, c0, c1, glow0, glow1 = _blank()
    if part == 0:
        p = clamp(idx / float(N_PART0 - 1))
        travel = ease_in_out_cubic(clamp((p - 0.28) / 0.26))
        sx = lerp(CX, DOT_X, travel)
        sy = lerp(CY, DOT_Y, travel)
        sr = lerp(24.0 * spring_out(clamp(p / 0.18), omega=11.0, zeta=0.54), DOT_R, travel)

        for start, ch, reach in ((0.06, 0, 390.0), (0.14, 1, 318.0), (0.22, 0, 246.0)):
            if p > start:
                rt = clamp((p - start) / 0.46)
                ring = _ring_wave(px, py, CX, CY, 30.0 + ease_out_cubic(rt) * reach, 2.8 * (1.0 - 0.45 * rt), (1.0 - rt) ** 1.8 * 0.88)
                if ch == 0:
                    c0 = np.maximum(c0, ring)
                else:
                    c1 = np.maximum(c1, ring)

        mark_a = ease_out_quint(clamp((p - 0.34) / 0.36))
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral, c0, c1, glow0, glow1, scale=lerp(0.92, 1.0, mark_a), alpha=mark_a, dot_progress=0.0, glow_strength=0.20 * mark_a
        )

        # Crisp traveling spark orb + OLED bloom
        spark = aa_fill(sd_circle(px, py, sx, sy, max(1.0, sr)), 1.35) * clamp(p / 0.06)
        c1 = np.maximum(c1, spark)
        c0 = np.maximum(c0, spark * 0.30)
        glow0 = np.maximum(glow0, glow(px, py, sx, sy, 68.0, 0.52 * clamp(p / 0.08)))
        glow1 = np.maximum(glow1, glow(px, py, sx, sy, 76.0, 0.62 * clamp(p / 0.08)))

        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, clamp((p - 0.58) / 0.34), 1.0, p * 0.5)
    elif part == 1:
        lp = idx / float(N_PART1)
        beat = math.exp(-((lp - 0.12) / 0.055) ** 2) + 0.65 * math.exp(-((lp - 0.28) / 0.055) ** 2)
        rt = clamp((lp - 0.10) / 0.80)
        if 0.0 < rt < 1.0:
            c0 = np.maximum(c0, _ring_wave(px, py, DOT_X, DOT_Y, DOT_R + ease_out_cubic(rt) * 216.0, 2.4, (1.0 - rt) ** 2 * 0.85))
        neutral, c0, c1, glow0, glow1 = draw_monogram(
            neutral, c0, c1, glow0, glow1, scale=1.0, alpha=1.0, dot_scale=1.0 + beat * 0.28, glow_strength=0.18 + beat * 0.12
        )
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, 1.0, lp)
    else:
        ep = clamp(idx / float(N_PART2 - 1))
        fade = 1.0 - ease_in_out_cubic(ep)
        c0 = np.maximum(c0, _ring_wave(px, py, DOT_X, DOT_Y, DOT_R + ease_out_cubic(ep) * 420.0, 2.8, fade * 0.85))
        neutral, c0, c1, glow0, glow1 = draw_monogram(neutral, c0, c1, glow0, glow1, scale=1.0 + ep * 0.08, alpha=fade, glow_strength=0.22 * fade)
        neutral, c0, c1 = draw_wordmark_and_pill(neutral, c0, c1, 1.0, fade, 0.9)
    return neutral, c0, c1, glow0, glow1


STYLES = {
    "prism": render_prism,
    "bloom": render_bloom,
    "pulse": render_pulse,
}


def _render_style_job(args):
    style, part, idx = args
    neutral, c0, c1, glow0, glow1 = STYLES[style](part, idx)
    dark_full = embed_roi(compose_monet_rgba(neutral, c0, c1, glow0, glow1, light=False), light=False)
    light_full = embed_roi(compose_monet_rgba(neutral, c0, c1, glow0, glow1, light=True), light=True)

    buf_d = io.BytesIO()
    Image.fromarray(dark_full, "RGBA").save(buf_d, format="PNG", optimize=True, compress_level=6)
    buf_l = io.BytesIO()
    Image.fromarray(light_full, "RGBA").save(buf_l, format="PNG", optimize=True, compress_level=6)

    return part, idx, f"part{part}/zeroone_{idx:03d}.png", buf_d.getvalue(), buf_l.getvalue()


def main():
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} OUT_DIR [STYLE ...]", file=sys.stderr)
        sys.exit(2)
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    selected = sys.argv[2:] if len(sys.argv) > 2 else list(STYLES.keys())
    workers = min(cpu_count(), 32)

    for style in selected:
        if style not in STYLES:
            print(f"Unknown style: {style}", file=sys.stderr)
            sys.exit(2)
        jobs = (
            [(style, 0, i) for i in range(N_PART0)]
            + [(style, 1, i) for i in range(N_PART1)]
            + [(style, 2, i) for i in range(N_PART2)]
        )
        print(f"Rendering style '{style}' ({len(jobs)} frames x2) across {workers} workers...", flush=True)
        with Pool(workers) as pool:
            results = pool.map(_render_style_job, jobs, chunksize=4)
        results.sort(key=lambda x: (x[0], x[1]))
        write_bootanim_zips(
            out_dir,
            f"bootanimation-{style}-dark.zip",
            f"bootanimation-{style}.zip",
            results,
            N_PART0,
        )
        write_contact_sheet(
            os.path.join(out_dir, f"preview_{style}.png"),
            results,
            [(0, 14), (0, 34), (0, 58), (0, 88), (1, 24), (1, 64)],
        )


if __name__ == "__main__":
    main()
