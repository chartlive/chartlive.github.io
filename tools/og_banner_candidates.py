#!/usr/bin/env python3
"""v4.8.12 · 마켓라이브 OG 공유 배너(1200×630) 후보 8종 생성기.

  · 확정 심볼마크 downloads/ml_mark_7.png 기반 · 다크 네이비(#0b1120) + 골드(#fbbf24)
  · 2400×1260 (2x 슈퍼샘플링) 로 그린 뒤 LANCZOS 로 1200×630 다운샘플
  · 폰트: /workspace/fonts/IBMPlexSansKR-Bold.ttf (컬러 이모지 0 — 두부 □ 방지)
  · 결과: downloads/og-banner-candidates/og-banner-1.png ~ 8.png + contact-sheet.png

  사용: python3 tools/og_banner_candidates.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WS = os.path.abspath(os.path.join(ROOT, "..", ".."))
MARK = os.path.join(WS, "downloads", "ml_mark_7.png")
FONT = os.path.join(WS, "fonts", "IBMPlexSansKR-Bold.ttf")
OUTDIR = os.path.join(WS, "downloads", "og-banner-candidates")

W, H = 1200, 630
S = 2

BG = (11, 17, 32)
BG2 = (15, 23, 42)
PANEL = (16, 25, 44)
PANEL2 = (22, 33, 55)
GOLD = (251, 191, 36)
GOLD_L = (253, 230, 138)
GOLD_D = (245, 158, 11)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
MUTED2 = (125, 143, 175)
RED = (244, 63, 94)
UP = (248, 113, 113)      # 국장 상승 = 빨강
DOWN = (96, 165, 250)     # 하락 = 파랑
GREEN = (52, 211, 153)


def fnt(size):
    return ImageFont.truetype(FONT, int(round(size * S)))


def canvas(bg=BG):
    return Image.new("RGBA", (W * S, H * S), bg + (255,))


def glow(img, cx, cy, r, color=GOLD, strength=70):
    """부드러운 원형 골드 글로우."""
    rr = int(r * S)
    layer = Image.new("RGBA", (rr * 2, rr * 2), (0, 0, 0, 0))
    # radial falloff
    small = Image.new("L", (rr * 2 // 8 or 1, rr * 2 // 8 or 1), 0)
    px = small.load()
    n = small.size[0]
    c = (n - 1) / 2.0
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c) / c
            a = max(0.0, 1.0 - d)
            px[x, y] = int(255 * (a ** 2.2))
    mask = small.resize((rr * 2, rr * 2), Image.BICUBIC)
    layer.paste(Image.new("RGBA", (rr * 2, rr * 2), color + (255,)), (0, 0), mask.point(lambda v: int(v * strength / 255)))
    img.alpha_composite(layer, (int(cx * S - rr), int(cy * S - rr)))


def add_grid(img, step=42, alpha=14, color=(148, 163, 184)):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x in range(0, W * S, step * S):
        d.line([(x, 0), (x, H * S)], fill=color + (alpha,), width=1)
    for y in range(0, H * S, step * S):
        d.line([(0, y), (W * S, y)], fill=color + (alpha,), width=1)
    img.alpha_composite(ov)


def add_vignette(img):
    """가장자리 살짝 어둡게."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(60):
        a = int(2 + i * 1.1)
        d.rectangle([i * S, i * S, W * S - i * S, H * S - i * S], outline=(0, 0, 0, 0))
    # soft top-bottom gradient
    grad = Image.new("L", (1, H * S), 0)
    gp = grad.load()
    for y in range(H * S):
        t = abs(y / (H * S - 1) - 0.5) * 2
        gp[0, y] = int(70 * (t ** 2.5))
    mask = grad.resize((W * S, H * S))
    dark = Image.new("RGBA", img.size, (0, 0, 0, 255))
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ov.paste(dark, (0, 0), mask)
    img.alpha_composite(ov)


def paste_mark(img, x, y, size, shadow=True, glow_r=None):
    if glow_r:
        glow(img, x + size / 2, y + size / 2, glow_r, GOLD, 60)
    m = Image.open(MARK).convert("RGBA").resize((int(size * S), int(size * S)), Image.LANCZOS)
    if shadow:
        sh = Image.new("RGBA", m.size, (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", m.size, (0, 0, 0, 140)), (0, 0), m.getchannel("A"))
        sh = sh.filter(ImageFilter.GaussianBlur(14 * S / 2))
        img.alpha_composite(sh, (int(x * S), int((y + 10) * S)))
    img.alpha_composite(m, (int(x * S), int(y * S)))


def tw(d, s, size):
    f = fnt(size)
    b = d.textbbox((0, 0), s, font=f)
    return (b[2] - b[0]) / S


def text(img, s, x, y, size, color, anchor="la", tracking=0):
    d = ImageDraw.Draw(img)
    f = fnt(size)
    if tracking:
        # char-by-char tracking
        cur = x
        if anchor[0] == "m":
            total = sum(d.textlength(ch, font=f) for ch in s) + tracking * S * (len(s) - 1)
            cur = x - total / S / 2
        elif anchor[0] == "r":
            total = sum(d.textlength(ch, font=f) for ch in s) + tracking * S * (len(s) - 1)
            cur = x - total / S
        for ch in s:
            d.text((cur * S, y * S), ch, font=f, fill=color + (255,), anchor="l" + anchor[1])
            cur += d.textlength(ch, font=f) / S + tracking
        return
    d.text((x * S, y * S), s, font=f, fill=color + (255,), anchor=anchor)


def rrect(img, box, radius, fill=None, outline=None, width=2):
    x1, y1, x2, y2 = [v * S for v in box]
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x1, y1, x2, y2], radius=radius * S, fill=(fill + (255,)) if fill and len(fill) == 3 else fill,
                        outline=(outline + (255,)) if outline and len(outline) == 3 else outline,
                        width=int(width * S))


def chip_width(d, label, size=17, px=18, dot=False):
    return tw(d, label, size) + px * 2 + (14 if dot else 0)


def chip(img, x, y, label, size=17, h=40, color=GOLD, style="outline", dot=False, px=18):
    d = ImageDraw.Draw(img)
    w = tw(d, label, size) + px * 2 + (14 if dot else 0)
    if style == "solid":
        rrect(img, (x, y, x + w, y + h), h / 2, fill=GOLD)
        tc = BG
        oc = None
    elif style == "fill":
        rrect(img, (x, y, x + w, y + h), h / 2, fill=(251, 191, 36, 30), outline=(251, 191, 36, 150), width=1.5)
        tc = GOLD_L
        oc = None
    else:
        rrect(img, (x, y, x + w, y + h), h / 2, fill=(15, 23, 42, 160), outline=(251, 191, 36, 190), width=1.5)
        tc = GOLD_L
        oc = None
    tx = x + px
    if dot:
        cy = y + h / 2
        d.ellipse([(tx - 3) * S, (cy - 4) * S, (tx + 5) * S, (cy + 4) * S], fill=RED + (255,))
        tx += 14
    text(img, label, tx, y + h / 2 + 0.5, size, tc, anchor="lm")
    return w


def chips_row(img, x, y, labels, size=17, h=40, gap=10, style="outline", center=None, dots=None):
    d = ImageDraw.Draw(img)
    widths = [chip_width(d, lb, size, dot=(dots or [False] * len(labels))[i]) for i, lb in enumerate(labels)]
    total = sum(widths) + gap * (len(widths) - 1)
    cx = (center - total / 2) if center is not None else x
    for i, lb in enumerate(labels):
        chip(img, cx, y, lb, size=size, h=h, style=style, dot=(dots or [False] * len(labels))[i])
        cx += widths[i] + gap
    return total


# ─────────────────────────────────────────────────────────────
# 미니 차트 카드 (골드 & 레드 캔들 포인트)
# ─────────────────────────────────────────────────────────────
CANDLES = [  # (open, close, high, low) 0~1 정규화
    (0.34, 0.41, 0.46, 0.30),
    (0.41, 0.38, 0.45, 0.35),
    (0.38, 0.47, 0.52, 0.37),
    (0.47, 0.44, 0.51, 0.42),
    (0.44, 0.54, 0.60, 0.43),
    (0.54, 0.51, 0.58, 0.49),
    (0.51, 0.61, 0.66, 0.50),
    (0.61, 0.58, 0.64, 0.55),
    (0.58, 0.69, 0.76, 0.57),
    (0.69, 0.66, 0.73, 0.63),
    (0.66, 0.78, 0.83, 0.65),
    (0.78, 0.86, 0.90, 0.75),
]


def chart_card(img, x, y, w, h, title="실시간 시황", subtitle=None, tone="gold"):
    """둥근 패널 + LIVE 헤더 + 캔들 + 골드 상승선 + 하단 미니 지표."""
    rrect(img, (x, y, x + w, y + h), 26, fill=(13, 21, 39, 240), outline=(251, 191, 36, 175), width=1.8)
    # inner highlight line
    rrect(img, (x + 3, y + 3, x + w - 3, y + h - 3), 23, fill=None, outline=(251, 191, 36, 35), width=1)
    d = ImageDraw.Draw(img)
    # header: LIVE dot + LIVE + title
    hx, hy = x + 24, y + 26
    d.ellipse([hx * S, (hy + 3) * S, (hx + 11) * S, (hy + 14) * S], fill=RED + (255,))
    glow(img, hx + 5.5, hy + 8.5, 16, RED, 70)
    text(img, "LIVE", hx + 18, hy + 8, 17, GOLD, anchor="lm", tracking=1.5)
    if subtitle:
        text(img, subtitle, x + w - 24, hy + 8, 16, MUTED, anchor="rm")
    else:
        text(img, title, x + w - 24, hy + 8, 18, WHITE, anchor="rm")
    # divider
    d.line([((x + 22) * S, (y + 58) * S), ((x + w - 22) * S, (y + 58) * S)], fill=(148, 163, 184, 45), width=1)

    # chart area
    ax, ay = x + 22, y + 72
    aw, ah = w - 44, h - 72 - 66
    # grid lines in chart
    for i in range(1, 4):
        gy = ay + ah * i / 4
        d.line([(ax * S, gy * S), ((ax + aw) * S, gy * S)], fill=(148, 163, 184, 28), width=1)
    n = len(CANDLES)
    slot = aw / n
    cw = slot * 0.46
    pts = []
    for i, (o, c, hi, lo) in enumerate(CANDLES):
        cx = ax + slot * (i + 0.5)
        col = UP if c >= o else DOWN
        y_hi = ay + ah * (1 - hi)
        y_lo = ay + ah * (1 - lo)
        y_o = ay + ah * (1 - o)
        y_c = ay + ah * (1 - c)
        top, bot = min(y_o, y_c), max(y_o, y_c)
        # wick
        d.line([(cx * S, y_hi * S), (cx * S, y_lo * S)], fill=col + (200,), width=max(2, int(1.5 * S)))
        # body
        rrect(img, (cx - cw / 2, top, cx + cw / 2, max(bot, top + 3)), 2.5, fill=col)
        pts.append((cx, y_c))
    # gold trend line (smooth-ish polyline)
    line_col = GOLD
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(len(pts) - 1):
        od.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)], fill=line_col + (120,), width=int(5 * S))
    ov = ov.filter(ImageFilter.GaussianBlur(3 * S))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    for i in range(len(pts) - 1):
        d.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)], fill=line_col + (255,), width=int(2.2 * S))
    # end dot glow
    ex, ey = pts[-1]
    glow(img, ex, ey, 22, GOLD, 130)
    d = ImageDraw.Draw(img)
    d.ellipse([(ex - 6) * S, (ey - 6) * S, (ex + 6) * S, (ey + 6) * S], fill=GOLD + (255,))
    d.ellipse([(ex - 2.5) * S, (ey - 2.5) * S, (ex + 2.5) * S, (ey + 2.5) * S], fill=WHITE + (255,))

    # footer mini stats
    fy = y + h - 46
    d.line([((x + 22) * S, (fy - 12) * S), ((x + w - 22) * S, (fy - 12) * S)], fill=(148, 163, 184, 40), width=1)
    items = [("코스피", UP), ("나스닥", UP), ("반도체", UP)]
    seg = (w - 44) / 3
    for i, (lb, col) in enumerate(items):
        sx = x + 22 + seg * i
        d.ellipse([(sx) * S, (fy + 4) * S, (sx + 8) * S, (fy + 12) * S], fill=col + (255,))
        text(img, lb, sx + 14, fy + 8, 15, MUTED, anchor="lm")
        # small up triangle
        tx = sx + 14 + tw(d, lb, 15) + 7
        d.polygon([((tx) * S, (fy + 11) * S), ((tx + 9) * S, (fy + 11) * S), ((tx + 4.5) * S, (fy + 3) * S)], fill=col + (255,))


# ─────────────────────────────────────────────────────────────
# 후보 1 · 클래식 스플릿 — 좌측 심볼·타이틀, 우측 미니 차트 카드
# ─────────────────────────────────────────────────────────────
def c1():
    img = canvas()
    add_grid(img, 42, 13)
    glow(img, 140, 130, 260, GOLD, 46)
    glow(img, 960, 520, 300, GOLD, 26)
    paste_mark(img, 62, 48, 148, glow_r=None)
    text(img, "마켓라이브", 58, 206, 94, WHITE)
    # gold underline
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([62 * S, 326 * S, 210 * S, 333 * S], radius=3 * S, fill=GOLD + (255,))
    text(img, "MARKET LIVE · 실시간 증시", 62, 352, 25, GOLD, tracking=0.5)
    text(img, "국장 · 미장 · 수급 · 코인", 62, 398, 29, WHITE)
    text(img, "한눈에 보는 실시간 시황 리포트", 62, 444, 21, MUTED)
    chips_row(img, 62, 512, ["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"], size=16, h=38, gap=8)
    chart_card(img, 700, 78, 444, 474)
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 2 · 센터 히어로 — 중앙 정렬 + 배경 캔들 실루엣
# ─────────────────────────────────────────────────────────────
def c2():
    img = canvas()
    add_grid(img, 42, 12)
    # faint huge candles left/right
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i, (bx, bh, up) in enumerate([(70, 210, True), (140, 150, False), (1010, 240, True), (1080, 170, True), (1150, 120, False)]):
        col = (251, 191, 36, 26) if up else (96, 165, 250, 22)
        od.rectangle([bx * S, (630 - bh) * S, (bx + 34) * S, 600 * S], fill=col)
        od.line([((bx + 17) * S, (630 - bh - 34) * S), ((bx + 17) * S, 620 * S)], fill=col, width=6)
    img.alpha_composite(ov)
    glow(img, 600, 100, 330, GOLD, 42)
    paste_mark(img, 515, 34, 170, shadow=True)
    text(img, "마켓라이브", 600, 212, 92, WHITE, anchor="ma")
    text(img, "MARKET LIVE · 실시간 증시", 600, 346, 25, GOLD, anchor="ma", tracking=1)
    text(img, "한눈에 보는 실시간 시황 리포트", 600, 388, 24, MUTED, anchor="ma")
    chips_row(img, 0, 446, ["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"], size=17, h=42, gap=10, style="solid", center=600)
    # bottom tagline with gold lines
    d = ImageDraw.Draw(img)
    tx = 600
    text(img, "국장 · 미장 · 수급 · 코인", tx, 546, 24, GOLD_L, anchor="mm")
    w = tw(d, "국장 · 미장 · 수급 · 코인", 24)
    d.line([((tx - w / 2 - 150) * S, 546 * S), ((tx - w / 2 - 24) * S, 546 * S)], fill=(251, 191, 36, 120), width=2)
    d.line([((tx + w / 2 + 24) * S, 546 * S), ((tx + w / 2 + 150) * S, 546 * S)], fill=(251, 191, 36, 120), width=2)
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 3 · 빅 타이포 — 좌측 큰 제목 + 우측 대형 심볼
# ─────────────────────────────────────────────────────────────
def c3():
    img = canvas()
    add_grid(img, 42, 12)
    glow(img, 720, 320, 380, GOLD, 40)
    # faint ring behind symbol
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([520 * S, 20 * S, 1120 * S, 620 * S], outline=(251, 191, 36, 60), width=2 * S)
    od.ellipse([560 * S, 60 * S, 1080 * S, 580 * S], outline=(251, 191, 36, 30), width=1 * S)
    img.alpha_composite(ov)
    paste_mark(img, 730, 122, 398, shadow=True)
    text(img, "MARKET LIVE · 실시간 증시", 64, 92, 22, GOLD, tracking=2)
    text(img, "마켓라이브", 58, 138, 116, WHITE)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([64 * S, 292 * S, 214 * S, 300 * S], radius=4 * S, fill=GOLD + (255,))
    text(img, "국장 · 미장 · 수급 · 코인", 62, 322, 30, WHITE)
    text(img, "한눈에 보는 실시간 시황 리포트", 62, 376, 22, MUTED)
    chips_row(img, 62, 456, ["실시간 수급", "반도체 · D램"], size=17, h=40, gap=10)
    chips_row(img, 62, 508, ["핫뉴스 TOP", "AI 증시 비서"], size=17, h=40, gap=10, style="fill")
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 4 · 대시보드 카드 — 앱 창 프레임 + 2×2 타일 + 차트
# ─────────────────────────────────────────────────────────────
def c4():
    img = canvas()
    add_grid(img, 42, 10)
    glow(img, 900, 400, 340, GOLD, 30)
    # window
    rrect(img, (34, 30, 1166, 600), 28, fill=(12, 20, 37), outline=(148, 163, 184, 70), width=1.5)
    d = ImageDraw.Draw(img)
    # top bar
    d.line([(34 * S, 92 * S), (1166 * S, 92 * S)], fill=(148, 163, 184, 45), width=1)
    paste_mark(img, 56, 46, 36, shadow=False)
    text(img, "마켓라이브", 102, 57, 22, WHITE, anchor="lm")
    text(img, "MARKET LIVE", 228, 58, 13, GOLD, anchor="lm", tracking=1.5)
    # LIVE pill right
    rrect(img, (1040, 50, 1138, 82), 16, fill=(244, 63, 94, 34), outline=(244, 63, 94, 160), width=1.4)
    d.ellipse([1056 * S, 62 * S, 1066 * S, 72 * S], fill=RED + (255,))
    text(img, "LIVE", 1074, 66, 15, (254, 205, 211), anchor="lm", tracking=1.2)

    # left content
    text(img, "한눈에 보는", 68, 122, 50, WHITE)
    text(img, "실시간 시황 리포트", 68, 184, 50, WHITE)
    text(img, "국장 · 미장 · 수급 · 코인", 68, 262, 27, GOLD)
    # 2x2 tiles
    labels = ["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"]
    tx0, ty0, twd, thd, gap = 68, 326, 272, 84, 14
    for i, lb in enumerate(labels):
        r, c = divmod(i, 2)
        xx = tx0 + c * (twd + gap)
        yy = ty0 + r * (thd + gap)
        rrect(img, (xx, yy, xx + twd, yy + thd), 16, fill=(18, 29, 51), outline=(251, 191, 36, 90), width=1.4)
        d = ImageDraw.Draw(img)
        d.ellipse([(xx + 20) * S, (yy + 22) * S, (xx + 32) * S, (yy + 34) * S], fill=GOLD + (255,))
        text(img, lb, xx + 44, yy + 28, 21, WHITE, anchor="lm")
        # mini bar graph decoration
        for k, bh in enumerate([4, 8, 6, 10, 13]):
            bx = xx + 22 + k * 20
            d.rounded_rectangle([bx * S, (yy + thd - 16 - bh) * S, (bx + 10) * S, (yy + thd - 16) * S], radius=2 * S,
                                fill=(GOLD + (255,) if k == 4 else (251, 191, 36, 110)))
    chart_card(img, 684, 116, 448, 452)
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 5 · 티커 밴드 — 상·하단 지수 티커 띠 + 중앙 콘텐츠
# ─────────────────────────────────────────────────────────────
def ticker_band(img, y, items, flip=False):
    rrect(img, (0, y, W, y + 60), 0, fill=(14, 22, 40))
    d = ImageDraw.Draw(img)
    d.line([(0, (y if flip else y + 60) * S), (W * S, (y if flip else y + 60) * S)], fill=GOLD + (210,), width=2 * S)
    cy = y + 30
    x = 24
    i = 0
    seq = items if not flip else list(reversed(items))
    while x < W - 10:
        lb = seq[i % len(seq)]
        col = UP if i % 5 not in (2, 4) else DOWN
        text(img, lb, x, cy, 19, WHITE if i % 2 == 0 else MUTED, anchor="lm")
        w = tw(d, lb, 19)
        # triangle
        tx = x + w + 10
        if col == UP:
            d.polygon([(tx * S, (cy + 5) * S), ((tx + 12) * S, (cy + 5) * S), ((tx + 6) * S, (cy - 6) * S)], fill=col + (255,))
        else:
            d.polygon([(tx * S, (cy - 5) * S), ((tx + 12) * S, (cy - 5) * S), ((tx + 6) * S, (cy + 6) * S)], fill=col + (255,))
        x = tx + 12 + 22
        # gold dot separator
        d.ellipse([(x - 14) * S, (cy - 2.5) * S, (x - 9) * S, (cy + 2.5) * S], fill=GOLD + (255,))
        i += 1


def c5():
    img = canvas()
    add_grid(img, 42, 12)
    glow(img, 150, 180, 270, GOLD, 44)
    ticker_band(img, 0, ["KOSPI", "NASDAQ", "반도체 · D램", "실시간 수급", "핫뉴스 TOP", "AI 증시 비서", "국장 · 미장", "코인"])
    ticker_band(img, 570, ["실시간 시황", "국장 · 미장", "KOSPI", "S&P500", "반도체", "외국인 수급", "AI 증시 비서", "코인"], flip=True)
    paste_mark(img, 62, 96, 150)
    text(img, "마켓라이브", 58, 258, 84, WHITE)
    text(img, "MARKET LIVE · 실시간 증시", 62, 366, 23, GOLD, tracking=0.5)
    text(img, "국장 · 미장 · 수급 · 코인", 62, 410, 27, WHITE)
    text(img, "한눈에 보는 실시간 시황 리포트", 62, 452, 20, MUTED)
    chips_row(img, 62, 496, ["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"], size=15, h=36, gap=8)
    chart_card(img, 700, 92, 444, 452)
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 6 · 라인 차트 배경 — 상승 골드 라인 + 좌측 텍스트
# ─────────────────────────────────────────────────────────────
def c6():
    img = canvas()
    add_grid(img, 42, 12)
    # big rising chart across right/whole width
    pts = []
    n = 14
    vals = [0.18, 0.24, 0.21, 0.30, 0.36, 0.32, 0.43, 0.40, 0.52, 0.60, 0.56, 0.68, 0.78, 0.88]
    for i, v in enumerate(vals):
        x = 380 + i * (W - 440) / (n - 1)
        y = 560 - v * 430
        pts.append((x, y))
    # area fill gradient
    area = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ad = ImageDraw.Draw(area)
    poly = [(pts[0][0] * S, 590 * S)] + [(px * S, py * S) for px, py in pts] + [(pts[-1][0] * S, 590 * S)]
    ad.polygon(poly, fill=(251, 191, 36, 34))
    area = area.filter(ImageFilter.GaussianBlur(2 * S))
    img.alpha_composite(area)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(len(pts) - 1):
        od.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)], fill=GOLD + (140,), width=9 * S)
    ov = ov.filter(ImageFilter.GaussianBlur(6 * S))
    img.alpha_composite(ov)
    d = ImageDraw.Draw(img)
    for i in range(len(pts) - 1):
        d.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)], fill=GOLD + (235,), width=3 * S)
    for px, py in pts:
        d.ellipse([(px - 4.5) * S, (py - 4.5) * S, (px + 4.5) * S, (py + 4.5) * S], fill=BG + (255,), outline=GOLD + (255,), width=2 * S)
    glow(img, pts[-1][0], pts[-1][1], 46, GOLD, 140)
    d = ImageDraw.Draw(img)
    d.ellipse([(pts[-1][0] - 10) * S, (pts[-1][1] - 10) * S, (pts[-1][0] + 10) * S, (pts[-1][1] + 10) * S], fill=GOLD + (255,))
    d.ellipse([(pts[-1][0] - 4) * S, (pts[-1][1] - 4) * S, (pts[-1][0] + 4) * S, (pts[-1][1] + 4) * S], fill=WHITE + (255,))
    # left dark scrim
    scrim = Image.new("RGBA", (int(640 * S), H * S), (0, 0, 0, 0))
    spx = scrim.load()
    for x in range(scrim.size[0]):
        a = int(235 * max(0.0, 1 - (x / (600 * S)) ** 1.4))
        for y in range(0, scrim.size[1], 1):
            spx[x, y] = (11, 17, 32, a)
    img.alpha_composite(scrim, (0, 0))
    # text
    paste_mark(img, 58, 44, 132)
    text(img, "마켓라이브", 54, 178, 88, WHITE)
    text(img, "MARKET LIVE · 실시간 증시", 58, 304, 23, GOLD, tracking=0.5)
    text(img, "국장 · 미장 · 수급 · 코인", 58, 348, 28, WHITE)
    text(img, "한눈에 보는 실시간 시황 리포트", 58, 396, 21, MUTED)
    chips_row(img, 58, 472, ["실시간 수급", "반도체 · D램"], size=16, h=38, gap=9)
    chips_row(img, 58, 518, ["핫뉴스 TOP", "AI 증시 비서"], size=16, h=38, gap=9, style="fill")
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 7 · 골드 프레임 — 심볼마크의 이중 골드 테두리를 배너 전체로
# ─────────────────────────────────────────────────────────────
def c7():
    img = canvas()
    add_grid(img, 42, 12)
    glow(img, 600, 150, 330, GOLD, 40)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([14 * S, 14 * S, (W - 14) * S, (H - 14) * S], radius=40 * S, outline=GOLD_D + (255,), width=5 * S)
    d.rounded_rectangle([27 * S, 27 * S, (W - 27) * S, (H - 27) * S], radius=30 * S, outline=(251, 191, 36, 150), width=int(1.5 * S))
    paste_mark(img, 520, 46, 160)
    text(img, "마켓라이브", 600, 222, 88, WHITE, anchor="ma")
    # divider with diamond
    dx, dy = 600, 336
    d.line([((dx - 190) * S, dy * S), ((dx - 18) * S, dy * S)], fill=(251, 191, 36, 150), width=2)
    d.line([((dx + 18) * S, dy * S), ((dx + 190) * S, dy * S)], fill=(251, 191, 36, 150), width=2)
    d.polygon([(dx * S, (dy - 8) * S), ((dx + 9) * S, dy * S), (dx * S, (dy + 8) * S), ((dx - 9) * S, dy * S)], fill=GOLD + (255,))
    text(img, "MARKET LIVE · 실시간 증시", 600, 356, 24, GOLD, anchor="ma", tracking=1)
    text(img, "국장 · 미장 · 수급 · 코인", 600, 402, 27, WHITE, anchor="ma")
    chips_row(img, 0, 450, ["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"], size=16, h=40, gap=9, center=600)
    text(img, "한눈에 보는 실시간 시황 리포트", 600, 520, 21, MUTED, anchor="ma")
    # small side candles
    for side in (-1, 1):
        bx = 600 + side * 430
        for k, (o, c) in enumerate([(0.2, 0.5), (0.4, 0.62), (0.55, 0.78)]):
            x = bx + k * 26 * (-side)
            col = UP if c >= o else DOWN
            d.rounded_rectangle([(x - 5) * S, (420 - c * 160) * S, (x + 5) * S, (420 - o * 160) * S], radius=2 * S, fill=col + (170,))
    add_vignette(img)
    return img


# ─────────────────────────────────────────────────────────────
# 후보 8 · 미니멀 스탯 — 여백 + 좌측 텍스트 + 우측 3단 스탯 카드
# ─────────────────────────────────────────────────────────────
def c8():
    img = canvas()
    add_grid(img, 42, 9)
    # diagonal warm tint bottom-right
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(820 * S, H * S), (W * S, 210 * S), (W * S, H * S)], fill=(251, 191, 36, 16))
    img.alpha_composite(ov)
    glow(img, 120, 80, 220, GOLD, 36)
    glow(img, 980, 420, 280, GOLD, 30)
    paste_mark(img, 62, 44, 92)
    text(img, "MARKET LIVE · 실시간 증시", 62, 170, 21, GOLD, tracking=1.5)
    text(img, "마켓라이브", 58, 208, 86, WHITE)
    d = ImageDraw.Draw(img)
    d.line([(62 * S, 318 * S), 700 * S, 318 * S], fill=(148, 163, 184, 50), width=1)
    text(img, "한눈에 보는 실시간 시황 리포트", 62, 342, 25, WHITE)
    text(img, "국장 · 미장 · 수급 · 코인", 62, 386, 23, MUTED)
    # text-chip line with gold dots
    cx = 62
    for i, lb in enumerate(["실시간 수급", "반도체 · D램", "핫뉴스 TOP", "AI 증시 비서"]):
        w = tw(d, lb, 18)
        text(img, lb, cx, 462, 18, GOLD_L)
        cx += w + 18
        if i < 3:
            d.ellipse([(cx - 4) * S, (469) * S, (cx) * S, (473) * S], fill=GOLD + (255,))
            cx += 18
    # right: 3 stacked stat cards
    stats = [("실시간 수급", "외국인 · 기관 · 개인", UP), ("반도체 · D램", "시간외 · 프리마켓", UP), ("핫뉴스 TOP", "AI 증시 비서", GOLD)]
    sx, sy, sw, sh, sg = 738, 120, 400, 116, 18
    for i, (t1, t2, col) in enumerate(stats):
        yy = sy + i * (sh + sg)
        rrect(img, (sx, yy, sx + sw, yy + sh), 18, fill=(16, 25, 44, 235), outline=(251, 191, 36, 110), width=1.5)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([(sx + 20) * S, (yy + 24) * S, (sx + 26) * S, (yy + sh - 24) * S], radius=3 * S, fill=col + (255,) if col != GOLD else GOLD + (255,))
        text(img, t1, sx + 44, yy + 30, 24, WHITE, anchor="lm")
        text(img, t2, sx + 44, yy + 72, 17, MUTED, anchor="lm")
        # tiny spark bars right
        for k, bh in enumerate([14, 22, 18, 30, 38]):
            bx = sx + sw - 100 + k * 16
            d.rounded_rectangle([bx * S, (yy + sh - 30 - bh) * S, (bx + 9) * S, (yy + sh - 30) * S], radius=2 * S,
                                fill=(UP if k >= 3 else GOLD) + (255,))
    add_vignette(img)
    return img


CANDIDATES = [
    ("1", "클래식 스플릿", c1),
    ("2", "센터 히어로", c2),
    ("3", "빅 타이포", c3),
    ("4", "대시보드 카드", c4),
    ("5", "티커 밴드", c5),
    ("6", "라인 차트 배경", c6),
    ("7", "골드 프레임", c7),
    ("8", "미니멀 스탯", c8),
]


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    outs = []
    for num, name, fn in CANDIDATES:
        img = fn().convert("RGB").resize((W, H), Image.LANCZOS)
        p = os.path.join(OUTDIR, f"og-banner-{num}.png")
        img.save(p, "PNG", optimize=True)
        outs.append((num, name, p))
        print("wrote", p, img.size, os.path.getsize(p))

    # contact sheet 2 cols × 4 rows
    cols, rows = 2, 4
    cw, ch, pad, cap = 588, 309, 16, 34
    sheet = Image.new("RGB", (cols * cw + (cols + 1) * pad, rows * (ch + cap) + (rows + 1) * pad), (24, 28, 38))
    sd = ImageDraw.Draw(sheet)
    fcap = ImageFont.truetype(FONT, 20)
    for i, (num, name, p) in enumerate(outs):
        r, c = divmod(i, cols)
        x = pad + c * (cw + pad)
        y = pad + r * (ch + cap + pad)
        im = Image.open(p).resize((cw, ch), Image.LANCZOS)
        sheet.paste(im, (x, y))
        sd.text((x + 4, y + ch + 6), f"후보 {num} · {name}", font=fcap, fill=(248, 250, 252))
    sp = os.path.join(OUTDIR, "contact-sheet.png")
    sheet.save(sp, "PNG", optimize=True)
    print("wrote", sp, sheet.size, os.path.getsize(sp))


if __name__ == "__main__":
    main()
