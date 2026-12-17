"""Generate 4bpp 'Cpu' banner (002.tim) and 'CPU' cursor badge (007.tim) art."""
from pathlib import Path
import hashlib
import struct
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TIM_002 = ROOT / "assets/archive/system/015.bpe/content/002.tim"
TIM_007 = ROOT / "assets/archive/system/015.bpe/content/007.tim"
REF_IMG = Path("C:/Users/israe/.gemini/antigravity/brain/4df1d56b-22b0-43b7-bd8c-17d2604ee614/.user_uploaded/media_1797475999608_37aefbd6.png")
OUT_H = ROOT / "mods-src/bag2jp.feature.vs-cpu/bag2jp_vs_cpu_art.h"
PREVIEW_DIR = ROOT / "_work/vs-cpu"


def parse_tim_4bpp(path: Path):
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    magic, flags = struct.unpack_from("<II", data, 0)
    assert magic == 0x10 and (flags & 7) == 0 and (flags & 8), f"Unexpected TIM {path}"
    clut_len, cx, cy, cw, ch = struct.unpack_from("<IHHHH", data, 8)
    clut = list(struct.unpack_from(f"<{cw * ch}H", data, 20))
    px_off = 8 + clut_len
    px_len, px, py, pw, ph = struct.unpack_from("<IHHHH", data, px_off)
    pixels = data[px_off + 12 : px_off + px_len]
    return sha, (cx, cy, cw, ch), clut, (px, py, pw, ph), pixels


def bgr555_to_rgba(c: int):
    if c == 0:
        return (0, 0, 0, 0)
    r = ((c >> 0) & 31) * 255 // 31
    g = ((c >> 5) & 31) * 255 // 31
    b = ((c >> 10) & 31) * 255 // 31
    return (r, g, b, 255)


def extract_rect_4bpp(pixels: bytes, full_w_words: int, rx_words: int, ry: int, rw_words: int, rh: int) -> bytes:
    stride = full_w_words * 2
    out = bytearray()
    for y in range(ry, ry + rh):
        row_off = y * stride + rx_words * 2
        out.extend(pixels[row_off : row_off + rw_words * 2])
    return bytes(out)


def decode_4bpp(buf: bytes, w_px: int, h_px: int, clut_rgba):
    img = Image.new("RGBA", (w_px, h_px))
    px = img.load()
    stride = w_px // 2
    for y in range(h_px):
        for x in range(w_px):
            b = buf[y * stride + (x >> 1)]
            idx = (b & 0xF) if (x & 1) == 0 else ((b >> 4) & 0xF)
            px[x, y] = clut_rgba[idx]
    return img


def encode_4bpp(indices, w_px: int, h_px: int) -> bytes:
    out = bytearray((w_px // 2) * h_px)
    stride = w_px // 2
    for y in range(h_px):
        for x in range(0, w_px, 2):
            lo = indices[y][x] & 0xF
            hi = indices[y][x + 1] & 0xF
            out[y * stride + (x >> 1)] = lo | (hi << 4)
    return bytes(out)


def nearest_clut_idx(rgba, clut_rgba, skip_zero=True):
    if rgba[3] < 128:
        return 0
    best_i, best_d = 1, 1e18
    for i, c in enumerate(clut_rgba):
        if skip_zero and i == 0:
            continue
        d = (rgba[0] - c[0]) ** 2 + (rgba[1] - c[1]) ** 2 + (rgba[2] - c[2]) ** 2
        if d < best_d:
            best_d, best_i = d, i
    return best_i


def build_banner_cpu(clut002_rgba, stock_2p_banner: bytes):
    # Reconstruct clean blue '>' arrowhead from stock_2p_banner (erasing '2p' yellow/inner-black)
    # and composite clean yellow 'Cpu' with pure-black outline on top.
    black_idx = nearest_clut_idx((0, 0, 0, 255), clut002_rgba, skip_zero=True)
    blue_idx = nearest_clut_idx((0, 96, 255, 255), clut002_rgba, skip_zero=True)
    yellow_indices = {i for i, c in enumerate(clut002_rgba) if i > 0 and c[0] > 180 and c[1] > 140 and c[2] < 80}

    indices = [[0] * 96 for _ in range(28)]
    for y in range(28):
        for x in range(96):
            b = stock_2p_banner[y * 48 + (x >> 1)]
            idx = (b & 0xF) if (x & 1) == 0 else ((b >> 4) & 0xF)
            if idx in yellow_indices:
                idx = blue_idx if (8 <= y <= 20 and 28 <= x <= 74) else 0
            indices[y][x] = idx

    # Fill any interior holes inside the blue '>' chevron (x=30..72, y=9..19)
    for y in range(9, 20):
        for x in range(32, 70):
            if indices[y][x] == 0:
                indices[y][x] = blue_idx

    # Extract ONLY yellow 'Cpu' letters from REF_IMG
    ref = Image.open(REF_IMG).convert("RGBA").crop((48, 14, 195, 94))
    rw, rh = ref.size
    rpx = ref.load()
    mask_img = Image.new("RGBA", (rw, rh), (0, 0, 0, 0))
    mpx = mask_img.load()
    for y in range(rh):
        for x in range(rw):
            r, g, b, a = rpx[x, y]
            if a > 128 and r > 150 and g > 120 and b < 90:
                mpx[x, y] = (r, g, b, 255)

    bbox = mask_img.getbbox()
    if bbox:
        mask_img = mask_img.crop(bbox)
    scaled = mask_img.resize((60, 20), Image.Resampling.LANCZOS)
    spx = scaled.load()
    ox, oy = 20, 4

    # 1. Pure-black outline (2px radius) around 'Cpu'
    for y in range(20):
        for x in range(60):
            if spx[x, y][3] >= 128:
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        if dx * dx + dy * dy <= 5:
                            yy, xx = oy + y + dy, ox + x + dx
                            if 0 <= yy < 28 and 0 <= xx < 96:
                                indices[yy][xx] = black_idx

    # 2. Yellow 'Cpu' fill
    for y in range(20):
        for x in range(60):
            r, g, b, a = spx[x, y]
            if a >= 128:
                indices[oy + y][ox + x] = nearest_clut_idx((r, g, b, 255), clut002_rgba, skip_zero=True)

    return encode_4bpp(indices, 96, 28)


def build_badge_cpu(clut007_rgba, stock_2p_badge: bytes):
    # Copy the 20x8 blue pill background from stock_2p_badge, then draw crisp 3x5 'CPU' letters.
    img = decode_4bpp(stock_2p_badge, 20, 8, clut007_rgba)
    # Find lightest color (white/text) and darkest blue/outline in 007.tim CLUT
    white_idx = max(range(1, 16), key=lambda i: sum(clut007_rgba[i][:3]))
    # Pick the solid blue/purple pill background index from top-left (x=2, y=1) of stock_2p_badge
    fill_idx = stock_2p_badge[1 * 10 + 1] & 0xF
    # Reconstruct index grid from stock_2p_badge
    indices = [[0] * 20 for _ in range(8)]
    for y in range(8):
        for x in range(20):
            b = stock_2p_badge[y * 10 + (x >> 1)]
            indices[y][x] = (b & 0xF) if (x & 1) == 0 else ((b >> 4) & 0xF)
    # Clear interior (x=3..16, y=1..6) to fill_idx
    for y in range(1, 7):
        for x in range(3, 17):
            indices[y][x] = fill_idx
    # 3x5 pixel font for C, P, U
    glyphs = {
        "C": ["###", "#..", "#..", "#..", "###"],
        "P": ["###", "#.#", "###", "#..", "#.."],
        "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    }
    for gi, ch in enumerate("CPU"):
        ox = 4 + gi * 4
        for gy, row in enumerate(glyphs[ch]):
            for gx, c in enumerate(row):
                if c == "#":
                    indices[1 + gy][ox + gx] = white_idx
    return encode_4bpp(indices, 20, 8)


def fmt_c_array(name: str, data: bytes) -> str:
    lines = [f"static const uint8_t {name}[{len(data)}] = {{"]
    for i in range(0, len(data), 16):
        chunk = ", ".join(f"0x{b:02X}" for b in data[i : i + 16])
        lines.append(f"    {chunk},")
    lines.append("};")
    return "\n".join(lines)


def main():
    sha002, _, clut002, _, px002 = parse_tim_4bpp(TIM_002)
    sha007, _, clut007, _, px007 = parse_tim_4bpp(TIM_007)
    clut002_rgba = [bgr555_to_rgba(c) for c in clut002]
    clut007_rgba = [bgr555_to_rgba(c) for c in clut007]

    stock_1p_banner = extract_rect_4bpp(px002, 24, 0, 0, 24, 28)
    stock_2p_banner = extract_rect_4bpp(px002, 24, 0, 28, 24, 28)
    stock_2p_badge = extract_rect_4bpp(px007, 15, 10, 8, 5, 8)

    cpu_banner = build_banner_cpu(clut002_rgba, stock_2p_banner)
    cpu_badge = build_badge_cpu(clut007_rgba, stock_2p_badge)

    header = f"""/* Auto-generated by tools/build_vs_cpu_art.py — DO NOT EDIT BY HAND.
 * 002.tim sha256: {sha002}
 * 007.tim sha256: {sha007}
 */
#pragma once
#include <stdint.h>

{fmt_c_array("VSCPU_ART_BANNER_CPU", cpu_banner)}

{fmt_c_array("VSCPU_ART_BANNER_2P", stock_2p_banner)}

{fmt_c_array("VSCPU_ART_BADGE_CPU", cpu_badge)}

{fmt_c_array("VSCPU_ART_BADGE_2P", stock_2p_badge)}
"""
    OUT_H.write_text(header, encoding="utf-8")

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    # Side-by-side upscaled previews (4x) on dark background
    b_img = Image.new("RGBA", (96 * 3 * 4, 28 * 4), (24, 28, 36, 255))
    for i, buf in enumerate((stock_1p_banner, stock_2p_banner, cpu_banner)):
        dec = decode_4bpp(buf, 96, 28, clut002_rgba).resize((96 * 4, 28 * 4), Image.Resampling.NEAREST)
        b_img.paste(dec, (i * 96 * 4, 0), dec)
    b_img.save(PREVIEW_DIR / "preview_banner.png")

    g_img = Image.new("RGBA", (20 * 2 * 8, 8 * 8), (24, 28, 36, 255))
    for i, buf in enumerate((stock_2p_badge, cpu_badge)):
        dec = decode_4bpp(buf, 20, 8, clut007_rgba).resize((20 * 8, 8 * 8), Image.Resampling.NEAREST)
        g_img.paste(dec, (i * 20 * 8, 0), dec)
    g_img.save(PREVIEW_DIR / "preview_badge.png")
    print(f"Generated {OUT_H} and previews in {PREVIEW_DIR}")


if __name__ == "__main__":
    main()
