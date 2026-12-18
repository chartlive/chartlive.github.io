#!/usr/bin/env python3
"""v4.8.12 · 확정 심볼마크(downloads/ml_mark_7.png) → 앱 아이콘·파비콘 생성.

  · icon-512.png · icon-192.png : 심볼마크 그대로(투명 모서리 유지)
  · apple-touch-icon.png (180) : iOS 는 모서리를 스스로 둥글게 잘라내므로 #0b1120 불투명 배경에 합성
  · icon-maskable-512.png      : 마스크 세이프존(중앙 80% 원) 안에 들어오도록 66% 축소 + #0b1120 풀배경
  · favicon-64.png              : 64×64 파비콘

  사용: python3 tools/make_icons_v4812.py
"""
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.abspath(os.path.join(ROOT, "..", "..", "downloads", "ml_mark_7.png"))
ICONS = os.path.join(ROOT, "icons")
BG = (11, 17, 32, 255)  # #0b1120 — 심볼마크 배경과 같은 색


def resize_rgba(im, size):
    return im.resize((size, size), Image.LANCZOS)


def flatten(im, size, bg=BG):
    """투명 모서리를 배경색으로 채워 RGB 로."""
    base = Image.new("RGB", (size, size), bg[:3])
    base.paste(im, (0, 0), im)
    return base


def maskable(im, size=512, ratio=0.66):
    base = Image.new("RGBA", (size, size), BG)
    inner = int(round(size * ratio))
    mark = im.resize((inner, inner), Image.LANCZOS)
    off = (size - inner) // 2
    base.alpha_composite(mark, (off, off))
    return base


def main():
    src = Image.open(SRC).convert("RGBA")
    assert src.size == (1024, 1024), src.size
    out = {}
    out["icon-512.png"] = resize_rgba(src, 512)
    out["icon-192.png"] = resize_rgba(src, 192)
    out["apple-touch-icon.png"] = flatten(resize_rgba(src, 180), 180)
    out["icon-maskable-512.png"] = maskable(src, 512)
    out["favicon-64.png"] = resize_rgba(src, 64)
    for name, im in out.items():
        p = os.path.join(ICONS, name)
        if name == "apple-touch-icon.png":
            im.save(p, "PNG", optimize=True)
        else:
            im.save(p, "PNG", optimize=True)
        print("wrote", p, im.size, im.mode, os.path.getsize(p))


if __name__ == "__main__":
    main()
