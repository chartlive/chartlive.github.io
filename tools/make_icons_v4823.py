#!/usr/bin/env python3
"""v4.8.23 · 앱 아이콘 재생성 — 테두리 링·여백 제거, #0D111A 풀블리드, 골드 M 차트 심볼 + 한글 텍스트 확대.

사용자 요청(홈 폴더 스크린샷): "마켓라이브 아이콘 너무 작아 테두리 없애고 키우는게 좋을듯"
  · 기존 아이콘의 바깥 금색 테두리 링·안쪽 여백을 완전히 제거한다.
  · #0D111A(딥 다크 네이비) 단색 풀블리드 배경 위에, 골드 M 차트 심볼(ml_mark_7 의 심볼 기하 그대로)과
    '마켓라이브' 한글 텍스트를 안드로이드 maskable 안전 영역(중앙 68~72% 폭)에 꽉 차게 크고 굵게 배치한다.
  · 5종(icon-512 · icon-192 · apple-touch-icon 180 · icon-maskable-512 · favicon-64) 모두 같은 마스터에서 생성.

사용: python3 tools/make_icons_v4823.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICONS = os.path.join(ROOT, "icons")
FONT = os.path.abspath(os.path.join(ROOT, "..", "..", "fonts", "IBMPlexSansKR-Bold.ttf"))

BG = (13, 17, 26)          # #0D111A
AMBER = (245, 158, 11)     # #F59E0B — 차트 막대
CREAM = (254, 243, 199)    # #FEF3C7 — 차트 선
RED = (239, 68, 68)        # #EF4444 — 끝점 점
WHITE = (255, 255, 255)

DESIGN = 1024              # 설계 단위(최종 512 는 이 절반)
SS = 2                     # 슈퍼샘플링(2048 캔버스)
CANVAS = DESIGN * SS

# ml_mark_7.png(1024) 실측 기하 — 골드 M 차트 심볼
BARS = [
    (315, 320, 360, 419),  # x0, y0, x1, y1
    (420, 265, 465, 384),
    (525, 296, 570, 404),
    (630, 206, 675, 359),
]
BAR_R = 22
LINE_PTS = [(331, 333), (450, 233), (540, 290), (690, 185)]
LINE_W = 26
DOT = (685, 180, 20)
SYM_BBOX = (315, 160, 705, 420)      # 390 × 260


def make_symbol_layer(target_w):
    """실측 기하를 target_w(설계 단위) 폭으로 확대한 투명 레이어."""
    s = target_w / (SYM_BBOX[2] - SYM_BBOX[0])
    pad = 24
    w = (SYM_BBOX[2] - SYM_BBOX[0] + pad * 2) * s * SS
    h = (SYM_BBOX[3] - SYM_BBOX[1] + pad * 2) * s * SS
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def P(x, y):
        return ((x - SYM_BBOX[0] + pad) * s * SS, (y - SYM_BBOX[1] + pad) * s * SS)

    # ① 막대 4개 — 둥근 모서리
    for (x0, y0, x1, y1) in BARS:
        px0, py0 = P(x0, y0)
        px1, py1 = P(x1, y1)
        r = BAR_R * s * SS
        d.rounded_rectangle([px0, py0, px1, py1], radius=r, fill=AMBER + (255,))
    # ② 상승 꺾은선 — 둥근 이음·둥근 끝
    pts = [P(x, y) for (x, y) in LINE_PTS]
    lw = int(round(LINE_W * s * SS))
    d.line(pts, fill=CREAM + (255,), width=lw, joint="curve")
    for (px, py) in (pts[0], pts[-1]):
        r = lw / 2
        d.ellipse([px - r, py - r, px + r, py + r], fill=CREAM + (255,))
    # ③ 끝점 빨간 점
    cx, cy = P(DOT[0], DOT[1])
    r = DOT[2] * s * SS
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED + (255,))
    bb = layer.getbbox()
    return layer.crop(bb)


def make_text_layer(txt, target_w):
    """'마켓라이브' — target_w(설계 단위) 폭에 맞춘 굵은 흰색 텍스트 레이어."""
    lo, hi = 40, 400
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    best = None
    for _ in range(24):
        mid = (lo + hi) / 2
        ft = ImageFont.truetype(FONT, int(round(mid * SS)))
        bb = probe.textbbox((0, 0), txt, font=ft, stroke_width=int(round(3 * SS)))
        w = (bb[2] - bb[0]) / SS
        best = (mid, ft)
        if w < target_w:
            lo = mid
        else:
            hi = mid
    size, ft = best
    stroke = int(round(3 * SS))
    bb = probe.textbbox((0, 0), txt, font=ft, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
    layer = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((4 - bb[0], 4 - bb[1]), txt, font=ft, fill=WHITE + (255,),
           stroke_width=stroke, stroke_fill=WHITE + (255,))
    return layer.crop(layer.getbbox()), size


def build_master():
    """1024 설계 단위 × SS = 2048 마스터."""
    # 콘텐츠 폭 = 중앙 72% (maskable 안전 영역 68~72% 의 상한)
    content_w = round(DESIGN * 0.72)
    sym_w = round(content_w * 0.76)      # 골드 M 차트 심볼 — 크고 선명하게
    text_w = content_w
    sym = make_symbol_layer(sym_w)
    txt, font_size = make_text_layer("마켓라이브", text_w)
    gap = round(DESIGN * 0.042) * SS     # 심볼 ↔ 텍스트 간격
    total_h = sym.height + gap + txt.height
    top = (CANVAS - total_h) // 2
    master = Image.new("RGB", (CANVAS, CANVAS), BG)
    master.paste(sym, ((CANVAS - sym.width) // 2, top), sym)
    master.paste(txt, ((CANVAS - txt.width) // 2, top + sym.height + gap), txt)
    info = {
        "content_w_pct": round(max(sym.width, txt.width) / CANVAS * 100, 1),
        "text_w_pct": round(txt.width / CANVAS * 100, 1),
        "sym_w_pct": round(sym.width / CANVAS * 100, 1),
        "font_size": round(font_size, 1),
        "total_h_pct": round(total_h / CANVAS * 100, 1),
    }
    return master, info


def main():
    master, info = build_master()
    out = {
        "icon-512.png": (512, "RGB"),
        "icon-192.png": (192, "RGB"),
        "apple-touch-icon.png": (180, "RGB"),
        "icon-maskable-512.png": (512, "RGB"),
        "favicon-64.png": (64, "RGB"),
    }
    for name, (size, mode) in out.items():
        im = master.resize((size, size), Image.LANCZOS).convert(mode)
        p = os.path.join(ICONS, name)
        im.save(p, "PNG", optimize=True)
        print("wrote", p, im.size, im.mode, os.path.getsize(p))
    print("metrics:", info)


if __name__ == "__main__":
    main()
