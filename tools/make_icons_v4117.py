#!/usr/bin/env python3
"""v4.11.7 · 최종 확정 로고(2번 · 라이브 링 + ● LIVE + 실시간 증시·코인)로 전 플랫폼 아이콘·OG 배너 교체.

사용자 확정([#46209] 직후): `downloads/final-ml-favicon-base.png`(512×512 · 마크 전용) ·
`downloads/final-ml-banner-og.png`(1200×630 · 시그니엘 한강 야경 + 골드 marketlive.kr · 하단 노란 줄 제거본).

생성물:
  · favicon.ico                  (루트 · 16/32/48 멀티 사이즈 ICO)
  · icons/icon-16.png, icon-32.png, icon-48.png, icon-96.png, icon-192.png, icon-512.png
  · icons/icon-maskable-512.png  (512×512 · maskable — 안전영역 80% 원 안에 마크, 풀블리드 #0B111E)
  · icons/favicon-64.png         64×64 (구 링크 호환)
  · icons/apple-touch-icon.png   180×180 (불투명 #0B111E)
  · icons/og-share.png           1200×630 (og:image · 공유 미리보기)
  · og-banner.png                1200×630 (구 링크·워커 SHARE_FALLBACK_IMG 호환 사본 — 동일 이미지)

전 아이콘 RGB(알파 0) · 배경 #0B111E 풀블리드 — PWA 스플래시 흰 테두리 0.

사용: python3 tools/make_icons_v4117.py [--base PATH] [--banner PATH]   (기본값: ../../downloads/…)
"""
import argparse
import os
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICONS = os.path.join(ROOT, "icons")
DL = os.path.abspath(os.path.join(ROOT, "..", "..", "downloads"))
BG = (11, 17, 30)  # #0B111E


def rgb_on_bg(im, size):
    """배경 #0B111E 풀블리드 RGB(알파 없음)로 리사이즈."""
    src = im.convert("RGB")
    out = src.resize((size, size), Image.LANCZOS)
    return out


def maskable(base, size=512, scale=0.88):
    """maskable — 마크를 중앙 88%로 줄여 안전영역(지름 80% 원) 안에 두고 나머지는 #0B111E 풀블리드."""
    b = base.convert("RGB")
    inner = int(round(size * scale))
    small = b.resize((inner, inner), Image.LANCZOS)
    cv = Image.new("RGB", (size, size), BG)
    off = (size - inner) // 2
    cv.paste(small, (off, off))
    return cv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.path.join(DL, "final-ml-favicon-base.png"))
    ap.add_argument("--banner", default=os.path.join(DL, "final-ml-banner-og.png"))
    a = ap.parse_args()

    base = Image.open(a.base).convert("RGB")
    assert base.size == (512, 512), base.size

    made = []
    # ── PNG 아이콘 (any) ──
    for name, sz in [("icon-16.png", 16), ("icon-32.png", 32), ("icon-48.png", 48), ("icon-96.png", 96),
                     ("icon-192.png", 192), ("icon-512.png", 512), ("favicon-64.png", 64)]:
        p = os.path.join(ICONS, name)
        rgb_on_bg(base, sz).save(p, "PNG", optimize=True)
        made.append(p)

    # ── apple-touch-icon 180 (불투명) ──
    p = os.path.join(ICONS, "apple-touch-icon.png")
    rgb_on_bg(base, 180).save(p, "PNG", optimize=True)
    made.append(p)

    # ── maskable 512 ──
    p = os.path.join(ICONS, "icon-maskable-512.png")
    maskable(base, 512, 0.88).save(p, "PNG", optimize=True)
    made.append(p)

    # ── favicon.ico (16/32/48 멀티) ──
    ico = os.path.join(ROOT, "favicon.ico")
    rgb_on_bg(base, 48).save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    made.append(ico)

    # ── OG 배너 (1200×630) ──
    ban = Image.open(a.banner).convert("RGB")
    assert ban.size == (1200, 630), ban.size
    og = os.path.join(ICONS, "og-share.png")
    ban.save(og, "PNG", optimize=True)
    made.append(og)
    ob = os.path.join(ROOT, "og-banner.png")
    ban.save(ob, "PNG", optimize=True)
    made.append(ob)

    for p in made:
        im = Image.open(p)
        print("%-34s %-4s %-9s %s  %dKB" % (os.path.relpath(p, ROOT), im.format, str(im.size), im.mode,
                                            round(os.path.getsize(p) / 1024)))


if __name__ == "__main__":
    main()
