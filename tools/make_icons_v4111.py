#!/usr/bin/env python3
"""v4.11.1 · 전 플랫폼 금색 마켓라이브 아이콘 일괄 생성.

사용자 요청([#98913], [#98918]):
  "구글 검색 파란 지구본 대신 모든 사이트/브라우저/카톡/모바일에서 우리 금색 마켓라이브 로고가 뜨게!"

생성물:
  · favicon.ico                  (루트 · 16/32/48 멀티 사이즈 ICO)
  · icons/icon-16.png            16×16
  · icons/icon-32.png            32×32
  · icons/icon-48.png            48×48   (구글 파비콘 48배수 정사각형 규정)
  · icons/icon-96.png            96×96
  · icons/icon-192.png           192×192
  · icons/icon-512.png           512×512
  · icons/icon-maskable-512.png  512×512 (maskable)
  · icons/favicon-64.png         64×64   (구 링크 호환)
  · icons/apple-touch-icon.png   180×180 (불투명 다크 네이비 #0B111E)
  · icons/og-share.png           1200×630 (금색 로고 + 한글 `마켓라이브` 타이틀 · 공유 썸네일)

사용: python3 tools/make_icons_v4111.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICONS = os.path.join(ROOT, "icons")
FONT = os.path.abspath(os.path.join(ROOT, "..", "..", "fonts", "IBMPlexSansKR-Bold.ttf"))

BG_MAIN = (11, 17, 30)     # #0B111E — 전 아이콘 공통 불투명 다크 네이비 풀블리드 배경 (v4.11.1 [#99166] 스플래시 흰 테두리 제거)
BG_APPLE = (11, 17, 30)    # #0B111E — apple-touch-icon 불투명 다크 네이비(요청 규정)
AMBER = (245, 158, 11)     # #F59E0B — 차트 막대
CREAM = (254, 243, 199)    # #FEF3C7 — 차트 선
RED = (239, 68, 68)        # #EF4444 — 끝점 점
WHITE = (255, 255, 255)
GOLD = (245, 196, 81)      # #F5C451 — 타이틀 골드

DESIGN = 1024
SS = 2
CANVAS = DESIGN * SS

# ml_mark_7.png(1024) 실측 기하 — 골드 M 차트 심볼
BARS = [
    (315, 320, 360, 419),
    (420, 265, 465, 384),
    (525, 296, 570, 404),
    (630, 206, 675, 359),
]
BAR_R = 22
LINE_PTS = [(331, 333), (450, 233), (540, 290), (690, 185)]
LINE_W = 26
DOT = (685, 180, 20)
SYM_BBOX = (315, 160, 705, 420)      # 390 × 260


def make_symbol_layer(target_w, ss=SS):
    """실측 기하를 target_w(설계 단위) 폭으로 확대한 투명 레이어."""
    s = target_w / (SYM_BBOX[2] - SYM_BBOX[0])
    pad = 24
    w = (SYM_BBOX[2] - SYM_BBOX[0] + pad * 2) * s * ss
    h = (SYM_BBOX[3] - SYM_BBOX[1] + pad * 2) * s * ss
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def P(x, y):
        return ((x - SYM_BBOX[0] + pad) * s * ss, (y - SYM_BBOX[1] + pad) * s * ss)

    for (x0, y0, x1, y1) in BARS:
        px0, py0 = P(x0, y0)
        px1, py1 = P(x1, y1)
        r = BAR_R * s * ss
        d.rounded_rectangle([px0, py0, px1, py1], radius=r, fill=AMBER + (255,))
    pts = [P(x, y) for (x, y) in LINE_PTS]
    lw = int(round(LINE_W * s * ss))
    d.line(pts, fill=CREAM + (255,), width=lw, joint="curve")
    for (px, py) in (pts[0], pts[-1]):
        r = lw / 2
        d.ellipse([px - r, py - r, px + r, py + r], fill=CREAM + (255,))
    cx, cy = P(DOT[0], DOT[1])
    r = DOT[2] * s * ss
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED + (255,))
    bb = layer.getbbox()
    return layer.crop(bb)


def make_text_layer(txt, target_w, color=WHITE, stroke=3, ss=SS):
    """'마켓라이브' — target_w(설계 단위) 폭에 맞춘 굵은 텍스트 레이어."""
    lo, hi = 20, 500
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    best = None
    for _ in range(24):
        mid = (lo + hi) / 2
        ft = ImageFont.truetype(FONT, int(round(mid * ss)))
        bb = probe.textbbox((0, 0), txt, font=ft, stroke_width=int(round(stroke * ss)))
        w = (bb[2] - bb[0]) / ss
        best = (mid, ft)
        if w < target_w:
            lo = mid
        else:
            hi = mid
    size, ft = best
    st = int(round(stroke * ss))
    bb = probe.textbbox((0, 0), txt, font=ft, stroke_width=st)
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((4 - bb[0], 4 - bb[1]), txt, font=ft, fill=color + (255,),
           stroke_width=st, stroke_fill=color + (255,))
    return layer.crop(layer.getbbox()), size


def build_master(bg=BG_MAIN, scale=0.72):
    """1024 설계 단위 × SS = 2048 마스터 (배경 불투명). scale = 로고 콘텐츠 폭 비율."""
    content_w = round(DESIGN * scale)
    sym_w = round(content_w * 0.76)
    text_w = content_w
    sym = make_symbol_layer(sym_w)
    txt, font_size = make_text_layer("마켓라이브", text_w)
    gap = round(DESIGN * 0.042) * SS
    total_h = sym.height + gap + txt.height
    top = (CANVAS - total_h) // 2
    master = Image.new("RGB", (CANVAS, CANVAS), bg)
    master.paste(sym, ((CANVAS - sym.width) // 2, top), sym)
    master.paste(txt, ((CANVAS - txt.width) // 2, top + sym.height + gap), txt)
    return master


def build_og_share():
    """1200×630 공유 썸네일 — 금색 로고 + 한글 `마켓라이브` 타이틀."""
    W, H, K = 1200, 630, 2          # K = 슈퍼샘플링
    bg = BG_APPLE
    im = Image.new("RGB", (W * K, H * K), bg)
    d = ImageDraw.Draw(im)
    # 얇은 골드 프레임(라운드) + 안쪽 헤어라인
    m1 = 30 * K
    d.rounded_rectangle([m1, m1, W * K - m1, H * K - m1], radius=36 * K,
                        outline=AMBER + (255,), width=3 * K)
    m2 = 42 * K
    d.rounded_rectangle([m2, m2, W * K - m2, H * K - m2], radius=26 * K,
                        outline=(245, 196, 81, 110), width=1 * K)
    # 좌: 골드 차트 심볼
    sym = make_symbol_layer(300, ss=K)
    # 우: 타이틀 텍스트들
    title, tsize = make_text_layer("마켓라이브", 600, color=WHITE, stroke=2.5, ss=K)
    sub_color = CREAM
    f_sub = ImageFont.truetype(FONT, 38 * K)
    f_url = ImageFont.truetype(FONT, 30 * K)
    sub = "실시간 코스피 · 미장 · 선물 · 코인 · 환율"
    url = "https://chartlive.github.io"
    pb = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    sbb = pb.textbbox((0, 0), sub, font=f_sub)
    ubb = pb.textbbox((0, 0), url, font=f_url)
    sw, sh = sbb[2] - sbb[0], sbb[3] - sbb[1]
    uw, uh = ubb[2] - ubb[0], ubb[3] - ubb[1]
    block_w = sym.width + 56 * K + max(title.width, sw, uw)
    x0 = (W * K - block_w) // 2
    # 세로 가운데 정렬
    gap1, gap2 = 34 * K, 26 * K
    block_h = title.height + gap1 + sh + gap2 + uh
    y0 = (H * K - block_h) // 2
    # 심볼은 텍스트 블록 높이의 가운데
    im.paste(sym, (int(x0), int(y0 + (block_h - sym.height) / 2)), sym)
    tx = int(x0 + sym.width + 56 * K)
    im.paste(title, (tx, int(y0)), title)
    d.text((tx + (title.width - sw) // 2 - sbb[0], y0 + title.height + gap1 - sbb[1]),
           sub, font=f_sub, fill=sub_color + (255,))
    d.text((tx + (title.width - uw) // 2 - ubb[0], y0 + title.height + gap1 + sh + gap2 - ubb[1]),
           url, font=f_url, fill=GOLD + (255,))
    out = im.resize((W, H), Image.LANCZOS)
    return out


def main():
    master = build_master(BG_MAIN, 0.72)
    # v4.11.1 · [#99166] maskable 은 로고를 중앙 62% 안전 원 안에 배치 (모서리 반경 ≤ 31% 검증)
    maskable_master = build_master(BG_APPLE, 0.46)
    out = {
        "icon-16.png": (16, master),
        "icon-32.png": (32, master),
        "icon-48.png": (48, master),
        "icon-96.png": (96, master),
        "icon-192.png": (192, master),
        "icon-512.png": (512, master),
        "icon-maskable-512.png": (512, maskable_master),
        "favicon-64.png": (64, master),
        "apple-touch-icon.png": (180, master),
    }
    for name, (size, src) in out.items():
        im = src.resize((size, size), Image.LANCZOS).convert("RGB")
        p = os.path.join(ICONS, name)
        im.save(p, "PNG", optimize=True)
        print("wrote", p, im.size, im.mode, os.path.getsize(p))

    # favicon.ico — 16/32/48 멀티 사이즈 (루트)
    ico_src = master.resize((48, 48), Image.LANCZOS)
    ico_path = os.path.join(ROOT, "favicon.ico")
    ico_src.save(ico_path, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote", ico_path, os.path.getsize(ico_path))

    og = build_og_share()
    og_path = os.path.join(ICONS, "og-share.png")
    og.save(og_path, "PNG", optimize=True)
    print("wrote", og_path, og.size, os.path.getsize(og_path))


if __name__ == "__main__":
    main()
